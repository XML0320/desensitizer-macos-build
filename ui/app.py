# -*- coding: utf-8 -*-
"""文档脱敏工具 — 四页导航图形界面（仿 MaskingX 视觉风格）。"""
from __future__ import annotations

import os
import shutil
import sys
from datetime import datetime

from PySide6.QtCore import Qt, QThread, Signal, QSize
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLabel, QLineEdit, QPushButton, QRadioButton, QButtonGroup, QCheckBox,
    QListWidget, QListWidgetItem, QTableWidget, QTableWidgetItem, QHeaderView,
    QAbstractItemView, QTextEdit, QProgressBar, QFileDialog, QMessageBox,
    QGroupBox, QFrame, QStackedWidget, QScrollArea, QDialog, QInputDialog,
)

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE not in sys.path:
    sys.path.insert(0, BASE)

from core import processors
from core.engine import DesensitizeEngine
from core.paths import (
    app_dir, default_log_dir, default_map_dir, ensure_dir, icon_path,
)
from core.rules import create_template, load_rules
from core.store import Store
from ui.style import QSS
from ui.widgets import Banner, DropZone

APP_TITLE = "文档脱敏工具"
VERSION = "v1.5"


# ================================================================ Worker
class Worker(QThread):
    log_signal = Signal(str)
    progress_signal = Signal(int, int)
    done_signal = Signal(object, object)
    error_signal = Signal(str)

    def __init__(self, params: dict, store: Store, task_id: str):
        super().__init__()
        self.params = params
        self.store = store
        self.task_id = task_id
        self.log_buffer: list[str] = []

    def run(self):
        try:
            def logger(message: str):
                line = f"[{datetime.now().strftime('%H:%M:%S')}] {message}"
                self.log_buffer.append(line)
                self.log_signal.emit(line)

            def progress_cb(current: int, total: int):
                self.progress_signal.emit(current, total)

            p = self.params
            engine = DesensitizeEngine(
                p["rule_paths"], p["password"], logger=logger,
                suffix=p["suffix"], restore_suffix=p["restore_suffix"],
                version_tag=p.get("version_tag", ""),
            )
            stats = engine.run(
                p["files"], p["output"], p["mode"], p["map"], progress_cb
            )
            actual_output = stats.get("output_dir") or p["output"]
            logger(f"产物归档目录：{actual_output}")

            log_path = ""
            try:
                log_dir = p.get("log_dir") or default_log_dir()
                ensure_dir(log_dir)
                prefix = "脱敏日志" if p["mode"] == "desensitize" else "还原日志"
                log_path = os.path.join(
                    log_dir, "%s_%s.txt" % (prefix, datetime.now().strftime("%Y%m%d_%H%M%S"))
                )
                with open(log_path, "w", encoding="utf-8") as f:
                    f.write("\n".join(self.log_buffer))
            except Exception:
                log_path = ""

            self.store.update_task(
                self.task_id, status="completed",
                finished=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                stats=stats, logs=self.log_buffer,
                map=p["map"] or "", output=actual_output, log_path=log_path,
            )
            self.done_signal.emit(stats, log_path)
        except Exception as exc:
            self.store.update_task(
                self.task_id, status="failed",
                finished=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                error=str(exc), logs=self.log_buffer,
            )
            self.error_signal.emit(str(exc))


# ================================================================ MainWindow
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_TITLE} {VERSION}（本地运行，数据不出本机）")
        icon_file = icon_path()
        if os.path.isfile(icon_file):
            self.setWindowIcon(QIcon(icon_file))
        self.resize(1080, 780)
        self.setMinimumSize(960, 700)
        self.store = Store()
        self.worker: Worker | None = None
        self._build_ui()

    def _build_ui(self):
        central = QWidget()
        central.setObjectName("central")
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ---------------- 侧边栏 ----------------
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(212)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(16, 18, 12, 14)
        side.setSpacing(6)

        brand_row = QHBoxLayout()
        mark = QLabel("盾")
        mark.setObjectName("brand_mark")
        mark.setFixedSize(38, 38)
        mark.setAlignment(Qt.AlignCenter)
        mark.setStyleSheet(
            "background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #0A84FF,stop:1 #5E5CE6);"
            "color:white;border-radius:11px;font-weight:bold;font-size:16px;"
        )
        brand_text = QVBoxLayout()
        brand_text.setSpacing(0)
        t = QLabel(APP_TITLE)
        t.setObjectName("brand_title")
        s = QLabel("数据双向脱敏与还原工具")
        s.setObjectName("brand_sub")
        brand_text.addWidget(t)
        brand_text.addWidget(s)
        brand_row.addWidget(mark)
        brand_row.addLayout(brand_text)
        side.addLayout(brand_row)
        side.addSpacing(14)

        self.nav_group = QButtonGroup()
        self.nav_buttons: list[QPushButton] = []
        for index, text in enumerate(("新建任务", "任务列表", "脱敏策略", "系统设置")):
            btn = QPushButton(text)
            btn.setObjectName("nav_item")
            btn.setCheckable(True)
            btn.setChecked(index == 0)
            btn.clicked.connect(lambda _checked, i=index: self._switch(i))
            self.nav_group.addButton(btn, index)
            self.nav_buttons.append(btn)
            side.addWidget(btn)

        side.addStretch()

        deco = QFrame()
        deco.setObjectName("side_deco")
        deco.setFixedHeight(132)
        deco_layout = QVBoxLayout(deco)
        deco_layout.setContentsMargins(14, 10, 14, 8)
        deco_layout.addStretch()
        slogan = QLabel("让敏感数据\n只留在你的电脑里")
        slogan.setObjectName("slogan")
        deco_layout.addWidget(slogan)
        ver = QLabel(VERSION)
        ver.setObjectName("version")
        deco_layout.addWidget(ver)
        side.addWidget(deco)
        root.addWidget(sidebar)

        # ---------------- 页面区 ----------------
        self.stack = QStackedWidget()
        self.task_page = TaskPage(self)
        self.history_page = HistoryPage(self)
        self.strategy_page = StrategyPage(self)
        self.settings_page = SettingsPage(self)
        for page in (self.task_page, self.history_page, self.strategy_page, self.settings_page):
            self.stack.addWidget(page)
        root.addWidget(self.stack)

    def _switch(self, index: int):
        self.stack.setCurrentIndex(index)
        if index == 0:
            self.task_page.refresh_strategies()
            self.task_page.refresh_suffix_hint()
        elif index == 1:
            self.history_page.refresh()
        elif index == 2:
            self.strategy_page.refresh()
        elif index == 3:
            self.settings_page.refresh()


# ================================================================ TaskPage
class TaskPage(QWidget):
    def __init__(self, main: MainWindow):
        super().__init__()
        self.main = main
        self.files: list[str] = []
        self._build()

    def _build(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        holder = QWidget()
        layout = QVBoxLayout(holder)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(12)
        scroll.setWidget(holder)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

        layout.addWidget(Banner(
            "数据双向脱敏与还原工具",
            "本地运行 · 不联网 · 数据不出本机，保障敏感数据的安全合规处理",
            ("本地运行", "不联网", "数据不出本机"),
        ))

        # 模式
        mode_box = QGroupBox("处理模式")
        mode_row = QHBoxLayout(mode_box)
        self.rb_desens = QRadioButton("脱敏（原词 → 代号，输出名加「_已脱敏」）")
        self.rb_restore = QRadioButton("还原（代号 → 原词，输出名加「_已还原」）")
        self.rb_desens.setChecked(True)
        group = QButtonGroup()
        group.addButton(self.rb_desens)
        group.addButton(self.rb_restore)
        mode_row.addWidget(self.rb_desens)
        mode_row.addWidget(self.rb_restore)
        mode_row.addStretch()
        layout.addWidget(mode_box)

        # 规则表勾选
        strategy_box = QGroupBox("启用规则表（可勾选多张，在「脱敏策略」页管理）")
        strategy_layout = QVBoxLayout(strategy_box)
        self.strategy_list = QListWidget()
        self.strategy_list.setMinimumHeight(150)
        self.strategy_list.setMaximumHeight(210)
        strategy_layout.addWidget(self.strategy_list)
        layout.addWidget(strategy_box)

        # 拖拽区
        self.drop = DropZone()
        self.drop.pick_files.connect(self._pick_files)
        self.drop.pick_folder.connect(self._pick_folder)
        self.drop.files_dropped.connect(self._add_paths)
        self.drop.folder_dropped.connect(self._add_folder)
        layout.addWidget(self.drop)

        # 文件列表
        file_box = QGroupBox("已选择文件")
        file_layout = QVBoxLayout(file_box)
        self.file_list = QListWidget()
        self.file_list.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.file_list.setMaximumHeight(104)
        file_layout.addWidget(self.file_list)
        btn_row = QHBoxLayout()
        for text, slot in (("移除选中", self._remove_selected), ("清空", self._clear_files)):
            b = QPushButton(text)
            b.setFixedWidth(90)
            b.clicked.connect(slot)
            btn_row.addWidget(b)
        btn_row.addStretch()
        file_layout.addLayout(btn_row)
        layout.addWidget(file_box)

        # 参数
        param_box = QGroupBox("运行参数")
        form = QFormLayout(param_box)
        form.setLabelAlignment(Qt.AlignRight)
        self.pwd_edit = QLineEdit()
        self.pwd_edit.setEchoMode(QLineEdit.Password)
        self.pwd_edit.setPlaceholderText("脱敏时设置密码；还原时输入原密码")
        self.pwd2_edit = QLineEdit()
        self.pwd2_edit.setEchoMode(QLineEdit.Password)
        self.pwd2_edit.setPlaceholderText("脱敏时再次输入密码确认")
        self.output_edit = QLineEdit()
        self.output_edit.setPlaceholderText("输出目录")
        self.map_edit = QLineEdit()
        self.map_edit.setPlaceholderText("还原时选择 .map 文件；脱敏留空则存入默认映射表目录")
        btn_out = QPushButton("选择…")
        btn_out.setFixedWidth(70)
        btn_out.clicked.connect(self._browse_output)
        btn_map = QPushButton("选择…")
        btn_map.setFixedWidth(70)
        btn_map.clicked.connect(self._browse_map)
        out_row = QHBoxLayout()
        out_row.addWidget(self.output_edit)
        out_row.addWidget(btn_out)
        map_row = QHBoxLayout()
        map_row.addWidget(self.map_edit)
        map_row.addWidget(btn_map)
        form.addRow("映射表密码：", self.pwd_edit)
        form.addRow("确认密码：", self.pwd2_edit)
        form.addRow("输出目录：", out_row)
        form.addRow("映射表位置：", map_row)
        layout.addWidget(param_box)

        # 执行
        action = QHBoxLayout()
        self.run_btn = QPushButton("开始处理")
        self.run_btn.setObjectName("primary")
        self.run_btn.setFixedWidth(140)
        self.run_btn.clicked.connect(self._run)
        self.progress = QProgressBar()
        self.progress.setValue(0)
        action.addWidget(self.run_btn)
        action.addWidget(self.progress)
        layout.addLayout(action)

        log_box = QGroupBox("运行日志")
        log_layout = QVBoxLayout(log_box)
        self.log_view = QTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setFixedHeight(110)
        self.log_view.setFont(QFont("Consolas", 9))
        log_layout.addWidget(self.log_view)
        layout.addWidget(log_box)

        settings = self.main.store.get_settings()
        self.output_edit.setText(settings.get("default_output_desens") or settings.get("default_output", ""))
        self.map_edit.setText(settings.get("last_map", ""))
        self.refresh_strategies()
        self.refresh_suffix_hint()
        self.rb_desens.clicked.connect(lambda: self._on_mode_changed())
        self.rb_restore.clicked.connect(lambda: self._on_mode_changed())

    # -------------------------------------------------- 数据
    def refresh_suffix_hint(self):
        settings = self.main.store.get_settings()
        self.rb_desens.setText(
            "脱敏（原词 → 代号，输出名加「%s」）"
            % settings.get("output_suffix", "_已脱敏")
        )
        self.rb_restore.setText(
            "还原（代号 → 原词，输出名加「%s」）"
            % settings.get("restore_suffix", "_已还原")
        )

    def _on_mode_changed(self):
        settings = self.main.store.get_settings()
        key = "default_output_desens" if self.rb_desens.isChecked() else "default_output_restore"
        self.output_edit.setText(settings.get(key, ""))
        self.refresh_suffix_hint()

    def refresh_strategies(self):
        self.strategy_list.clear()
        for item in self.main.store.get_strategies():
            # 两行显示：第一行名称与条数，第二行路径（灰色小字），清晰不截断
            container = QWidget()
            container.setObjectName("rule_item")
            box = QVBoxLayout(container)
            box.setContentsMargins(8, 6, 8, 6)
            box.setSpacing(2)

            cb = QCheckBox(f"{item['name']}  ·  {item['count']} 条")
            cb.setObjectName("rule_check")
            cb.setChecked(bool(item.get("enabled", True)))
            cb.setProperty("strategy_id", item["id"])
            cb.setToolTip(item["path"])

            path_label = QLabel(item["path"])
            path_label.setObjectName("rule_path")
            path_label.setToolTip(item["path"])

            box.addWidget(cb)
            box.addWidget(path_label)

            list_item = QListWidgetItem(self.strategy_list)
            list_item.setSizeHint(container.sizeHint())
            self.strategy_list.addItem(list_item)
            self.strategy_list.setItemWidget(list_item, container)

    def _selected_paths(self) -> list[str]:
        paths = []
        for row in range(self.strategy_list.count()):
            item = self.strategy_list.item(row)
            container = self.strategy_list.itemWidget(item)
            if container is None:
                continue
            cb = container.findChild(QCheckBox)
            if cb and cb.isChecked():
                sid = cb.property("strategy_id")
                strategy = self.main.store.get_strategy(sid)
                if strategy and os.path.isfile(strategy["path"]):
                    paths.append(strategy["path"])
        return paths

    def _log(self, text: str):
        self.log_view.append(text)

    # -------------------------------------------------- 文件选择
    def _pick_files(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "选择待处理文件", "",
            "办公文档 (*.docx *.xlsx *.xlsm *.pptx *.pdf);;所有文件 (*.*)",
        )
        self._add_paths(paths)

    def _pick_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "选择文件夹（含子目录）")
        if folder:
            self._add_folder(folder)

    def _add_paths(self, paths: list[str]):
        added = 0
        for path in paths:
            path = os.path.abspath(path)
            if os.path.isdir(path):
                added += self._walk_folder(path)
            elif os.path.isfile(path):
                if self._append_file(path):
                    added += 1
        if added:
            self._log(f"已添加 {added} 个文件")

    def _add_folder(self, folder: str):
        count = self._walk_folder(folder)
        self._log(f"从文件夹添加 {count} 个文档：{folder}")

    def _walk_folder(self, folder: str) -> int:
        count = 0
        for root, _dirs, names in os.walk(folder):
            for name in names:
                if name.startswith("~$"):
                    continue
                if os.path.splitext(name)[1].lower() in processors.SUPPORTED_DOCS:
                    if self._append_file(os.path.join(root, name)):
                        count += 1
        return count

    def _append_file(self, path: str) -> bool:
        if path in self.files:
            return False
        self.files.append(path)
        self.file_list.addItem(path)
        return True

    def _remove_selected(self):
        for item in reversed(list(self.file_list.selectedItems())):
            row = self.file_list.row(item)
            self.file_list.takeItem(row)
            self.files.pop(row)

    def _clear_files(self):
        self.file_list.clear()
        self.files.clear()

    def _browse_output(self):
        path = QFileDialog.getExistingDirectory(self, "选择输出目录")
        if path:
            self.output_edit.setText(path)
            self.main.store.update_settings(default_output=path)

    def _browse_map(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择映射表", "", "映射表 (*.map);;所有文件 (*.*)"
        )
        if path:
            self.map_edit.setText(path)
            self.main.store.update_settings(last_map=path)

    # -------------------------------------------------- 运行
    def _run(self):
        if self.main.worker is not None and self.main.worker.isRunning():
            return
        mode = "desensitize" if self.rb_desens.isChecked() else "restore"
        settings = self.main.store.get_settings()
        output = self.output_edit.text().strip() or settings.get(
            "default_output_desens" if mode == "desensitize" else "default_output_restore", ""
        )
        pwd = self.pwd_edit.text()
        pwd2 = self.pwd2_edit.text()
        map_path = self.map_edit.text().strip() or None
        if mode == "desensitize" and not map_path:
            base = settings.get("map_dir") or default_map_dir()
            ensure_dir(base)
            map_path = os.path.join(
                base, "脱敏映射表_%s.map" % datetime.now().strftime("%Y%m%d_%H%M%S")
            )
            self.map_edit.setText(map_path)
            self.main.store.update_settings(last_map=map_path)
        log_dir = settings.get("log_dir") or default_log_dir()
        ensure_dir(log_dir)

        if not self.files:
            QMessageBox.warning(self, "提示", "请先选择待处理文件或文件夹。")
            return
        if not output:
            QMessageBox.warning(self, "提示", "请选择输出目录。")
            return
        if not pwd:
            QMessageBox.warning(self, "提示", "请输入映射表密码。")
            return
        if mode == "desensitize":
            if pwd != pwd2:
                QMessageBox.warning(self, "提示", "两次输入的密码不一致。")
                return
            if not self._selected_paths():
                QMessageBox.warning(self, "提示", "请至少勾选一张启用的规则表。")
                return
        else:
            if not map_path or not os.path.isfile(map_path):
                QMessageBox.warning(self, "提示", "还原模式请选择脱敏时生成的 .map 映射表。")
                return

        rule_paths = self._selected_paths()
        task_id = self.main.store.add_task(
            mode=mode,
            files=list(self.files),
            strategy_names=[os.path.basename(p) for p in rule_paths],
            output=output,
            map=map_path or "",
        )

        self.run_btn.setEnabled(False)
        self.run_btn.setText("处理中…")
        self.progress.setValue(0)
        self.progress.setMaximum(len(self.files))
        self._log(f"开始处理：{'脱敏' if mode == 'desensitize' else '还原'}，共 {len(self.files)} 个文件")
        self._log(f"映射表：{map_path}")
        self._log(f"日志目录：{log_dir}")
        self._log(f"产物归档：在输出目录下以 {VERSION}_年月日时分秒 建子文件夹")

        worker = Worker({
            "rule_paths": rule_paths,
            "password": pwd,
            "output": output,
            "mode": mode,
            "map": map_path,
            "files": list(self.files),
            "suffix": settings.get("output_suffix", "_已脱敏"),
            "restore_suffix": settings.get("restore_suffix", "_已还原"),
            "log_dir": log_dir,
            "version_tag": VERSION,
        }, self.main.store, task_id)
        self.main.worker = worker
        worker.log_signal.connect(self._log)
        worker.progress_signal.connect(
            lambda c, t: (self.progress.setMaximum(t), self.progress.setValue(c))
        )
        worker.done_signal.connect(self._on_done)
        worker.error_signal.connect(self._on_error)
        worker.finished.connect(self._on_finished)
        worker.start()

    def _on_done(self, stats, log_path):
        output_dir = stats.get("output_dir", "")
        QMessageBox.information(
            self, "处理完成",
            f"成功 {stats['succeeded']} 个，失败 {stats['failed']} 个，跳过 {stats['skipped']} 个。\n"
            f"累计替换 {stats['hits']} 处。\n\n"
            f"产物归档目录：\n{output_dir}",
        )

    def _on_error(self, message: str):
        self._log(f"错误：{message}")
        QMessageBox.critical(self, "处理失败", f"{message}\n请查看运行日志与任务列表。")

    def _on_finished(self):
        self.run_btn.setEnabled(True)
        self.run_btn.setText("开始处理")


# ================================================================ HistoryPage
class HistoryPage(QWidget):
    def __init__(self, main: MainWindow):
        super().__init__()
        self.main = main
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.addWidget(Banner(
            "任务列表",
            "本地保存的历史任务记录，可查看处理详情；记录不会上传。",
            ("仅存本机", "可追溯", "支持重跑"),
        ))
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels(
            ["时间", "模式", "文件数", "启用规则表", "输出目录", "状态", "替换处数"]
        )
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.doubleClicked.connect(self._detail)
        layout.addWidget(self.table)

        row = QHBoxLayout()
        for text, slot in (
            ("刷新", self.refresh), ("查看详情", self._detail),
            ("删除选中", self._delete), ("清空记录", self._clear),
        ):
            btn = QPushButton(text)
            btn.setFixedWidth(96)
            btn.clicked.connect(slot)
            row.addWidget(btn)
        row.addStretch()
        layout.addLayout(row)
        self.refresh()

    def refresh(self):
        tasks = self.main.store.list_tasks()
        self.table.setRowCount(len(tasks))
        for r, task in enumerate(tasks):
            stats = task.get("stats") or {}
            values = [
                task.get("time", ""),
                "脱敏" if task.get("mode") == "desensitize" else "还原",
                str(len(task.get("files", []))),
                ", ".join(task.get("strategy_names", [])) or "—",
                task.get("output", ""),
                {"completed": "已完成", "failed": "失败", "running": "进行中"}.get(
                    task.get("status"), task.get("status", "")
                ),
                str(stats.get("hits", 0)),
            ]
            for c, value in enumerate(values):
                self.table.setItem(r, c, QTableWidgetItem(value))

    def _selected_task(self) -> dict | None:
        rows = self.table.selectedIndexes()
        if not rows:
            return None
        tasks = self.main.store.list_tasks()
        row = rows[0].row()
        return tasks[row] if row < len(tasks) else None

    def _detail(self):
        task = self._selected_task()
        if not task:
            QMessageBox.information(self, "提示", "请先选择一条任务记录。")
            return
        text = (
            f"时间：{task.get('time')}\n"
            f"模式：{'脱敏' if task.get('mode') == 'desensitize' else '还原'}\n"
            f"状态：{task.get('status')}\n"
            f"输出目录：{task.get('output')}\n"
            f"映射表：{task.get('map') or '—'}\n"
            f"启用规则表：{', '.join(task.get('strategy_names', [])) or '—'}\n\n"
            "文件列表：\n" + "\n".join(task.get("files", [])) + "\n\n"
            "运行日志：\n" + "\n".join(task.get("logs", []))
        )
        box = QDialog(self)
        box.setWindowTitle("任务详情")
        box.resize(720, 520)
        lay = QVBoxLayout(box)
        view = QTextEdit()
        view.setReadOnly(True)
        view.setPlainText(text)
        view.setFont(QFont("Consolas", 9))
        lay.addWidget(view)
        close = QPushButton("关闭")
        close.clicked.connect(box.accept)
        lay.addWidget(close)
        box.exec()

    def _delete(self):
        task = self._selected_task()
        if not task:
            return
        self.main.store.delete_task(task["id"])
        self.refresh()

    def _clear(self):
        if QMessageBox.question(
            self, "确认", "确定清空全部任务历史记录？（不影响已处理文件）"
        ) == QMessageBox.Yes:
            self.main.store.clear_tasks()
            self.refresh()


# ================================================================ StrategyPage
class StrategyPage(QWidget):
    def __init__(self, main: MainWindow):
        super().__init__()
        self.main = main
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.addWidget(Banner(
            "脱敏策略",
            "集中管理多张规则表；在「新建任务」中勾选本次启用的策略。",
            ("支持多表", "可启停", "冲突提示"),
        ))
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["启用", "名称", "规则表路径", "条目数", "添加时间"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        # 使用单元格选择，避免整行蓝色高亮；启用状态由复选框方框表达
        self.table.setSelectionBehavior(QAbstractItemView.SelectItems)
        layout.addWidget(self.table)

        row = QHBoxLayout()
        for text, slot in (
            ("添加规则表", self._add), ("移除", self._remove),
            ("查看映射", self._preview), ("生成模板", self._template),
        ):
            btn = QPushButton(text)
            btn.setFixedWidth(110)
            btn.clicked.connect(slot)
            row.addWidget(btn)
        row.addStretch()
        layout.addLayout(row)
        self.refresh()

    def refresh(self):
        strategies = self.main.store.get_strategies()
        self.table.setRowCount(len(strategies))
        for r, item in enumerate(strategies):
            cb = QCheckBox()
            cb.setChecked(bool(item.get("enabled", True)))
            cb.setProperty("strategy_id", item["id"])
            cb.stateChanged.connect(self._on_toggle)
            self.table.setCellWidget(r, 0, cb)
            values = [item["name"], item["path"], str(item["count"]), item["added"]]
            for c, value in enumerate(values, start=1):
                self.table.setItem(r, c, QTableWidgetItem(value))

    def _on_toggle(self):
        for row in range(self.table.rowCount()):
            cb = self.table.cellWidget(row, 0)
            if cb:
                self.main.store.update_strategy(
                    cb.property("strategy_id"), enabled=cb.isChecked()
                )

    def _selected(self) -> dict | None:
        indexes = self.table.selectedIndexes()
        if not indexes:
            return None
        strategies = self.main.store.get_strategies()
        row = indexes[0].row()
        return strategies[row] if row < len(strategies) else None

    def _add(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择规则表", "", "规则表 (*.xlsx *.xlsm *.csv);;所有文件 (*.*)"
        )
        if not path:
            return
        try:
            mapping, _meta = load_rules(path)
        except Exception as exc:
            QMessageBox.critical(self, "错误", f"规则表读取失败：{exc}")
            return
        default_name = os.path.splitext(os.path.basename(path))[0]
        name, ok = QInputDialog.getText(self, "策略名称", "为该规则表命名：", text=default_name)
        if not ok or not name.strip():
            return
        self.main.store.add_strategy(name.strip(), path, len(mapping))
        self.refresh()
        QMessageBox.information(self, "完成", f"已添加策略「{name.strip()}」，共 {len(mapping)} 条映射。")

    def _remove(self):
        item = self._selected()
        if not item:
            return
        if QMessageBox.question(
            self, "确认", f"移除策略「{item['name']}」？不会删除原规则表文件。"
        ) == QMessageBox.Yes:
            self.main.store.remove_strategy(item["id"])
            self.refresh()

    def _preview(self):
        item = self._selected()
        if not item:
            return
        try:
            mapping, meta = load_rules(item["path"])
        except Exception as exc:
            QMessageBox.critical(self, "错误", str(exc))
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(f"映射预览 — {item['name']}")
        dialog.resize(560, 460)
        layout = QVBoxLayout(dialog)
        table = QTableWidget()
        table.setColumnCount(3)
        table.setHorizontalHeaderLabels(["原词", "代号", "类别/备注"])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table.setRowCount(len(mapping))
        for r, (original, code) in enumerate(mapping.items()):
            for c, value in enumerate((original, code, meta.get("category", {}).get(original, ""))):
                table.setItem(r, c, QTableWidgetItem(value))
        layout.addWidget(table)
        close = QPushButton("关闭")
        close.clicked.connect(dialog.accept)
        layout.addWidget(close)
        dialog.exec()

    def _template(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "保存规则表模板", "脱敏规则表模板.xlsx",
            "Excel 工作簿 (*.xlsx);;CSV 文件 (*.csv)",
        )
        if not path:
            return
        try:
            create_template(path)
            QMessageBox.information(self, "完成", f"模板已生成：{path}")
        except Exception as exc:
            QMessageBox.critical(self, "错误", str(exc))


# ================================================================ SettingsPage
class SettingsPage(QWidget):
    def __init__(self, main: MainWindow):
        super().__init__()
        self.main = main
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.addWidget(Banner(
            "系统设置",
            "配置命名规则、默认输出位置与日志/映射表目录；所有配置仅保存在本机。",
            ("本地配置", "路径可设", "不联网"),
        ))

        box = QGroupBox("运行设置")
        form = QFormLayout(box)
        self.suffix_edit = QLineEdit()
        self.restore_suffix_edit = QLineEdit()
        self.default_output = QLineEdit()
        self.default_restore_output = QLineEdit()
        btn_out = QPushButton("选择…")
        btn_out.setFixedWidth(70)
        btn_out.clicked.connect(self._browse_output)
        btn_restore_out = QPushButton("选择…")
        btn_restore_out.setFixedWidth(70)
        btn_restore_out.clicked.connect(self._browse_restore_output)
        out_row = QHBoxLayout()
        out_row.addWidget(self.default_output)
        out_row.addWidget(btn_out)
        restore_out_row = QHBoxLayout()
        restore_out_row.addWidget(self.default_restore_output)
        restore_out_row.addWidget(btn_restore_out)
        form.addRow("脱敏文件名后缀：", self.suffix_edit)
        form.addRow("还原文件名后缀：", self.restore_suffix_edit)
        form.addRow("脱敏默认输出目录：", out_row)
        form.addRow("还原默认输出目录：", restore_out_row)
        layout.addWidget(box)

        data_box = QGroupBox("日志与映射表")
        data_form = QFormLayout(data_box)
        self.log_dir_edit = QLineEdit()
        self.map_dir_edit = QLineEdit()
        btn_log = QPushButton("选择…")
        btn_log.setFixedWidth(70)
        btn_log.clicked.connect(lambda: self._browse_dir(self.log_dir_edit, "选择日志目录"))
        btn_map = QPushButton("选择…")
        btn_map.setFixedWidth(70)
        btn_map.clicked.connect(lambda: self._browse_dir(self.map_dir_edit, "选择映射表目录"))
        log_row = QHBoxLayout()
        log_row.addWidget(self.log_dir_edit)
        log_row.addWidget(btn_log)
        map_row = QHBoxLayout()
        map_row.addWidget(self.map_dir_edit)
        map_row.addWidget(btn_map)
        data_form.addRow("日志存放目录：", log_row)
        data_form.addRow("映射表目录：", map_row)
        layout.addWidget(data_box)

        info = QGroupBox("存储位置")
        info_layout = QVBoxLayout(info)
        self.path_label = QLabel()
        self.path_label.setWordWrap(True)
        info_layout.addWidget(self.path_label)
        layout.addWidget(info)

        row = QHBoxLayout()
        for text, slot in (("保存设置", self._save), ("导出配置", self._export),
                           ("导入配置", self._import)):
            btn = QPushButton(text)
            btn.setFixedWidth(110)
            btn.clicked.connect(slot)
            row.addWidget(btn)
        row.addStretch()
        layout.addLayout(row)
        layout.addStretch()
        self.refresh()

    def refresh(self):
        settings = self.main.store.get_settings()
        self.suffix_edit.setText(settings.get("output_suffix", "_已脱敏"))
        self.restore_suffix_edit.setText(settings.get("restore_suffix", "_已还原"))
        self.default_output.setText(
            settings.get("default_output_desens") or settings.get("default_output", "")
        )
        self.default_restore_output.setText(settings.get("default_output_restore", ""))
        self.log_dir_edit.setText(settings.get("log_dir", ""))
        self.map_dir_edit.setText(settings.get("map_dir", ""))
        self.path_label.setText(
            f"程序所在目录：{app_dir()}\n"
            f"日志（默认）：{default_log_dir()}\n"
            f"映射表（默认）：{default_map_dir()}\n"
            f"配置与任务记录：{self.main.store.path}\n"
            "说明：日志与映射表目录留空时使用上述默认位置；策略表仅保存路径引用。"
        )

    def _browse_output(self):
        path = QFileDialog.getExistingDirectory(self, "选择脱敏默认输出目录")
        if path:
            self.default_output.setText(path)

    def _browse_restore_output(self):
        path = QFileDialog.getExistingDirectory(self, "选择还原默认输出目录")
        if path:
            self.default_restore_output.setText(path)

    def _browse_dir(self, edit: QLineEdit, title: str):
        path = QFileDialog.getExistingDirectory(self, title)
        if path:
            edit.setText(path)

    def _save(self):
        output_desens = self.default_output.text().strip()
        self.main.store.update_settings(
            output_suffix=self.suffix_edit.text().strip() or "_已脱敏",
            restore_suffix=self.restore_suffix_edit.text().strip() or "_已还原",
            default_output=output_desens,
            default_output_desens=output_desens,
            default_output_restore=self.default_restore_output.text().strip(),
            log_dir=self.log_dir_edit.text().strip(),
            map_dir=self.map_dir_edit.text().strip(),
        )
        self.refresh()
        self.main.task_page.refresh_suffix_hint()
        QMessageBox.information(self, "完成", "设置已保存到本机。")

    def _export(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "导出配置", "脱敏工具配置.json", "JSON 文件 (*.json)"
        )
        if not path:
            return
        try:
            shutil.copyfile(self.main.store.path, path)
            QMessageBox.information(self, "完成", "配置已导出。")
        except Exception as exc:
            QMessageBox.critical(self, "错误", str(exc))

    def _import(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "导入配置", "", "JSON 文件 (*.json)"
        )
        if not path:
            return
        if QMessageBox.question(
            self, "确认", "导入配置将覆盖当前策略与任务记录，是否继续？"
        ) != QMessageBox.Yes:
            return
        try:
            shutil.copyfile(path, self.main.store.path)
            self.main.store.data = self.main.store._load()
            self.refresh()
            self.main.task_page.refresh_strategies()
            QMessageBox.information(self, "完成", "配置已导入。")
        except Exception as exc:
            QMessageBox.critical(self, "错误", str(exc))


def run_app():
    app = QApplication(sys.argv)
    icon_file = icon_path()
    if os.path.isfile(icon_file):
        app.setWindowIcon(QIcon(icon_file))
    app.setStyleSheet(QSS)
    window = MainWindow()
    # 强制刷新样式，确保子控件的 objectName 选择器生效
    window.setStyleSheet("")
    window.setStyleSheet(QSS)
    window.show()
    sys.exit(app.exec())
