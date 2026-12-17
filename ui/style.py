# -*- coding: utf-8 -*-
"""界面样式：macOS 视觉风格（全平台统一）。

特征：系统蓝强调色、大圆角、细腻边框、充足留白、浅色毛玻璃质感。
QSS 不支持真实阴影，故以双层边框与浅背景模拟层次。
"""
import sys

# 跨平台系统字体栈：macOS 用 SF Pro / 苹方，Windows 用 Segoe UI / 微软雅黑
if sys.platform == "darwin":
    FONT_STACK = (
        '"SF Pro Text", "-apple-system", "PingFang SC", '
        '"Helvetica Neue", sans-serif'
    )
else:
    FONT_STACK = (
        '"Segoe UI", "Microsoft YaHei UI", "Microsoft YaHei", '
        '"PingFang SC", "Helvetica Neue", sans-serif'
    )

MONO_STACK = '"SF Mono", "JetBrains Mono", "Consolas", "Menlo", monospace'

QSS = f"""
/* ============ 基础 ============ */
QMainWindow, QWidget#central {{
    background: #F5F5F7;
    font-family: {FONT_STACK};
}}

/* ============ 左侧导航（浅色毛玻璃） ============ */
QWidget#sidebar {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 #FAFAFC, stop:0.6 #F2F2F5, stop:1 #EBEBF0);
    border-right: 1px solid #E2E2E8;
}}
QLabel#brand_title {{
    font-size: 15px;
    font-weight: 600;
    color: #1D1D1F;
}}
QLabel#brand_sub {{
    font-size: 10px;
    color: #86868B;
}}
QLabel#brand_mark {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                stop:0 #0A84FF, stop:1 #5E5CE6);
    border-radius: 11px;
}}
QPushButton#nav_item {{
    text-align: left;
    padding-left: 16px;
    border: 1px solid transparent;
    border-radius: 10px;
    background: transparent;
    color: #48484A;
    font-size: 12px;
    min-height: 36px;
}}
QPushButton#nav_item:hover {{
    background: #EDEDF1;
    color: #1D1D1F;
}}
QPushButton#nav_item:checked {{
    background: #FFFFFF;
    color: #007AFF;
    font-weight: 600;
    border: 1px solid #E0E0E6;
}}
QLabel#slogan {{
    color: #8E8E96;
    font-size: 12px;
    font-weight: 600;
}}
QLabel#version {{
    color: #AEAEB5;
    font-size: 9px;
}}
QWidget#side_deco {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                stop:0 #F0F4FF, stop:0.5 #F5F0FF, stop:1 #FCF0F7);
    border: 1px solid #E6E6EE;
    border-radius: 16px;
}}

/* ============ 顶部横幅 ============ */
QFrame#banner {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 #FFFFFF, stop:0.55 #F7F9FF, stop:1 #FBF7FF);
    border: 1px solid #E8E8EE;
    border-radius: 16px;
}}
QLabel#banner_title {{
    font-size: 16px;
    font-weight: 600;
    color: #1D1D1F;
}}
QLabel#banner_sub {{
    font-size: 11px;
    color: #86868B;
}}
QLabel#badge {{
    background: #F2F2F7;
    color: #5B5B63;
    border: 1px solid #E5E5EA;
    border-radius: 12px;
    padding: 5px 12px;
    font-size: 10px;
}}

/* ============ 卡片 / 分组 ============ */
QGroupBox {{
    background: #FFFFFF;
    border: 1px solid #E8E8EE;
    border-radius: 14px;
    margin-top: 14px;
    font-size: 12px;
    color: #1D1D1F;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    left: 14px;
    padding: 0 6px;
    color: #48484A;
    font-weight: 600;
}}

/* ============ 拖拽区 ============ */
QFrame#dropzone {{
    background: #FFFFFF;
    border: 2px dashed #D2D2D7;
    border-radius: 18px;
}}
QFrame#dropzone_active {{
    background: #F5F9FF;
    border: 2px dashed #007AFF;
    border-radius: 18px;
}}
QLabel#drop_hint {{
    font-size: 13px;
    color: #1D1D1F;
    font-weight: 600;
}}
QLabel#drop_sub {{
    font-size: 11px;
    color: #86868B;
}}

/* ============ 按钮 ============ */
QPushButton {{
    background: #FFFFFF;
    color: #1D1D1F;
    border: 1px solid #D2D2D7;
    border-radius: 9px;
    padding: 6px 14px;
    font-size: 12px;
}}
QPushButton:hover {{
    background: #F7F7F9;
    border-color: #BFBFC6;
}}
QPushButton:pressed {{
    background: #EDEDF1;
}}
QPushButton#primary {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 #0A84FF, stop:1 #0071E3);
    color: #FFFFFF;
    border: 1px solid #0071E3;
    border-radius: 10px;
    padding: 8px 20px;
    font-weight: 600;
}}
QPushButton#primary:hover {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 #3395FF, stop:1 #007AFF);
}}
QPushButton#primary:disabled {{
    background: #C7C7CC;
    color: #F5F5F7;
    border-color: #C7C7CC;
}}
QPushButton#danger {{
    color: #FF3B30;
    border-color: #F0C8C6;
}}

/* ============ 输入控件 ============ */
QLineEdit {{
    border: 1px solid #D2D2D7;
    border-radius: 9px;
    padding: 6px 10px;
    background: #FFFFFF;
    font-size: 12px;
    color: #1D1D1F;
}}
QLineEdit:focus {{
    border-color: #007AFF;
}}
QCheckBox, QRadioButton {{
    font-size: 12px;
    color: #1D1D1F;
}}
QCheckBox::indicator, QRadioButton::indicator {{
    width: 15px;
    height: 15px;
}}
QCheckBox::indicator:unchecked {{
    border: 1px solid #C7C7CC;
    border-radius: 4px;
    background: #FFFFFF;
}}
QCheckBox::indicator:checked {{
    border: 1px solid #007AFF;
    border-radius: 4px;
    background: #007AFF;
}}
QRadioButton::indicator:unchecked {{
    border: 1px solid #C7C7CC;
    border-radius: 8px;
    background: #FFFFFF;
}}
QRadioButton::indicator:checked {{
    border: 4px solid #FFFFFF;
    border-radius: 8px;
    background: #007AFF;
}}

/* ============ 列表 / 表格 ============ */
QListWidget, QTableWidget, QTreeWidget {{
    background: #FFFFFF;
    border: 1px solid #E8E8EE;
    border-radius: 12px;
    font-size: 12px;
    color: #1D1D1F;
}}
QListWidget::item, QTableWidget::item {{
    padding: 5px;
    border-radius: 6px;
}}
/* 选中态使用淡灰，不使用蓝色整行高亮；启用与否仅由复选框方框表达 */
QListWidget::item:selected, QTableWidget::item:selected {{
    background: #F0F0F5;
    color: #1D1D1F;
    border: none;
}}
QListWidget::item:hover {{
    background: #F7F7F9;
}}
QTableWidget::item:hover {{
    background: #F7F7F9;
}}

/* ============ 新建任务：规则条目 ============ */
QWidget#rule_item {{
    background: #FFFFFF;
    border: 1px solid #E8E8EE;
    border-radius: 10px;
}}
QCheckBox#rule_check {{
    font-size: 12px;
    font-weight: 600;
    color: #1D1D1F;
    spacing: 8px;
}}
QCheckBox#rule_check::indicator {{
    width: 17px;
    height: 17px;
}}
QLabel#rule_path {{
    font-size: 10px;
    color: #86868B;
    padding-left: 25px;
}}
QHeaderView::section {{
    background: #F5F5F7;
    color: #48484A;
    border: none;
    border-bottom: 1px solid #E8E8EE;
    padding: 7px;
    font-weight: 600;
}}

/* ============ 文本 / 进度 ============ */
QTextEdit {{
    background: #FFFFFF;
    border: 1px solid #E8E8EE;
    border-radius: 12px;
    font-size: 11px;
    font-family: {MONO_STACK};
    color: #1D1D1F;
}}
QProgressBar {{
    border: 1px solid #D2D2D7;
    border-radius: 9px;
    background: #FFFFFF;
    text-align: center;
    font-size: 11px;
}}
QProgressBar::chunk {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 #0A84FF, stop:1 #5E5CE6);
    border-radius: 8px;
}}
QLabel {{ color: #1D1D1F; }}
QToolTip {{
    background: #FFFFFF;
    color: #1D1D1F;
    border: 1px solid #D2D2D7;
    border-radius: 8px;
    padding: 5px;
}}

/* ============ 滚动条 ============ */
QScrollBar:vertical {{
    background: transparent;
    width: 10px;
    margin: 4px;
}}
QScrollBar::handle:vertical {{
    background: #C7C7CC;
    border-radius: 5px;
    min-height: 24px;
}}
QScrollBar::handle:vertical:hover {{
    background: #AEAEB5;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}
QScrollBar:horizontal {{
    background: transparent;
    height: 10px;
    margin: 4px;
}}
QScrollBar::handle:horizontal {{
    background: #C7C7CC;
    border-radius: 5px;
    min-width: 24px;
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0;
}}
"""
