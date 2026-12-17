# -*- coding: utf-8 -*-
"""文档处理器：按格式对文本节点执行映射替换，尽量保留原有排版。"""
from __future__ import annotations

import os
from typing import Dict, Tuple

SUPPORTED_DOCS = (".docx", ".xlsx", ".xlsm", ".pptx", ".pdf")


def _apply(text, mapping: Dict[str, str]) -> Tuple[str, int]:
    """在单个字符串上执行全部替换，返回 (新文本, 替换次数)。"""
    if not isinstance(text, str):
        return text, 0
    hits = 0
    result = text
    for original, code in mapping.items():
        if original and original in result:
            hits += result.count(original)
            result = result.replace(original, code)
    return result, hits


# --------------------------------------------------------------------------
# DOCX
# --------------------------------------------------------------------------
def process_docx(src: str, dst: str, mapping: Dict[str, str]) -> int:
    from docx import Document

    doc = Document(src)
    hits = 0

    def walk_paragraph(paragraph):
        nonlocal hits
        for run in paragraph.runs:
            new_text, count = _apply(run.text, mapping)
            if count:
                run.text = new_text
                hits += count

    def walk_table(table):
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    walk_paragraph(paragraph)
                for nested in cell.tables:
                    walk_table(nested)

    for paragraph in doc.paragraphs:
        walk_paragraph(paragraph)
    for table in doc.tables:
        walk_table(table)

    for section in doc.sections:
        for container in (section.header, section.footer,
                          section.first_page_header, section.first_page_footer,
                          section.even_page_header, section.even_page_footer):
            try:
                for paragraph in container.paragraphs:
                    walk_paragraph(paragraph)
                for table in container.tables:
                    walk_table(table)
            except Exception:
                continue

    doc.save(dst)
    return hits


# --------------------------------------------------------------------------
# XLSX / XLSM
# --------------------------------------------------------------------------
def process_xlsx(src: str, dst: str, mapping: Dict[str, str]) -> int:
    from openpyxl import load_workbook

    keep_vba = src.lower().endswith(".xlsm")
    wb = load_workbook(src, keep_vba=keep_vba)
    hits = 0
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                if isinstance(cell.value, str):
                    new_value, count = _apply(cell.value, mapping)
                    if count:
                        cell.value = new_value
                        hits += count
        # 图表标题、系列名称中的文本
        for chart in getattr(ws, "_charts", []):
            try:
                if chart.title and chart.title.tx and chart.title.tx.rich:
                    for paragraph in chart.title.tx.rich.p:
                        for run in getattr(paragraph, "r", []):
                            if getattr(run, "t", None):
                                new_text, count = _apply(run.t, mapping)
                                if count:
                                    run.t = new_text
                                    hits += count
            except Exception:
                continue
    wb.save(dst)
    return hits


# --------------------------------------------------------------------------
# PPTX
# --------------------------------------------------------------------------
def process_pptx(src: str, dst: str, mapping: Dict[str, str]) -> int:
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE_TYPE

    prs = Presentation(src)
    hits = 0

    def walk_text_frame(text_frame):
        nonlocal hits
        for paragraph in text_frame.paragraphs:
            for run in paragraph.runs:
                new_text, count = _apply(run.text, mapping)
                if count:
                    run.text = new_text
                    hits += count

    def walk_shape(shape):
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            for child in shape.shapes:
                walk_shape(child)
        if getattr(shape, "has_text_frame", False):
            walk_text_frame(shape.text_frame)
        if getattr(shape, "has_table", False):
            for row in shape.table.rows:
                for cell in row.cells:
                    walk_text_frame(cell.text_frame)
        if getattr(shape, "has_chart", False):
            try:
                chart = shape.chart
                if chart.has_title:
                    for paragraph in chart.chart_title.text_frame.paragraphs:
                        for run in paragraph.runs:
                            new_text, count = _apply(run.text, mapping)
                            if count:
                                run.text = new_text
                                hits += count
            except Exception:
                pass

    for slide in prs.slides:
        for shape in slide.shapes:
            walk_shape(shape)
        try:
            if slide.has_notes_slide:
                notes = slide.notes_slide
                for shape in notes.shapes:
                    walk_shape(shape)
        except Exception:
            pass
    prs.save(dst)
    return hits


# --------------------------------------------------------------------------
# PDF（文本型）
# --------------------------------------------------------------------------
def _pdf_font_config():
    """返回 (fontname, fontfile, use_name)，跨平台查找简体中文字体。

    Windows：微软雅黑 / 黑体 / 宋体；macOS：苹方 / 黑体-简 / 华文黑体；
    Linux：文泉驿 / Noto Sans CJK。均不可用时使用 PyMuPDF 内置 china-s。
    """
    system_fonts = [
        # Windows
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\simsun.ttc",
        # macOS
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Light.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/Library/Fonts/Arial Unicode.ttf",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
        # Linux
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    ]
    for font_path in system_fonts:
        if os.path.isfile(font_path):
            return ("china-s", font_path, "F0")
    return ("china-s", None, "china-s")


def process_pdf(src: str, dst: str, mapping: Dict[str, str]) -> int:
    """以遮盖(redaction)方式真正删除原文本，再在原位置写入替换文本。"""
    import pymupdf as fitz

    fontname, fontfile, use_name = _pdf_font_config()
    doc = fitz.open(src)
    hits = 0

    try:
        for page in doc:
            # 若使用系统字体，需先注册到页面
            if fontfile:
                page.insert_font(fontname=use_name, fontfile=fontfile)

            for original, code in mapping.items():
                try:
                    rects = page.search_for(original)
                except Exception:
                    rects = []
                if not rects:
                    continue

                # 收集原文本字号，尽量沿用
                size_candidates = []
                for word in page.get_text("dict").get("blocks", []):
                    for line in word.get("lines", []):
                        for span in line.get("spans", []):
                            if original in span.get("text", ""):
                                size_candidates.append(span.get("size", 10))
                fontsize = max(6.0, min(14.0, (size_candidates[0] if size_candidates else 10.0)))

                for rect in rects:
                    page.add_redact_annot(rect, fill=(1, 1, 1))
                page.apply_redactions(images=0)

                if fontfile:
                    page.insert_font(fontname=use_name, fontfile=fontfile)
                for rect in rects:
                    point = (rect.x0, rect.y0 + fontsize * 1.05)
                    try:
                        page.insert_text(
                            point, str(code),
                            fontname=use_name,
                            fontsize=fontsize,
                            color=(0, 0, 0),
                            overlay=True,
                        )
                        hits += 1
                    except Exception:
                        # 插入失败时仍已完成遮盖，避免敏感信息残留
                        pass
        doc.save(dst, garbage=4, deflate=True)
    finally:
        doc.close()
    return hits


# --------------------------------------------------------------------------
# 统一调度
# --------------------------------------------------------------------------
def process_file(src: str, dst: str, mapping: Dict[str, str]) -> int:
    """按扩展名分发处理，返回替换次数。"""
    ext = os.path.splitext(src)[1].lower()
    if ext == ".docx":
        return process_docx(src, dst, mapping)
    if ext in (".xlsx", ".xlsm"):
        return process_xlsx(src, dst, mapping)
    if ext == ".pptx":
        return process_pptx(src, dst, mapping)
    if ext == ".pdf":
        return process_pdf(src, dst, mapping)
    raise ValueError(f"不支持的文档格式：{ext}")
