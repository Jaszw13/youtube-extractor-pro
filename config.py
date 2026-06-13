"""
YouTube Extractor Pro - 配置管理
集中管理所有可配置參數，方便日後升級和部署
"""

import os
from pathlib import Path

# ─── 路徑配置 ────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
FRONTEND_DIR = BASE_DIR / "frontend"
DEFAULT_DOWNLOAD_DIR = BASE_DIR / "downloads"

# 允許通過環境變量覆蓋下載目錄
DOWNLOAD_DIR = Path(os.environ.get("YT_DOWNLOAD_DIR", DEFAULT_DOWNLOAD_DIR))

# ─── 服務器配置 ─────────────────────────────────────────
HOST = os.environ.get("YT_HOST", "127.0.0.1")  # 默認只監聽本機
PORT = int(os.environ.get("PORT", os.environ.get("YT_PORT", 8001)))
DEBUG = os.environ.get("YT_DEBUG", "false").lower() == "true"

# ─── 任務配置 ────────────────────────────────────────────
MAX_CONCURRENT_TASKS = int(os.environ.get("YT_MAX_TASKS", 3))  # 最大並發任務數
TASK_TIMEOUT = int(os.environ.get("YT_TASK_TIMEOUT", 1800))     # 任務超時（秒），默認30分鐘
TASK_CLEANUP_AGE = int(os.environ.get("YT_CLEANUP_AGE", 3600)) # 任務記錄保留時間（秒），默認1小時
FILE_CLEANUP_AGE = int(os.environ.get("YT_FILE_CLEANUP_AGE", 86400))  # 文件保留時間（秒），默認24小時

# ─── 下載配置 ────────────────────────────────────────────
YTDL_QUIET = os.environ.get("YTDL_QUIET", "true").lower() == "true"
YTDL_NO_PLAYLIST = True
MAX_FILESIZE = os.environ.get("YT_MAX_FILESIZE", None)  # 例如 "2G" 限制最大文件大小

# 支持的字幕語言（按優先級排序）
SUBTITLE_LANGS = ["zh-Hans", "zh-Hant", "en", "ja", "ko"]

# ─── Whisper 配置 ────────────────────────────────────────
WHISPER_MODEL_SIZE = os.environ.get("WHISPER_MODEL", "base")  # tiny/base/small/medium/large
WHISPER_MODEL_DIR = os.environ.get("WHISPER_MODEL_DIR", None)  # 模型緩存目錄

# ─── 語言代碼映射（前端 → Whisper） ──────────────────
LANG_MAP = {
    "zh-hant": "zh",
    "zh-hans": "zh",
    "zh-tw": "zh",
    "zh-cn": "zh",
}

# ─── 安全配置 ────────────────────────────────────────────
# 允許的 YouTube 域名（防止 SSRF 攻擊）
ALLOWED_DOMAINS = ["youtube.com", "youtu.be", "www.youtube.com"]
MAX_URL_LENGTH = 2048

# ─── 磁盤空間檢查 ──────────────────────────────────────
MIN_DISK_SPACE_MB = int(os.environ.get("YT_MIN_DISK_MB", 500))  # 最少需要 500MB 空間

# ─── API 版本（預留升級） ──────────────────────────────
API_VERSION = "v1"
API_PREFIX = f"/api/{API_VERSION}"

# ─── 日誌配置 ────────────────────────────────────────────
LOG_LEVEL = os.environ.get("YT_LOG_LEVEL", "INFO")
LOG_FILE = BASE_DIR / "youtube_extractor.log"

# ─── 未來功能預留 ──────────────────────────────────────
# 數據庫 URL（預留，目前使用內存存儲）
DATABASE_URL = os.environ.get("YT_DATABASE_URL", None)

# Webhook 通知（預留）
WEBHOOK_URL = os.environ.get("YT_WEBHOOK_URL", None)

# 雲存儲（預留）
CLOUD_STORAGE_ENABLED = os.environ.get("YT_CLOUD_STORAGE", "false").lower() == "true"
