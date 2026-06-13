"""
YouTube Extractor Pro - 工具函數
包含日誌、驗證、清理等通用功能
"""

import os
import re
import sys
import time
import shutil
import logging
import traceback
from pathlib import Path
from typing import Optional, Tuple
from datetime import datetime, timedelta

from config import (
    LOG_FILE, LOG_LEVEL,
    MAX_URL_LENGTH, ALLOWED_DOMAINS,
    MIN_DISK_SPACE_MB, DOWNLOAD_DIR,
    TASK_CLEANUP_AGE, FILE_CLEANUP_AGE,
)

# ─── 日誌系統 ────────────────────────────────────────────
def setup_logging() -> logging.Logger:
    """設置結構化日誌"""
    logger = logging.getLogger("yt_extractor")
    logger.setLevel(getattr(logging, LOG_LEVEL.upper()))

    # 避免重復添加 handler
    if logger.handlers:
        return logger

    fmt = logging.Formatter(
        "[%(asctime)s] [%(levelname)-8s] [%(module)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # 控制台輸出
    ch = logging.StreamHandler(sys.stdout)
    ch.setFormatter(fmt)
    logger.addHandler(ch)

    # 文件輸出
    try:
        fh = logging.FileHandler(str(LOG_FILE), encoding="utf-8")
        fh.setFormatter(fmt)
        logger.addHandler(fh)
    except Exception:
        pass  # 文件日誌可選

    return logger

logger = setup_logging()

# ─── URL 驗證 ────────────────────────────────────────────
YOUTUBE_PATTERN = re.compile(
    r"^(https?://)?"
    r"(www\.)?"
    r"(youtube\.com|youtu\.be)"
    r"/.+",
    re.IGNORECASE,
)

def validate_youtube_url(url: str) -> Tuple[bool, str]:
    """
    驗證 YouTube URL 是否合法
    返回 (is_valid, error_message)
    """
    if not url or not isinstance(url, str):
        return False, "URL 不能為空"

    if len(url) > MAX_URL_LENGTH:
        return False, f"URL 長度超過 {MAX_URL_LENGTH} 字符"

    if not YOUTUBE_PATTERN.match(url):
        return False, "無效的 YouTube 鏈接"

    # 檢查域名（防止 SSRF）
    from urllib.parse import urlparse
    parsed = urlparse(url)
    domain = parsed.netloc.lower().replace("www.", "")
    allowed = [d.lower().replace("www.", "") for d in ALLOWED_DOMAINS]

    if domain not in allowed:
        return False, f"不支持的域名: {domain}"

    return True, ""

# ─── 磁盤空間檢查 ──────────────────────────────────────
def check_disk_space(path: Path, min_mb: int = MIN_DISK_SPACE_MB) -> Tuple[bool, str]:
    """檢查磁盤是否有足夠空間"""
    try:
        total, used, free = shutil.disk_usage(path)
        free_mb = free // (1024 * 1024)
        if free_mb < min_mb:
            return False, f"磁盤空間不足：僅剩 {free_mb}MB，需要至少 {min_mb}MB"
        return True, f"磁盤空間充足：{free_mb}MB 可用"
    except Exception as e:
        return False, f"無法檢查磁盤空間: {e}"

# ─── 任務和文件清理 ──────────────────────────────────────
def cleanup_old_tasks(tasks: dict, max_age: int = TASK_CLEANUP_AGE):
    """
    清理過期任務記錄
    max_age: 秒數，超過此時間的已完成/失敗任務將被刪除
    """
    now = time.time()
    to_delete = []
    for tid, task in tasks.items():
        if task.get("status") in ("completed", "failed"):
            finished_at = task.get("finished_at", 0)
            if finished_at > 0 and (now - finished_at) > max_age:
                to_delete.append(tid)

    for tid in to_delete:
        del tasks[tid]

    if to_delete:
        logger.info(f"清理了 {len(to_delete)} 個過期任務記錄")

    return len(to_delete)

def cleanup_old_files(max_age: int = FILE_CLEANUP_AGE):
    """
    清理過期下載文件
    max_age: 秒數，超過此時間的文件將被刪除
    """
    if not DOWNLOAD_DIR.exists():
        return 0

    now = time.time()
    deleted = 0
    for task_dir in DOWNLOAD_DIR.iterdir():
        if not task_dir.is_dir():
            continue
        # 檢查目錄修改時間
        mtime = task_dir.stat().st_mtime
        if (now - mtime) > max_age:
            try:
                shutil.rmtree(task_dir)
                deleted += 1
                logger.info(f"清理過期文件目錄: {task_dir.name}")
            except Exception as e:
                logger.warning(f"清理文件失敗 {task_dir}: {e}")

    return deleted

# ─── 錯誤報告 ──────────────────────────────────────────
def format_error(e: Exception, context: str = "") -> str:
    """格式化錯誤信息，便於調試"""
    tb = traceback.format_exc()
    msg = f"{context}: {type(e).__name__}: {e}"
    logger.error(f"{msg}\n{tb}")
    return msg

# ─── 語言代碼標準化 ────────────────────────────────────
def normalize_lang(code: str) -> Optional[str]:
    """將前端語言代碼轉換為 Whisper 支持的格式"""
    from config import LANG_MAP
    if not code or code == "auto":
        return None
    code = code.lower()
    return LANG_MAP.get(code, code)

# ─── 文件名安全處理 ────────────────────────────────────
def safe_filename(name: str, max_len: int = 200) -> str:
    """生成安全的文件名（去除特殊字符）"""
    import re
    # 去除或替換危險字符
    safe = re.sub(r'[<>:"/\\|?*]', '_', name)
    safe = safe.strip('. ')
    # 限制長度
    if len(safe) > max_len:
        safe = safe[:max_len].rstrip('. ')
    return safe or "untitled"

# ─── 時間格式化 ──────────────────────────────────────────
def format_duration(seconds: Optional[float]) -> str:
    """將秒數轉換為 HH:MM:SS 格式"""
    if not seconds:
        return "未知"
    m, s = divmod(int(seconds), 60)
    h, m = divmod(m, 60)
    if h > 0:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"
