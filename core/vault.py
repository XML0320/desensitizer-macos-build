# -*- coding: utf-8 -*-
"""加密映射表模块。

映射表以密码派生密钥（PBKDF2-HMAC-SHA256）加密保存，仅在本地使用。
文件格式：MAGIC(8B) + salt(16B) + Fernet 密文(JSON)。
"""
from __future__ import annotations

import base64
import json
import os
from datetime import datetime
from typing import List

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

MAGIC = b"DSM-V1\n"
SALT_LEN = 16
ITERATIONS = 200_000


class VaultError(Exception):
    """映射表加解密异常。"""


def _derive_key(password: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=ITERATIONS,
    )
    return base64.urlsafe_b64encode(kdf.derive(password.encode("utf-8")))


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class Vault:
    """加密映射表读写器。"""

    def __init__(self, password: str):
        if not password:
            raise VaultError("映射表密码不能为空")
        self.password = password

    def new_entries(self, mapping: dict, category: dict | None = None) -> List[dict]:
        """由规则映射生成条目列表。"""
        category = category or {}
        return [
            {
                "original": str(original),
                "code": str(code),
                "category": category.get(original, ""),
                "created": _now(),
            }
            for original, code in mapping.items()
        ]

    def load(self, path: str) -> List[dict]:
        """读取并解密映射表，返回条目列表。"""
        if not os.path.isfile(path):
            raise VaultError(f"映射表不存在：{path}")
        with open(path, "rb") as f:
            blob = f.read()
        if not blob.startswith(MAGIC):
            raise VaultError("文件格式不正确，不是有效的映射表")
        body = blob[len(MAGIC):]
        if len(body) < SALT_LEN:
            raise VaultError("映射表文件已损坏")
        salt, token = body[:SALT_LEN], body[SALT_LEN:]
        try:
            fernet = Fernet(_derive_key(self.password, salt))
            plain = fernet.decrypt(token)
            data = json.loads(plain.decode("utf-8"))
        except InvalidToken:
            raise VaultError("密码错误，或映射表已被篡改")
        except Exception as exc:
            raise VaultError(f"映射表读取失败：{exc}")
        entries = data.get("entries", [])
        if not isinstance(entries, list):
            raise VaultError("映射表内容格式异常")
        return entries

    def save(self, path: str, entries: List[dict]) -> None:
        """加密保存映射表。"""
        salt = os.urandom(SALT_LEN)
        fernet = Fernet(_derive_key(self.password, salt))
        payload = {
            "version": 1,
            "created": _now(),
            "entries": entries,
        }
        token = fernet.encrypt(json.dumps(payload, ensure_ascii=False).encode("utf-8"))
        parent = os.path.dirname(os.path.abspath(path))
        if parent and not os.path.isdir(parent):
            os.makedirs(parent, exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "wb") as f:
            f.write(MAGIC + salt + token)
        os.replace(tmp, path)

    def merge_save(self, path: str, new_entries: List[dict]) -> List[dict]:
        """合并新条目后保存（按 original 去重，保留首次映射）。"""
        try:
            existing = self.load(path) if os.path.isfile(path) else []
        except VaultError:
            raise
        seen = {e.get("original"): e for e in existing if isinstance(e, dict)}
        for item in new_entries:
            key = item.get("original")
            if key and key not in seen:
                seen[key] = item
        entries = list(seen.values())
        self.save(path, entries)
        return entries

    @staticmethod
    def to_reverse_mapping(entries: List[dict]) -> dict:
        """由条目构建 代号->原词 的反向映射。"""
        result = {}
        for item in entries:
            if not isinstance(item, dict):
                continue
            code = item.get("code")
            original = item.get("original")
            if code and original and str(code) not in result:
                result[str(code)] = str(original)
        return result
