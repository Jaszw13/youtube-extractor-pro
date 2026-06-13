#!/bin/bash
#
# YouTube Extractor Pro - 停止服務器
#

APP_DIR="/Users/js/WorkBuddy/youtube-extractor"
PID_FILE="$APP_DIR/.server_pid"
PORT=8001

if [ -f "$PID_FILE" ]; then
    PID=$(cat "$PID_FILE")
    if kill -0 "$PID" 2>/dev/null; then
        kill "$PID"
        rm -f "$PID_FILE"
        echo "✅ YouTube Extractor Pro 已停止 (PID: $PID)"
    else
        rm -f "$PID_FILE"
        echo "ℹ️  服務器進程已不存在"
    fi
else
    # 嘗試通過端口查找
    PID=$(lsof -i :${PORT} -t 2>/dev/null)
    if [ -n "$PID" ]; then
        kill $PID
        echo "✅ YouTube Extractor Pro 已停止 (PID: $PID)"
    else
        echo "ℹ️  沒有找到運行中的服務器"
    fi
fi
