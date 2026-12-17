# -*- coding: utf-8 -*-
"""版本化打包：自动递增版本号，保留历史版本，跨平台（Windows exe / macOS app）。

每次打包产物归档到 产物/vX.Y_YYYYMMDD_HHMMSS/ 文件夹，含程序与源码包。
Windows：文档脱敏工具_vX.Y.exe
macOS  ：文档脱敏工具_vX.Y.app

用法：python build.py
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import zipfile
from datetime import datetime

BASE = os.path.dirname(os.path.abspath(__file__))
EXE_PREFIX = "文档脱敏工具"
ARCHIVE_DIR = os.path.join(BASE, "产物")
VERSION_RE = re.compile(r"^%s_v(\d+)\.(\d+)\.(exe|app)$" % re.escape(EXE_PREFIX))
IS_MAC = sys.platform == "darwin"
# PyInstaller --add-data 分隔符：Windows 用 ;，其余用 :
SEP = ";" if os.name == "nt" else ":"

ICON_DIR = os.path.join(BASE, "resources", "icons")
ICON_FILE = "icon.icns" if IS_MAC else "icon.ico"

SKIP_DIRS = {
    "__pycache__", "build", "dist", ".venv", "logs", "maps",
    "_preview_home", "产物",
}
SKIP_FILES = {"_preview_task.png", "_preview_strategy.png", "_preview_macos.png"}


def existing_versions() -> list[tuple[int, int]]:
    """扫描根目录与归档目录，返回所有历史版本。"""
    found = []
    candidates = [os.path.join(BASE, name) for name in os.listdir(BASE)]
    if os.path.isdir(ARCHIVE_DIR):
        for root, dirs, files in os.walk(ARCHIVE_DIR):
            for name in dirs + files:
                candidates.append(os.path.join(root, name))
    for path in candidates:
        match = VERSION_RE.match(os.path.basename(path))
        if match:
            found.append((int(match.group(1)), int(match.group(2))))
    return found


def next_version() -> tuple[int, int]:
    # 允许通过环境变量强制指定版本（云端构建用它对齐当前版本）
    forced = (os.environ.get("BUILD_VERSION") or "").strip()
    if forced:
        match = re.match(r"^v?(\d+)\.(\d+)$", forced)
        if match:
            return int(match.group(1)), int(match.group(2))
    versions = existing_versions()
    legacy_names = [EXE_PREFIX + ".exe", EXE_PREFIX + ".app"]
    if not versions:
        for legacy in legacy_names:
            legacy_path = os.path.join(BASE, legacy)
            if os.path.isfile(legacy_path) or os.path.isdir(legacy_path):
                ext = legacy.rsplit(".", 1)[1]
                first = os.path.join(BASE, f"{EXE_PREFIX}_v1.1.{ext}")
                if not os.path.exists(first):
                    shutil.move(legacy_path, first)
                    versions.append((1, 1))
                break
    if not versions:
        return (1, 0)
    major, minor = max(versions)
    return (major, minor + 1)


def update_source_version(tag: str) -> None:
    path = os.path.join(BASE, "ui", "app.py")
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    updated = re.sub(
        r'^VERSION = "v\d+\.\d+"', 'VERSION = "%s"' % tag,
        text, count=1, flags=re.M
    )
    if updated != text:
        with open(path, "w", encoding="utf-8") as f:
            f.write(updated)


def make_source_zip(zip_path: str) -> None:
    """生成源码包（排除可执行程序、构建缓存与临时文件）。"""
    zip_abs = os.path.abspath(zip_path)
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for root, dirs, files in os.walk(BASE):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for name in files:
                full = os.path.join(root, name)
                if os.path.abspath(full) == zip_abs:
                    continue
                if name in SKIP_FILES:
                    continue
                if name.endswith((".exe", ".app", ".spec", ".zip")):
                    continue
                z.write(full, os.path.relpath(full, BASE))


def main() -> None:
    major, minor = next_version()
    tag = "v%d.%d" % (major, minor)
    target_name = "%s_%s" % (EXE_PREFIX, tag)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    archive_name = "%s_%s" % (tag, stamp)
    archive_dir = os.path.join(ARCHIVE_DIR, archive_name)
    os.makedirs(archive_dir, exist_ok=True)
    print("目标版本：%s（%s）" % (tag, "macOS app" if IS_MAC else "Windows exe"))
    print("归档目录：%s" % archive_dir)

    update_source_version(tag)

    icon = os.path.join(ICON_DIR, ICON_FILE)
    if not os.path.isfile(icon):
        print("警告：未找到图标 %s，将使用默认图标" % icon)
        icon = None

    command = [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
        "--onefile" if not IS_MAC else "--onedir",
        "--windowed", "--name", target_name,
    ]
    if icon:
        command += ["--icon", icon]
    resources = os.path.join(BASE, "resources")
    if os.path.isdir(resources):
        command += ["--add-data", f"{resources}{SEP}resources"]
    command.append("main.py")

    subprocess.run(command, cwd=BASE, check=True)

    ext = "app" if IS_MAC else "exe"
    source = os.path.join(BASE, "dist", f"{target_name}.{ext}")
    if not os.path.exists(source):
        raise RuntimeError("未找到打包产物：%s" % source)
    destination = os.path.join(archive_dir, f"{target_name}.{ext}")
    if os.path.exists(destination):
        if os.path.isdir(destination):
            shutil.rmtree(destination)
        else:
            os.remove(destination)
    shutil.move(source, destination)

    # 源码包随同版本一并归档
    zip_name = "源码_%s_%s.zip" % (EXE_PREFIX, tag)
    make_source_zip(os.path.join(archive_dir, zip_name))

    for folder in ("build", "dist"):
        path = os.path.join(BASE, folder)
        if os.path.isdir(path):
            shutil.rmtree(path)
    # 清理根目录残留的 spec 文件
    for name in os.listdir(BASE):
        if name.startswith(EXE_PREFIX) and name.endswith(".spec"):
            p = os.path.join(BASE, name)
            if os.path.isfile(p):
                os.remove(p)

    history = sorted(set(existing_versions()))
    print("打包完成：%s" % destination)
    print("源码包：%s" % os.path.join(archive_dir, zip_name))
    print("已保留版本：%s" % ", ".join("v%d.%d" % v for v in history))


if __name__ == "__main__":
    main()
