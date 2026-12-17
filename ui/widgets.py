# -*- coding: utf-8 -*-
"""自定义界面控件：拖拽上传区、顶部横幅。"""
from __future__ import annotations

import os

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QVBoxLayout, QLabel, QPushButton, QSizePolicy,
)


class DropZone(QFrame):
    """支持拖入文件或文件夹的上传区。"""

    files_dropped = Signal(list)
    folder_dropped = Signal(str)
    pick_files = Signal()
    pick_folder = Signal()

    def __init__(self):
        super().__init__()
        self.setObjectName("dropzone")
        self.setAcceptDrops(True)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMinimumHeight(190)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(8)

        icon = QLabel("↑")
        icon.setFixedSize(58, 58)
        icon.setAlignment(Qt.AlignCenter)
        icon.setFont(QFont("Segoe UI", 28))
        icon.setStyleSheet(
            "background:#F0F6FF; color:#007AFF; border-radius:29px;"
            "border:1px solid #DCE8FB;"
        )
        layout.addWidget(icon, alignment=Qt.AlignCenter)

        hint = QLabel("将文件或文件夹拖放到这里，开始脱敏")
        hint.setObjectName("drop_hint")
        hint.setAlignment(Qt.AlignCenter)
        layout.addWidget(hint)

        sub = QLabel("支持单个文件，也可以选择整个文件夹。")
        sub.setObjectName("drop_sub")
        sub.setAlignment(Qt.AlignCenter)
        layout.addWidget(sub)

        row = QHBoxLayout()
        row.setAlignment(Qt.AlignCenter)
        btn_files = QPushButton("选择文件")
        btn_files.setObjectName("primary")
        btn_files.setFixedWidth(108)
        btn_files.clicked.connect(self.pick_files.emit)
        btn_folder = QPushButton("选择文件夹")
        btn_folder.setFixedWidth(108)
        btn_folder.clicked.connect(self.pick_folder.emit)
        row.addWidget(btn_files)
        row.addWidget(btn_folder)
        layout.addLayout(row)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.setObjectName("dropzone_active")
            self.setStyleSheet(self.styleSheet())

    def dragLeaveEvent(self, event):
        self.setObjectName("dropzone")
        self.setStyleSheet(self.styleSheet())

    def dropEvent(self, event):
        self.setObjectName("dropzone")
        self.setStyleSheet(self.styleSheet())
        paths = [u.toLocalFile() for u in event.mimeData().urls() if u.toLocalFile()]
        files, folders = [], []
        for path in paths:
            if os.path.isdir(path):
                folders.append(path)
            elif os.path.isfile(path):
                files.append(path)
        if files:
            self.files_dropped.emit(files)
        for folder in folders:
            self.folder_dropped.emit(folder)
        event.acceptProposedAction()


class Banner(QFrame):
    """顶部渐变横幅。"""

    def __init__(self, title: str, subtitle: str, badges: tuple[str, ...]):
        super().__init__()
        self.setObjectName("banner")
        self.setMinimumHeight(86)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(18, 10, 18, 10)

        left = QVBoxLayout()
        left.setSpacing(4)
        label_title = QLabel(title)
        label_title.setObjectName("banner_title")
        label_sub = QLabel(subtitle)
        label_sub.setObjectName("banner_sub")
        left.addWidget(label_title)
        left.addWidget(label_sub)
        layout.addLayout(left)
        layout.addStretch()

        for text in badges:
            badge = QLabel(text)
            badge.setObjectName("badge")
            layout.addWidget(badge)
