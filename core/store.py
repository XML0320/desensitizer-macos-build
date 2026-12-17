# -*- coding: utf-8 -*-
"""本地配置与任务历史存储（JSON，仅存本机）。"""
from __future__ import annotations

import json
import os
import threading
import uuid
from datetime import datetime
from typing import Dict, List


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class Store:
    """策略、设置与任务历史的本地持久化。"""

    VERSION = 1

    def __init__(self, home: str | None = None):
        base = home or os.environ.get("DESENSITIZER_HOME")
        if not base:
            base = os.path.join(os.path.expanduser("~"), ".desensitizer")
        self.home = os.path.abspath(base)
        self.path = os.path.join(self.home, "data.json")
        self._lock = threading.RLock()
        self.data = self._load()

    def _default(self) -> dict:
        return {
            "version": self.VERSION,
            "strategies": [],
            "settings": {
                "output_suffix": "_已脱敏",
                "restore_suffix": "_已还原",
                "default_output": "",
                "default_output_desens": "",
                "default_output_restore": "",
                "log_dir": "",
                "map_dir": "",
                "last_map": "",
            },
            "tasks": [],
        }

    def _load(self) -> dict:
        if not os.path.isfile(self.path):
            return self._default()
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                raise ValueError("配置文件格式异常")
            default = self._default()
            for key, value in default.items():
                if key not in data:
                    data[key] = value
            if not isinstance(data["settings"], dict):
                data["settings"] = default["settings"]
            else:
                for key, value in default["settings"].items():
                    data["settings"].setdefault(key, value)
            # 兼容旧版：原先共用的默认输出目录迁移到两项分设配置
            s = data["settings"]
            if not s.get("default_output_desens") and s.get("default_output"):
                s["default_output_desens"] = s["default_output"]
                s["default_output_restore"] = s["default_output"]
            for key in ("strategies", "tasks"):
                if not isinstance(data.get(key), list):
                    data[key] = []
            return data
        except Exception:
            return self._default()

    def save(self) -> None:
        with self._lock:
            os.makedirs(self.home, exist_ok=True)
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)
            os.replace(tmp, self.path)

    # ---------------------------------------------------------- 策略
    def get_strategies(self) -> List[dict]:
        return list(self.data["strategies"])

    def get_strategy(self, strategy_id: str) -> dict | None:
        for item in self.data["strategies"]:
            if item.get("id") == strategy_id:
                return item
        return None

    def add_strategy(self, name: str, path: str, count: int = 0) -> str:
        strategy_id = uuid.uuid4().hex
        self.data["strategies"].append({
            "id": strategy_id,
            "name": name,
            "path": os.path.abspath(path),
            "count": count,
            "added": _now(),
            "enabled": True,
        })
        self.save()
        return strategy_id

    def update_strategy(self, strategy_id: str, **changes) -> None:
        for item in self.data["strategies"]:
            if item.get("id") == strategy_id:
                item.update(changes)
                break
        self.save()

    def remove_strategy(self, strategy_id: str) -> None:
        self.data["strategies"] = [
            item for item in self.data["strategies"] if item.get("id") != strategy_id
        ]
        self.save()

    # ---------------------------------------------------------- 设置
    def get_settings(self) -> Dict:
        return dict(self.data["settings"])

    def update_settings(self, **changes) -> None:
        self.data["settings"].update(changes)
        self.save()

    # ---------------------------------------------------------- 任务
    def add_task(self, **fields) -> str:
        task_id = uuid.uuid4().hex
        task = {
            "id": task_id,
            "time": _now(),
            "mode": "desensitize",
            "status": "running",
            "files": [],
            "strategy_names": [],
            "output": "",
            "map": "",
            "stats": {},
            "logs": [],
        }
        task.update(fields)
        self.data["tasks"].insert(0, task)
        self.save()
        return task_id

    def update_task(self, task_id: str, **changes) -> None:
        for item in self.data["tasks"]:
            if item.get("id") == task_id:
                item.update(changes)
                break
        self.save()

    def get_task(self, task_id: str) -> dict | None:
        for item in self.data["tasks"]:
            if item.get("id") == task_id:
                return item
        return None

    def list_tasks(self) -> List[dict]:
        return list(self.data["tasks"])

    def delete_task(self, task_id: str) -> None:
        self.data["tasks"] = [
            item for item in self.data["tasks"] if item.get("id") != task_id
        ]
        self.save()

    def clear_tasks(self) -> None:
        self.data["tasks"] = []
        self.save()
