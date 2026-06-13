#!/usr/bin/env python3
"""
YouTube Extractor Pro v2.0 - 主服務程序
重構為模塊化架構，增強健壯性、效率和可維護性

架構：
- config.py        : 配置管理
- core/__init__.py : 工具函數
- core/downloader.py: YouTube 下載器
- core/transcriber.py: Whisper 轉錄器
- core/task_manager.py: 任務管理器
"""

import os
import sys
import json
import threading
import webbrowser
from pathlib import Path
from typing import Dict, Any, Optional

# ─── 加載配置和核心模塊 ────────────────────────────────
import config
from config import (
    BASE_DIR, FRONTEND_DIR, DOWNLOAD_DIR,
    HOST, PORT, DEBUG,
    WHISPER_MODEL_SIZE, SUBTITLE_LANGS,
    API_VERSION, API_PREFIX,
    TASK_TIMEOUT,
)

from core import logger, check_disk_space, validate_youtube_url, normalize_lang
from core.downloader import Downloader, check_ffmpeg_available
from core.transcriber import Transcriber
from core.task_manager import (
    get_task_manager, make_progress_callback, with_task_management,
)

# ─── 初始化 Flask ─────────────────────────────────────────
from flask import Flask, request, jsonify, send_file, send_from_directory

app = Flask(__name__, static_folder=str(FRONTEND_DIR), static_url_path="/static")

# ─── 全局狀態 ────────────────────────────────────────────
task_mgr = get_task_manager()
ffmpeg_ok = check_ffmpeg_available()

# 確保下載目錄存在
try:
    DOWNLOAD_DIR.mkdir(exist_ok=True)
    _test = DOWNLOAD_DIR / ".write_test"
    _test.write_text("ok")
    _test.unlink()
    logger.info(f"下載目錄就緒: {DOWNLOAD_DIR}")
except (PermissionError, OSError) as e:
    logger.error(f"下載目錄不可寫: {e}")
    sys.exit(1)

# ─── 核心處理函數 ────────────────────────────────────────
def process_video(data: Dict[str, Any], task_id: str):
    """
    處理視頻的核心函數
    支持：下載視頻、下載MP3+字幕、AI轉錄
    """
    try:
        url = data["url"]
        quality = data.get("quality", "best")
        download_video = data.get("download_video", True)
        download_mp3_sub = data.get("download_mp3_sub", False)
        transcribe = data.get("transcribe", False)
        language = data.get("language", "zh-Hant")

        # 創建任務目錄
        task_dir = DOWNLOAD_DIR / task_id
        task_dir.mkdir(exist_ok=True)

        # 初始化下載器
        dl = Downloader(task_dir, task_id, task_mgr.update_progress)

        # 獲取視頻信息
        task_mgr.update_progress(task_id, 5, "獲取視頻信息...")
        video_info = dl.get_video_info(url)
        video_title = video_info["title"]
        video_id = video_info["id"]

        logger.info(f"[{task_id[:8]}] 處理: {video_title} (ID: {video_id})")

        result_files = dict(video=None, audio=None, subtitle=None, transcription=None)
        mp3_file = None

        # ── 選項 1：下載視頻（MP4）─────────────────────
        if download_video:
            task_mgr.update_progress(task_id, 10, "正在下載視頻...")
            video_file = dl.download_video(url, quality)
            if video_file:
                result_files["video"] = str(video_file.relative_to(DOWNLOAD_DIR))
                logger.info(f"[{task_id[:8]}] 視頻: {video_file.name}")

        # ── 選項 2：下載 MP3 + 提取字幕 ─────────────
        if download_mp3_sub:
            task_mgr.update_progress(task_id, 30, "正在下載 MP3...")

            # 下載 MP3
            mp3_file = dl.download_audio(url)
            if mp3_file:
                result_files["audio"] = str(mp3_file.relative_to(DOWNLOAD_DIR))
                logger.info(f"[{task_id[:8]}] MP3: {mp3_file.name}")

            # 提取字幕
            task_mgr.update_progress(task_id, 50, "正在提取字幕...")
            subs = dl.download_subtitles(url)
            if subs:
                result_files["subtitle"] = str(subs[0].relative_to(DOWNLOAD_DIR))
                logger.info(f"[{task_id[:8]}] 字幕: {subs[0].name}")

        # ── 選項 3：AI 語音轉錄 ───────────────────
        if transcribe:
            if not ffmpeg_ok:
                task_mgr.update_progress(task_id, 70, "⚠️ 需要 FFmpeg 才能進行 AI 轉錄")
            else:
                task_mgr.update_progress(task_id, 55, "正在準備音頻用於 AI 轉錄...")

                # 如果選項2已下載了 MP3，直接復用
                if mp3_file is None:
                    mp3_file = dl.download_audio(url)

                if mp3_file and mp3_file.exists():
                    task_mgr.update_progress(task_id, 60, "AI 模型轉錄中...")

                    # 轉錄
                    transcriber = Transcriber()
                    text = transcriber.transcribe(mp3_file, language)

                    # 保存轉錄文本
                    txt_path = task_dir / f"{video_title}_transcription.txt"
                    txt_path.write_text(text, encoding="utf-8")
                    result_files["transcription"] = str(txt_path.relative_to(DOWNLOAD_DIR))
                    logger.info(f"[{task_id[:8]}] 轉錄: {txt_path.name}")

                    # 如果「只」選了 AI 轉錄（沒選 MP3+字幕），用完 MP3 就刪
                    if not download_mp3_sub:
                        try:
                            mp3_file.unlink()
                            logger.info(f"[{task_id[:8]}] 已刪除臨時 MP3")
                        except Exception as e:
                            logger.warning(f"[{task_id[:8]}] 刪除 MP3 失敗: {e}")

                task_mgr.update_progress(task_id, 90, "轉錄完成！")

        # ── 完成 ──
        task_mgr.complete_task(task_id, dict(
            title=video_title,
            video_id=video_id,
            files=result_files,
            info=video_info,  # 包含時長、縮略圖等
        ))

        logger.info(f"[{task_id[:8]}] 任務完成")

    except Exception as e:
        from core import format_error
        msg = format_error(e, f"[{task_id[:8]}] 處理失敗")
        task_mgr.fail_task(task_id, msg)
        raise


# ─── API 路由 ────────────────────────────────────────────

@app.route("/")
def serve_index():
    """首頁"""
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route(f"{API_PREFIX}/extract", methods=["POST"])
def api_extract():
    """
    提交提取任務
    POST /api/v1/extract
    Body: {url, download_video, download_mp3_sub, transcribe, quality, language}
    """
    try:
        data = request.get_json(force=True, silent=False)
    except Exception:
        return jsonify(error="無效的 JSON 請求體"), 400

    if not data or "url" not in data:
        return jsonify(error="缺少 url 參數"), 400

    # URL 驗證
    url = data["url"].strip()
    is_valid, err_msg = validate_youtube_url(url)
    if not is_valid:
        return jsonify(error=err_msg), 400

    # 檢查磁盤空間
    disk_ok, disk_msg = check_disk_space(DOWNLOAD_DIR)
    if not disk_ok:
        return jsonify(error=disk_msg), 507  # Insufficient Storage

    # 創建任務
    task_id = task_mgr.create_task(metadata=dict(url=url, options=dict(
        quality=data.get("quality", "best"),
        download_video=data.get("download_video", True),
        download_mp3_sub=data.get("download_mp3_sub", False),
        transcribe=data.get("transcribe", False),
        language=data.get("language", "zh-Hant"),
    )))

    # 啟動後台線程
    t = threading.Thread(
        target=process_video,
        args=(data, task_id),
        daemon=True,
        name=f"task-{task_id[:8]}",
    )
    t.start()

    logger.info(f"[{task_id[:8]}] 任務已提交")
    return jsonify(
        task_id=task_id,
        message="任務已提交，正在處理中...",
        api_version=API_VERSION,
    )


@app.route(f"{API_PREFIX}/task/<task_id>")
def api_task(task_id):
    """查詢任務狀態"""
    task = task_mgr.get_task(task_id)
    if not task:
        return jsonify(error="任務不存在"), 404

    # 檢查超時
    task_mgr.check_timeout(task_id)

    return jsonify(task)


@app.route(f"{API_PREFIX}/download/<path:file_path>")
def api_download(file_path):
    """下載文件（安全限制：只能下載 DOWNLOAD_DIR 下的文件）"""
    from flask import abort

    full = (DOWNLOAD_DIR / file_path).resolve()
    DOWNLOAD_DIR.resolve()

    # 安全檢查：防止路徑遍歷攻擊
    if not str(full).startswith(str(DOWNLOAD_DIR)):
        logger.warning(f"路徑遍歷攻擊嘗試: {file_path}")
        abort(403)

    if not full.exists():
        return jsonify(error="文件不存在"), 404

    return send_file(str(full), as_attachment=True, download_name=full.name)


@app.route(f"{API_PREFIX}/health")
def api_health():
    """健康檢查"""
    stats = task_mgr.get_stats()
    return jsonify(
        status="healthy",
        version="2.0.0",
        api_version=API_VERSION,
        ffmpeg=ffmpeg_ok,
        whisper_ready=_whisper_ready(),
        stats=stats,
        download_dir=str(DOWNLOAD_DIR),
    )


@app.route(f"{API_PREFIX}/stats")
def api_stats():
    """獲取系統統計（未來可能加權限驗證）"""
    stats = task_mgr.get_stats()
    disk_ok, disk_msg = check_disk_space(DOWNLOAD_DIR)
    return jsonify(
        tasks=stats,
        disk=dict(ok=disk_ok, message=disk_msg),
        ffmpeg=ffmpeg_ok,
        config=dict(
            max_concurrent=config.MAX_CONCURRENT_TASKS,
            task_timeout=config.TASK_TIMEOUT,
            api_version=API_VERSION,
        ),
    )


def _whisper_ready():
    """檢查 Whisper 模型是否已加載"""
    try:
        from core.transcriber import _whisper_model
        return _whisper_model is not None
    except ImportError:
        return False


# ─── 啟動入口 ────────────────────────────────────────────
if __name__ == "__main__":
    print()
    print("  ╔═══════════════════════════════════════════════════════╗")
    print("  ║     YouTube Extractor Pro  v2.0.0                       ║")
    print("  ║     智能視頻下載 · MP3+字幕 · AI 轉錄                  ║")
    print("  ║     健壯性 ↑ · 效率 ↑ · 模塊化架構                    ║")
    print("  ╚═══════════════════════════════════════════════════════╝")
    print()

    # 啟動時清理
    logger.info("正在清理過期任務和文件...")
    cleaned = task_mgr.cleanup()
    logger.info(f"清理完成: {cleaned['tasks']} 任務, {cleaned['files']} 文件")

    # 打印狀態
    if ffmpeg_ok:
        print("  ✅ FFmpeg  已就緒")
    else:
        print("  ⚠️  FFmpeg 未安裝 — MP3/AI 轉錄不可用")
        print("     安裝: brew install ffmpeg")

    print(f"  ℹ️  Whisper model: {WHISPER_MODEL_SIZE} (首次使用時自動下載)")
    print(f"  ℹ️  最大並發任務數: {config.MAX_CONCURRENT_TASKS}")
    print(f"  ℹ️  任務超時: {config.TASK_TIMEOUT}秒")
    print()
    print(f"  🌐  http://{HOST}:{PORT}")
    print(f"  📁  下載目錄: {DOWNLOAD_DIR}")
    print("  🛑  按 Ctrl+C 停止")
    print()

    # 自動打開瀏覽器
    threading.Timer(1.5, lambda: webbrowser.open(f"http://localhost:{PORT}")).start()

    # 啟動 Flask
    app.run(host=HOST, port=PORT, debug=DEBUG)
