# -*- coding: utf-8 -*-
"""程序目录与默认数据目录解析。

打包后以 exe 所在目录为基准，确保日志与映射表可随程序整体迁移；
开发态以项目根目录为基准，便于调试。
"""
from __future__ import annotations

import os
import sys


def app_dir() -> str:
    """返回程序所在目录（非临时解压目录）。"""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def default_log_dir() -> str:
    return os.path.join(app_dir(), "logs")


def default_map_dir() -> str:
    return os.path.join(app_dir(), "maps")


def ensure_dir(path: str) -> str:
    if path:
        os.makedirs(path, exist_ok=True)
    return path


def resource_path(relative: str) -> str:
    """定位随程序分发的资源（兼容 PyInstaller onefile 与源码运行）。

    relative 形如 "icons/icon.png"，资源根目录为项目内的 resources/。
    """
    if getattr(sys, "frozen", False):
        base = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    else:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "resources", relative.replace("/", os.sep))


def icon_path() -> str:
    """返回 PNG 图标路径，供 Qt 窗口图标使用（跨平台通用）。"""
    return resource_path("icons/icon.png")
