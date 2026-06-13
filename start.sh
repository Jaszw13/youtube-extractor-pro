#!/bin/bash
#
# YouTube Extractor Pro - 桌面啟動器
# 雙擊此文件或通過 .app 啟動
#

# ─── 配置 ────────────────────────────────────────────
APP_DIR="/Users/js/WorkBuddy/youtube-extractor"
VENV_PYTHON="$APP_DIR/venv/bin/python3"
APP_SCRIPT="$APP_DIR/app.py"
PORT=8001
URL="http://localhost:${PORT}"

# ─── 檢查是否已在運行 ──────────────────────────────
if lsof -i :${PORT} -sTCP:LISTEN >/dev/null 2>&1; then
    echo "✅ YouTube Extractor Pro 已在運行"
    open "${URL}"
    exit 0
fi

# ─── 啟動 Flask 服務器（後台） ──────────────────────
echo "🚀 正在啟動 YouTube Extractor Pro..."

# 使用 nohup 在後台啟動，日誌輸出到文件
cd "$APP_DIR"
nohup "$VENV_PYTHON" "$APP_SCRIPT" > "$APP_DIR/youtube_extractor.log" 2>&1 &
SERVER_PID=$!

echo "   服務器 PID: $SERVER_PID"
echo "   等待服務器啟動..."

# ─── 等待服務器就緒 ────────────────────────────────
MAX_WAIT=15
WAITED=0
while [ $WAITED -lt $MAX_WAIT ]; do
    if curl -s "http://127.0.0.1:${PORT}/api/v1/health" >/dev/null 2>&1; then
        echo "✅ 服務器已就緒！"
        break
    fi
    sleep 1
    WAITED=$((WAITED + 1))
done

if [ $WAITED -ge $MAX_WAIT ]; then
    echo "⚠️ 服務器啟動超時，請檢查日誌: $APP_DIR/youtube_extractor.log"
    exit 1
fi

# ─── 打開瀏覽器 ──────────────────────────────────────
open "${URL}"
echo "🌐 已在瀏覽器中打開: ${URL}"
echo ""
echo "📌 使用完畢後，運行以下命令停止服務器："
echo "   kill $SERVER_PID"
echo "   或: lsof -i :${PORT} -t | xargs kill"

# 保存 PID 以便後續關閉
echo "$SERVER_PID" > "$APP_DIR/.server_pid"
