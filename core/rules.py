# -*- coding: utf-8 -*-
"""规则表读写模块：支持 Excel(.xlsx/.xlsm) 与 CSV(.csv) 映射表。

规则表格式（首行为表头）：
    A 列：原词（敏感信息原文）
    B 列：代号（脱敏替换值，如 gs0001）
    C 列：类别/备注（可选，如"公司名称""人名"）
"""
from __future__ import annotations

import csv
import os
from collections import OrderedDict
from typing import Tuple

from openpyxl import Workbook, load_workbook

SUPPORTED_RULE_EXTS = (".xlsx", ".xlsm", ".csv")

HEADERS = ("原词", "代号", "类别/备注")


def create_template(path: str) -> None:
    """生成规则表模板文件。"""
    ext = os.path.splitext(path)[1].lower()
    rows = [
        ("公司A", "gs0001", "公司名称"),
        ("公司B", "gs0002", "公司名称"),
        ("张三", "ps0001", "人名"),
        ("示例专用章", "seal001", "印章"),
    ]
    if ext == ".csv":
        with open(path, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(HEADERS)
            writer.writerows(rows)
    else:
        wb = Workbook()
        ws = wb.active
        ws.title = "脱敏规则"
        ws.append(HEADERS)
        for row in rows:
            ws.append(row)
        ws.column_dimensions["A"].width = 32
        ws.column_dimensions["B"].width = 18
        ws.column_dimensions["C"].width = 20
        wb.save(path)


def _read_csv(path: str) -> list[list[str]]:
    last_error = None
    for enc in ("utf-8-sig", "gbk", "utf-16"):
        try:
            with open(path, "r", encoding=enc, newline="") as f:
                return [list(row) for row in csv.reader(f)]
        except (UnicodeDecodeError, UnicodeError) as exc:
            last_error = exc
    raise ValueError(f"无法识别 CSV 编码：{last_error}")


def _looks_like_header(row) -> bool:
    """判断一行是否为表头（A列为原词类字样且B列为代号类字样）。"""
    if not row or len(row) < 2:
        return False
    first = str(row[0] or "").strip() if row[0] is not None else ""
    second = str(row[1] or "").strip() if row[1] is not None else ""
    header_first = {"原词", "原文", "敏感词", "敏感信息", "原始词", "原始",
                    "original", "source", "关键词"}
    header_second = {"代号", "替换", "替换值", "映射", "映射值", "脱敏值",
                     "code", "target", "mask", "replacement"}
    return first in header_first or second in header_second


def load_rules(path: str) -> Tuple[OrderedDict, dict]:
    """读取规则表，返回 (原词->代号 映射, 元信息)。

    元信息包含 category（原词->类别）与 duplicate（重复原词列表）。
    """
    if not os.path.isfile(path):
        raise FileNotFoundError(f"规则表不存在：{path}")
    ext = os.path.splitext(path)[1].lower()
    if ext not in SUPPORTED_RULE_EXTS:
        raise ValueError(f"不支持的规则表格式：{ext}，支持 {SUPPORTED_RULE_EXTS}")

    if ext == ".csv":
        raw_rows = _read_csv(path)
    else:
        wb = load_workbook(path, read_only=True, data_only=True)
        ws = wb.worksheets[0]
        raw_rows = [list(row) for row in ws.iter_rows(values_only=True)]
        wb.close()

    mapping: OrderedDict = OrderedDict()
    meta = {"category": {}, "duplicate": [], "invalid": []}

    for index, row in enumerate(raw_rows, start=1):
        # 智能判断表头：仅当首行同时含「原词/原文」与「代号/替换」等表头特征时跳过，
        # 否则第一行同样作为有效映射数据处理。
        if index == 1 and _looks_like_header(row):
            continue
        if not row or len(row) < 2:
            continue
        original = row[0]
        code = row[1]
        if original is None or code is None:
            continue
        original = str(original).strip()
        code = str(code).strip()
        if not original or not code:
            continue
        if original == code:
            meta["invalid"].append(f"第{index}行：原词与代号相同，已跳过")
            continue
        if original in mapping:
            meta["duplicate"].append(f"第{index}行：原词「{original}」重复，已保留首次定义")
            continue
        mapping[original] = code
        if len(row) >= 3 and row[2] is not None:
            meta["category"][original] = str(row[2]).strip()

    if not mapping:
        raise ValueError("规则表中未读取到任何有效映射，请检查 A 列（原词）与 B 列（代号）。")
    return mapping, meta
