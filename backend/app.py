#!/usr/bin/env python3
"""
YouTube Extractor Backend (Flask 版本)
高性能 YouTube 视频/字幕提取服务
支持视频下载、字幕提取、AI 语音转录
"""

import os
import sys
import json
import uuid
import threading
from pathlib import Path
from typing import Optional, Dict, Any

from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import yt_dlp
import whisper
import ffmpeg

# 初始化 Flask
app = Flask(__name__)
CORS(app)  # 允许跨域

# 配置路径
BASE_DIR = Path(__file__).parent.parent
DOWNLOAD_DIR = BASE_DIR / "downloads"

# 确保下载目录存在
DOWNLOAD_DIR.mkdir(exist_ok=True)

# 全局任务状态存储
tasks: Dict[str, Dict[str, Any]] = {}

# 加载 Whisper 模型（懒加载）
whisper_model = None
WHISPER_MODEL_SIZE = "base"  # 可选: tiny, base, small, medium, large


def get_whisper_model():
    """懒加载 Whisper 模型"""
    global whisper_model
    if whisper_model is None:
        print(f"📥 Loading Whisper model: {WHISPER_MODEL_SIZE}")
        whisper_model = whisper.load_model(WHISPER_MODEL_SIZE)
        print("✅ Whisper model loaded successfully")
    return whisper_model


def progress_hook(d: Dict[str, Any], task_id: str):
    """yt-dlp 进度回调"""
    if task_id in tasks:
        if d['status'] == 'downloading':
            total = d.get('total_bytes') or d.get('total_bytes_estimate', 0)
            downloaded = d.get('downloaded_bytes', 0)
            if total > 0:
                progress = (downloaded / total) * 100
                tasks[task_id]['progress'] = progress
                tasks[task_id]['message'] = f"下载中... {progress:.1f}%"
        elif d['status'] == 'finished':
            tasks[task_id]['progress'] = 100
            tasks[task_id]['message'] = "下载完成"


def process_video(request_data: Dict[str, Any], task_id: str):
    """处理视频下载和转录任务"""
    try:
        tasks[task_id] = {
            'status': 'processing',
            'progress': 0,
            'message': '开始处理...',
            'result': None
        }

        url = request_data['url']
        quality = request_data.get('quality', 'best')
        extract_subtitle = request_data.get('extract_subtitle', True)
        transcribe = request_data.get('transcribe', False)
        language = request_data.get('language', 'zh-Hant')

        # 创建任务专属下载目录
        task_dir = DOWNLOAD_DIR / task_id
        task_dir.mkdir(exist_ok=True)

        # 配置 yt-dlp 选项
        ydl_opts = {
            'outtmpl': str(task_dir / '%(title)s.%(ext)s'),
            'progress_hooks': [lambda d: progress_hook(d, task_id)],
            'noplaylist': True,
        }

        # 获取视频信息
        tasks[task_id]['message'] = '获取视频信息...'
        with yt_dlp.YoutubeDL({'quiet': True}) as ydl:
            info = ydl.extract_info(url, download=False)
            video_title = info.get('title', 'unknown')
            video_id = info.get('id', '')

        print(f"📹 Processing video: {video_title} (ID: {video_id})")

        result_files = {
            'video': None,
            'subtitle': None,
            'transcription': None
        }

        # 1. 下载视频
        if quality != 'audio_only':
            tasks[task_id]['message'] = '正在下载视频...'
            ydl_opts['format'] = quality if quality != 'best' else 'bestvideo+bestaudio/best'

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])

            # 查找下载的视频文件
            for file in task_dir.iterdir():
                if file.suffix in ['.mp4', '.webm', '.mkv', '.avi']:
                    result_files['video'] = str(file.relative_to(DOWNLOAD_DIR))
                    break

        # 2. 提取字幕
        if extract_subtitle:
            tasks[task_id]['message'] = '检查字幕...'
            subtitle_opts = {
                'outtmpl': str(task_dir / '%(title)s.%(ext)s'),
                'writesubtitles': True,
                'writeautomaticsub': True,
                'subtitleslangs': ['zh-Hans', 'zh-Hant', 'en', 'ja', 'ko'],
                'skip_download': True,
            }

            try:
                with yt_dlp.YoutubeDL(subtitle_opts) as ydl:
                    ydl.download([url])

                # 查找字幕文件
                for file in task_dir.iterdir():
                    if file.suffix in ['.srt', '.vtt', '.ass']:
                        result_files['subtitle'] = str(file.relative_to(DOWNLOAD_DIR))
                        break
            except Exception as e:
                print(f"⚠️ 字幕提取失败: {e}")
                tasks[task_id]['message'] = '字幕提取失败，尝试 AI 转录...'

        # 3. AI 语音转录（如果没有字幕或用户要求）
        if transcribe or (not result_files['subtitle'] and extract_subtitle):
            tasks[task_id]['message'] = '正在使用 AI 转录音频...'
            tasks[task_id]['progress'] = 50

            # 下载音频
            audio_path = task_dir / f"{video_title}.mp3"
            audio_opts = {
                'outtmpl': str(audio_path.with_suffix('')),
                'format': 'bestaudio/best',
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
            }

            with yt_dlp.YoutubeDL(audio_opts) as ydl:
                ydl.download([url])

            # 使用 Whisper 转录
            tasks[task_id]['message'] = 'AI 模型中...'
            model = get_whisper_model()
            result = model.transcribe(
                str(audio_path),
                language=language if language != 'auto' else None
            )

            # 保存转录结果
            transcription_path = task_dir / f"{video_title}_transcription.txt"
            with open(transcription_path, 'w', encoding='utf-8') as f:
                f.write(result['text'])

            result_files['transcription'] = str(transcription_path.relative_to(DOWNLOAD_DIR))
            tasks[task_id]['progress'] = 90

        # 完成任务
        tasks[task_id]['status'] = 'completed'
        tasks[task_id]['progress'] = 100
        tasks[task_id]['message'] = '处理完成！'
        tasks[task_id]['result'] = {
            'title': video_title,
            'video_id': video_id,
            'files': result_files
        }

        print(f"✅ Task {task_id} completed successfully")

    except Exception as e:
        print(f"❌ Task {task_id} failed: {e}")
        import traceback
        traceback.print_exc()
        tasks[task_id]['status'] = 'failed'
        tasks[task_id]['message'] = f'处理失败: {str(e)}'


@app.route('/')
def index():
    """返回前端页面"""
    return send_file('../frontend/index.html')


@app.route('/api/extract', methods=['POST'])
def extract_video():
    """提交视频提取任务"""
    try:
        data = request.get_json()
        task_id = str(uuid.uuid4())

        # 在后台线程中处理任务
        thread = threading.Thread(target=process_video, args=(data, task_id))
        thread.start()

        return jsonify({"task_id": task_id, "message": "任务已提交"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/task/<task_id>')
def get_task_status(task_id):
    """查询任务状态"""
    if task_id not in tasks:
        return jsonify({"error": "任务不存在"}), 404
    return jsonify(tasks[task_id])


@app.route('/api/download/<path:file_path>')
def download_file(file_path):
    """下载处理后的文件"""
    from flask import safe_join
    full_path = DOWNLOAD_DIR / file_path
    if not full_path.exists():
        return jsonify({"error": "文件不存在"}), 404

    return send_file(
        path_or_file=str(full_path),
        as_attachment=True,
        download_name=full_path.name
    )


@app.route('/api/health')
def health_check():
    """健康检查"""
    return jsonify({
        "status": "healthy",
        "whisper_ready": whisper_model is not None
    })


if __name__ == "__main__":
    print("=" * 50)
    print("🚀 YouTube Extractor Pro - 后端服务启动")
    print("=" * 50)
    print("🌐 服务地址: <ADDRESS_REDACTED>")
    print("📱 前端界面: ../frontend/index.html")
    print("=" * 50)
    print("💡 使用提示:")
    print("   1. 在浏览器中打开 frontend/index.html")
    print("   2. 粘贴 YouTube 链接并开始提取")
    print("   3. 按 Ctrl+C 停止服务")
    print("=" * 50)
    print()

    app.run(host='0.0.0.0', port=8000, debug=True)
