# -*- coding: utf-8 -*-
"""PDF 原始副本加密备份。

PDF 经 redaction 重绘后无法无损二次还原，因此在脱敏时把 PDF 原件
加密保存为独立备份文件，还原时直接取回，确保 100% 可逆。
备份与映射表使用同一密码，文件扩展名约定为 .map.bak。
"""
from __future__ import annotations

import base64
import json
import os
from typing import Dict

from cryptography.fernet import Fernet, InvalidToken

from .vault import MAGIC, SALT_LEN, VaultError, _derive_key


class FileBackup:
    def __init__(self, path: str, password: str):
        self.path = path
        self.password = password
        self.files: Dict[str, str] = {}

    def load(self) -> Dict[str, str]:
        if not os.path.isfile(self.path):
            return {}
        with open(self.path, "rb") as f:
            blob = f.read()
        if not blob.startswith(MAGIC):
            raise VaultError("备份文件格式不正确")
        body = blob[len(MAGIC):]
        if len(body) < SALT_LEN:
            raise VaultError("备份文件已损坏")
        salt, token = body[:SALT_LEN], body[SALT_LEN:]
        try:
            plain = Fernet(_derive_key(self.password, salt)).decrypt(token)
            data = json.loads(plain.decode("utf-8"))
        except InvalidToken:
            raise VaultError("备份密码错误或文件已篡改")
        except Exception as exc:
            raise VaultError(f"备份读取失败：{exc}")
        files = data.get("files", {})
        if not isinstance(files, dict):
            raise VaultError("备份内容格式异常")
        self.files = files
        return files

    def add(self, filename: str, data: bytes) -> None:
        self.files[filename] = base64.b64encode(data).decode("ascii")

    def get(self, filename: str) -> bytes | None:
        value = self.files.get(filename)
        if value is None:
            return None
        try:
            return base64.b64decode(value)
        except Exception:
            return None

    def save(self) -> None:
        salt = os.urandom(SALT_LEN)
        token = Fernet(_derive_key(self.password, salt)).encrypt(
            json.dumps({"files": self.files}).encode("utf-8")
        )
        parent = os.path.dirname(os.path.abspath(self.path))
        if parent and not os.path.isdir(parent):
            os.makedirs(parent, exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "wb") as f:
            f.write(MAGIC + salt + token)
        os.replace(tmp, self.path)
