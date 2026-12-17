# -*- coding: utf-8 -*-
"""脱敏引擎：协调多张规则表、文档处理器与加密映射表。"""
from __future__ import annotations

import os
from collections import OrderedDict
from datetime import datetime
from typing import Callable, Iterable

from . import processors
from .backup import FileBackup
from .rules import load_rules
from .vault import Vault, VaultError


class DesensitizeEngine:
    """执行脱敏/还原任务。

    mode = "desensitize"：按 原词->代号 替换，并把映射写入加密映射表
    mode = "restore"    ：按 代号->原词 替换（规则表 + 映射表共同提供反向映射）

    多张规则表按传入顺序合并：先启用的表优先；同一原词冲突时保留先定义，
    并在 conflicts 中记录，供界面提示。
    """

    def __init__(self, rule_paths, password: str,
                 logger: Callable[[str], None] | None = None,
                 suffix: str = "_已脱敏",
                 restore_suffix: str = "_已还原",
                 version_tag: str = ""):
        if isinstance(rule_paths, str):
            rule_paths = [rule_paths]
        self.rule_paths = [p for p in rule_paths if p]

        self.mapping: OrderedDict = OrderedDict()
        self.meta = {"category": {}, "duplicate": [], "invalid": []}
        self.conflicts: list[str] = []

        for path in self.rule_paths:
            table, table_meta = load_rules(path)
            for original, code in table.items():
                if original in self.mapping:
                    self.conflicts.append(
                        f"原词「{original}」在 {os.path.basename(path)} 中重复定义，"
                        f"保留已生效映射「{self.mapping[original]}」"
                    )
                    continue
                self.mapping[original] = code
                self.meta["category"][original] = table_meta.get("category", {}).get(original, "")
            self.meta["duplicate"].extend(table_meta.get("duplicate", []))
            self.meta["invalid"].extend(table_meta.get("invalid", []))

        # 长词优先，避免短词先命中导致长词无法匹配
        self.mapping = OrderedDict(
            sorted(self.mapping.items(), key=lambda kv: len(str(kv[0])), reverse=True)
        )

        self.password = password
        self.logger = logger or (lambda msg: None)
        self.suffix = suffix or "_已脱敏"
        self.restore_suffix = restore_suffix or "_已还原"
        # 版本号标签，用于产物归档文件夹命名（形如 v1.5_20261217_083000）
        self.version_tag = (version_tag or "").strip()

    def _log(self, message: str) -> None:
        self.logger(message)

    @staticmethod
    def _sorted_reverse(mapping: dict) -> OrderedDict:
        """反向映射同样按长度降序排列。"""
        return OrderedDict(
            sorted(mapping.items(), key=lambda kv: len(str(kv[0])), reverse=True)
        )

    def build_reverse_mapping(self, map_path: str) -> OrderedDict:
        """构建还原用映射：规则表反向 + 加密映射表反向（映射表优先补充）。"""
        reverse = {code: original for original, code in self.mapping.items()}
        if map_path and os.path.isfile(map_path):
            try:
                vault = Vault(self.password)
                entries = vault.load(map_path)
                reverse.update(Vault.to_reverse_mapping(entries))
            except VaultError as exc:
                self._log(f"警告：映射表读取失败（{exc}），仅使用规则表还原。")
        return self._sorted_reverse(reverse)

    def _output_name(self, src: str, mode: str) -> str:
        """按模式生成输出文件名。"""
        name, ext = os.path.splitext(os.path.basename(src))
        if mode == "desensitize":
            if name.endswith(self.suffix):
                return name + ext
            return name + self.suffix + ext
        # 还原：把脱敏后缀替换为可配置的还原后缀，否则追加还原后缀
        restore_suffix = self.restore_suffix
        if name.endswith(self.suffix):
            return name[:-len(self.suffix)] + restore_suffix + ext
        if name.endswith(restore_suffix):
            return name + ext
        return name + restore_suffix + ext

    def _original_name(self, filename: str) -> str:
        """还原时把输出文件名还原为脱敏前文件名，用于定位加密备份。"""
        name, ext = os.path.splitext(filename)
        if name.endswith(self.suffix):
            return name[:-len(self.suffix)] + ext
        if name.endswith(self.restore_suffix):
            return name[:-len(self.restore_suffix)] + ext
        return filename

    def _unique_output_path(self, src: str, output_dir: str, mode: str) -> str:
        base = self._output_name(src, mode)
        name, ext = os.path.splitext(base)
        target = os.path.join(output_dir, base)
        index = 1
        while os.path.exists(target):
            target = os.path.join(output_dir, f"{name}({index}){ext}")
            index += 1
        return target

    def run(self, files: Iterable[str], output_dir: str, mode: str,
            map_path: str | None = None,
            progress_cb: Callable[[int, int], None] | None = None) -> dict:
        """批量处理文件，返回统计结果。"""
        if not files:
            raise ValueError("未选择待处理文件")

        # 每次任务单独归档：在输出目录下建立「版本号_YYYYMMDD_HHMMSS」子文件夹
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        folder_name = f"{self.version_tag}_{stamp}" if self.version_tag else stamp
        actual_output = os.path.join(output_dir, folder_name)
        os.makedirs(actual_output, exist_ok=True)

        if map_path is None:
            map_path = os.path.join(output_dir, "脱敏映射表.map")

        if mode == "desensitize":
            if not self.mapping:
                raise ValueError("脱敏模式需要至少一张启用的规则表")
            mapping = self.mapping
            for conflict in self.conflicts:
                self._log(f"规则冲突：{conflict}")
        elif mode == "restore":
            mapping = self.build_reverse_mapping(map_path)
        else:
            raise ValueError(f"未知模式：{mode}")

        # PDF 原件加密备份（仅脱敏时写入，还原时优先取回以保证无损）
        backup_path = map_path + ".bak"
        backup = FileBackup(backup_path, self.password)
        if mode == "restore":
            try:
                backup.load()
                if backup.files:
                    self._log(f"已加载加密原件备份（{len(backup.files)} 个文件）")
            except VaultError as exc:
                self._log(f"警告：原件备份不可用（{exc}），还原可能不完整。")

        file_list: list[str] = [f for f in files if os.path.isfile(f)]
        total = len(file_list)
        stats = {
            "total": total, "succeeded": 0, "failed": 0, "skipped": 0, "hits": 0,
            "output_dir": actual_output,
        }

        for index, src in enumerate(file_list, start=1):
            ext = os.path.splitext(src)[1].lower()
            if ext not in processors.SUPPORTED_DOCS:
                self._log(f"跳过（不支持的格式）：{os.path.basename(src)}")
                stats["skipped"] += 1
                if progress_cb:
                    progress_cb(index, total)
                continue

            dst = self._unique_output_path(src, actual_output, mode)
            filename = os.path.basename(src)

            # 还原优先走加密原件备份，保证 PDF 等格式无损恢复
            if mode == "restore":
                original_key = self._original_name(filename)
                raw = backup.get(original_key)
                if raw is not None:
                    try:
                        with open(dst, "wb") as f:
                            f.write(raw)
                        stats["succeeded"] += 1
                        self._log(f"从加密备份完整还原：{filename} → {os.path.basename(dst)}")
                    except Exception as exc:
                        stats["failed"] += 1
                        self._log(f"备份写入失败：{filename}（{exc}）")
                    if progress_cb:
                        progress_cb(index, total)
                    continue

            try:
                hits = processors.process_file(src, dst, mapping)
                stats["hits"] += hits
                stats["succeeded"] += 1
                self._log(f"完成：{filename} → {os.path.basename(dst)}，替换 {hits} 处")
                if mode == "desensitize" and ext == ".pdf":
                    try:
                        with open(src, "rb") as f:
                            backup.add(filename, f.read())
                    except Exception:
                        pass
            except Exception as exc:
                stats["failed"] += 1
                self._log(f"失败：{filename}（{exc}）")
                if os.path.exists(dst):
                    try:
                        os.remove(dst)
                    except OSError:
                        pass
            if progress_cb:
                progress_cb(index, total)

        if mode == "desensitize":
            try:
                vault = Vault(self.password)
                entries = vault.new_entries(self.mapping, self.meta.get("category", {}))
                vault.merge_save(map_path, entries)
                self._log(f"映射表已加密保存：{map_path}")
            except VaultError as exc:
                self._log(f"警告：映射表保存失败（{exc}），本次将无法还原。")
            if backup.files:
                try:
                    backup.save()
                    self._log(f"PDF 原件已加密备份：{backup_path}")
                except Exception as exc:
                    self._log(f"警告：原件备份保存失败（{exc}），PDF 将无法无损还原。")

        return stats
