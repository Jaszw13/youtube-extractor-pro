"""
YouTube Extractor Pro - 任務管理器
處理任務隊列、並發控制、超時管理、進度追蹤
"""

import time
import threading
from pathlib import Path
from typing import Dict, Any, Optional, Callable
from datetime import datetime, timedelta

from config import MAX_CONCURRENT_TASKS, TASK_TIMEOUT, TASK_CLEANUP_AGE
from core import logger, check_disk_space, cleanup_old_tasks, cleanup_old_files

# ─── 任務存儲 ────────────────────────────────────────────
# 結構：{task_id: {status, progress, message, result, created_at, finished_at, ...}}
tasks: Dict[str, Dict[str, Any]] = {}

# ─── 並發控制 ────────────────────────────────────────────
_task_semaphore = threading.Semaphore(MAX_CONCURRENT_TASKS)
_task_lock = threading.Lock()

# ─── 任務回調類型 ──────────────────────────────────────
ProgressCallback = Optional[Callable[[str, float, str], None]]


class TaskManager:
    """
    任務管理器（單例模式）
    負責任務創建、進度更新、超時檢測、並發控制
    """

    def __init__(self):
        self.tasks = tasks
        self.semaphore = _task_semaphore
        self.lock = _task_lock

    def create_task(self, metadata: Optional[Dict] = None) -> str:
        """創建新任務，返回 task_id"""
        import uuid
        task_id = str(uuid.uuid4())

        self.tasks[task_id] = {
            "status": "pending",
            "progress": 0,
            "message": "任務已創建，等待執行...",
            "result": None,
            "error": None,
            "created_at": time.time(),
            "started_at": None,
            "finished_at": None,
            "metadata": metadata or {},
        }

        logger.info(f"[{task_id[:8]}] 任務已創建")
        return task_id

    def start_task(self, task_id: str):
        """標記任務開始執行"""
        with self.lock:
            if task_id not in self.tasks:
                return
            self.tasks[task_id]["status"] = "processing"
            self.tasks[task_id]["started_at"] = time.time()
            self.tasks[task_id]["message"] = "開始處理..."

    def update_progress(self, task_id: str, progress: float, message: str):
        """更新任務進度"""
        with self.lock:
            if task_id not in self.tasks:
                return
            self.tasks[task_id]["progress"] = min(100, max(0, progress))
            self.tasks[task_id]["message"] = message

    def complete_task(self, task_id: str, result: Dict[str, Any]):
        """標記任務完成"""
        with self.lock:
            if task_id not in self.tasks:
                return
            self.tasks[task_id].update(
                status="completed",
                progress=100,
                message="處理完成！",
                result=result,
                finished_at=time.time(),
            )
        logger.info(f"[{task_id[:8]}] 任務完成")

    def fail_task(self, task_id: str, error: str):
        """標記任務失敗"""
        with self.lock:
            if task_id not in self.tasks:
                return
            self.tasks[task_id].update(
                status="failed",
                message=f"處理失敗: {error}",
                error=error,
                finished_at=time.time(),
            )
        logger.error(f"[{task_id[:8]}] 任務失敗: {error}")

    def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        """獲取任務狀態"""
        return self.tasks.get(task_id)

    def check_timeout(self, task_id: str) -> bool:
        """檢查任務是否超時"""
        task = self.tasks.get(task_id)
        if not task:
            return False
        if task["status"] != "processing":
            return False
        started = task.get("started_at") or task.get("created_at", 0)
        if time.time() - started > TASK_TIMEOUT:
            self.fail_task(task_id, f"任務超時（>{TASK_TIMEOUT}秒）")
            return True
        return False

    def acquire_slot(self, timeout: Optional[float] = None) -> bool:
        """
        獲取執行槽位（阻塞直到有空閒）
        返回 True 表示成功獲取
        """
        return self.semaphore.acquire(timeout=timeout)

    def release_slot(self):
        """釋放執行槽位"""
        try:
            self.semaphore.release()
        except ValueError:
            pass  # 已經是滿的

    def cleanup(self, max_age: Optional[int] = None):
        """清理過期任務和文件"""
        max_age = max_age or TASK_CLEANUP_AGE
        n_tasks = cleanup_old_tasks(self.tasks, max_age)
        n_files = cleanup_old_files()
        return {"tasks": n_tasks, "files": n_files}

    def get_stats(self) -> Dict[str, Any]:
        """獲取任務統計信息"""
        stats = {"pending": 0, "processing": 0, "completed": 0, "failed": 0}
        for task in self.tasks.values():
            s = task.get("status", "unknown")
            if s in stats:
                stats[s] += 1
        stats["total"] = sum(stats.values())
        stats["active_slots"] = MAX_CONCURRENT_TASKS - self.semaphore._value
        return stats


# ─── 全局任務管理器實例 ──────────────────────────────────
_manager = TaskManager()

def get_task_manager() -> TaskManager:
    """獲取全局任務管理器"""
    return _manager


# ─── 進度回調工廠 ──────────────────────────────────────
def make_progress_callback(task_id: str) -> ProgressCallback:
    """創建用於 yt-dlp 的進度回調"""
    def callback(d: Dict[str, Any]):
        if task_id not in tasks:
            return
        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate", 0)
            downloaded = d.get("downloaded_bytes", 0)
            if total > 0:
                pct = (downloaded / total) * 100
                _manager.update_progress(task_id, pct, f"下載中... {pct:.1f}%")
        elif d["status"] == "finished":
            _manager.update_progress(task_id, 100, "下載完成，處理中...")
    return callback


# ─── 任務裝飾器 ──────────────────────────────────────────
def with_task_management(task_id: str):
    """
    任務管理裝飾器
    自動處理：開始、完成、失敗、槽位管理
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            _manager.start_task(task_id)
            slot_acquired = False
            try:
                slot_acquired = _manager.acquire_slot(timeout=10)
                if not slot_acquired:
                    _manager.fail_task(task_id, "等待超時：系統繁忙")
                    return

                result = func(*args, **kwargs)
                _manager.complete_task(task_id, result)

            except Exception as e:
                from core import format_error
                msg = format_error(e, "任務執行失敗")
                _manager.fail_task(task_id, msg)

            finally:
                if slot_acquired:
                    _manager.release_slot()

        return wrapper
    return decorator
