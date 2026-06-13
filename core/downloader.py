"""
YouTube Extractor Pro - 下載管理器
封裝 yt-dlp 下載邏輯，提供統一接口
支持視頻下載、MP3 提取、字幕下載
"""

import os
import shutil
from pathlib import Path
from typing import Dict, Any, Optional, List
from datetime import datetime

from config import (
    SUBTITLE_LANGS, YTDL_QUIET, YTDL_NO_PLAYLIST,
    WHISPER_MODEL_SIZE,
)
from core import logger, validate_youtube_url, normalize_lang, safe_filename

# ─── FFmpeg 檢測 ──────────────────────────────────────────
def check_ffmpeg() -> bool:
    """檢測 FFmpeg 是否可用"""
    return shutil.which("ffmpeg") is not None

FFMPEG_AVAILABLE = check_ffmpeg()

class Downloader:
    """
    YouTube 下載器
    封裝 yt-dlp 操作，提供統一接口
    """

    def __init__(self, task_dir: Path, task_id: str, update_progress=None):
        self.task_dir = task_dir
        self.task_id = task_id
        self.update_progress = update_progress
        self.ffmpeg_ok = FFMPEG_AVAILABLE

    def _progress_hook(self, d: Dict[str, Any]):
        """下載進度回調"""
        if not self.update_progress:
            return
        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate", 0)
            downloaded = d.get("downloaded_bytes", 0)
            if total > 0:
                pct = (downloaded / total) * 100
                self.update_progress(self.task_id, pct, f"下載中... {pct:.1f}%")
        elif d["status"] == "finished":
            self.update_progress(self.task_id, 100, "下載完成，處理中...")

    def get_video_info(self, url: str) -> Dict[str, Any]:
        """獲取視頻信息（不以下載）"""
        from yt_dlp import YoutubeDL

        with YoutubeDL({"quiet": YTDL_QUIET, "noplaylist": YTDL_NO_PLAYLIST}) as ydl:
            info = ydl.extract_info(url, download=False)
            return {
                "title": info.get("title", "unknown"),
                "id": info.get("id", ""),
                "duration": info.get("duration", 0),
                "thumbnail": info.get("thumbnail", ""),
                "description": info.get("description", "")[:500],  # 截斷
            }

    def download_video(self, url: str, quality: str = "best") -> Optional[Path]:
        """
        下載視頻（MP4）
        返回下載的文件路徑，失敗返回 None
        """
        from yt_dlp import YoutubeDL

        logger.info(f"[{self.task_id[:8]}] 開始下載視頻: {url} (質量: {quality})")

        if not self.ffmpeg_ok:
            fmt_map = {
                "best": "best[ext=mp4]/best",
                "1080p": "best[height<=1080][ext=mp4]/best[height<=1080]",
                "720p": "best[height<=720][ext=mp4]/best[height<=720]",
                "480p": "best[height<=480][ext=mp4]/best[height<=480]",
            }
            merge_fmt = None
        else:
            fmt_map = {
                "best": "bestvideo+bestaudio/best",
                "1080p": "bv*[height<=1080]+ba/b[height<=1080]/bv+ba",
                "720p": "bv*[height<=720]+ba/b[height<=720]/bv+ba",
                "480p": "bv*[height<=480]+ba/b[height<=480]/bv+ba",
            }
            merge_fmt = "mp4"

        ydl_opts = {
            "outtmpl": str(self.task_dir / "%(title)s.%(ext)s"),
            "format": fmt_map.get(quality, "best[ext=mp4]/best"),
            "progress_hooks": [self._progress_hook],
            "noplaylist": YTDL_NO_PLAYLIST,
            "merge_output_format": merge_fmt,
            "quiet": YTDL_QUIET,
            "no_warnings": YTDL_QUIET,
        }
        ydl_opts = {k: v for k, v in ydl_opts.items() if v is not None}

        try:
            with YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])

            # 查找下載的文件
            for f in self.task_dir.iterdir():
                if f.suffix in (".mp4", ".webm", ".mkv", ".avi"):
                    logger.info(f"[{self.task_id[:8]}] 視頻下載完成: {f.name}")
                    return f

            logger.warning(f"[{self.task_id[:8]}] 未找到下載的視頻文件")
            return None

        except Exception as e:
            logger.error(f"[{self.task_id[:8]}] 視頻下載失敗: {e}")
            raise

    def download_audio(self, url: str) -> Optional[Path]:
        """
        下載音頻並轉換為 MP3
        返回 MP3 文件路徑，失敗返回 None
        """
        if not self.ffmpeg_ok:
            logger.warning(f"[{self.task_id[:8]}] FFmpeg 不可用，跳過 MP3 下載")
            return None

        from yt_dlp import YoutubeDL

        logger.info(f"[{self.task_id[:8]}] 開始下載 MP3: {url}")

        audio_opts = {
            "outtmpl": str(self.task_dir / "%(title)s"),
            "format": "bestaudio/best",
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }],
            "noplaylist": YTDL_NO_PLAYLIST,
            "progress_hooks": [self._progress_hook],
            "quiet": YTDL_QUIET,
            "no_warnings": YTDL_QUIET,
        }

        try:
            with YoutubeDL(audio_opts) as ydl:
                ydl.download([url])

            # 查找 MP3 文件
            for f in self.task_dir.iterdir():
                if f.suffix == ".mp3":
                    logger.info(f"[{self.task_id[:8]}] MP3 下載完成: {f.name}")
                    return f

            logger.warning(f"[{self.task_id[:8]}] 未找到下載的 MP3 文件")
            return None

        except Exception as e:
            logger.error(f"[{self.task_id[:8]}] MP3 下載失敗: {e}")
            raise

    def download_subtitles(self, url: str) -> List[Path]:
        """
        下載字幕文件
        返回字幕文件路徑列表
        """
        from yt_dlp import YoutubeDL

        logger.info(f"[{self.task_id[:8]}] 嘗試下載字幕: {url}")

        # 先檢查是否已有字幕
        has_sub = any(f.suffix in (".srt", ".vtt", ".ass") for f in self.task_dir.iterdir())
        if has_sub:
            logger.info(f"[{self.task_id[:8]}] 字幕已存在，跳過下載")
            return [f for f in self.task_dir.iterdir() if f.suffix in (".srt", ".vtt", ".ass")]

        sub_opts = {
            "outtmpl": str(self.task_dir / "%(title)s.%(ext)s"),
            "writesubtitles": True,
            "writeautomaticsub": True,
            "subtitleslangs": SUBTITLE_LANGS,
            "skip_download": True,
            "quiet": YTDL_QUIET,
            "no_warnings": YTDL_QUIET,
        }

        try:
            with YoutubeDL(sub_opts) as ydl:
                ydl.download([url])
        except Exception as e:
            logger.warning(f"[{self.task_id[:8]}] 字幕下載失敗（可能無字幕）: {e}")

        # 掃描字幕文件
        subs = [f for f in self.task_dir.iterdir() if f.suffix in (".srt", ".vtt", ".ass")]
        if subs:
            logger.info(f"[{self.task_id[:8]}] 字幕下載完成: {[f.name for f in subs]}")
        else:
            logger.info(f"[{self.task_id[:8]}] 此視頻無字幕")

        return subs

# ─── 便捷函数（向後兼容）────────────────────────────
def get_video_info(url: str) -> Dict[str, Any]:
    """便捷函数：獲取視頻信息"""
    dl = Downloader(Path("."), "temp")
    return dl.get_video_info(url)

def check_ffmpeg_available() -> bool:
    """便捷函数：檢查 FFmpeg"""
    return FFMPEG_AVAILABLE
