#!/bin/bash
# ============================================================
#  YouTube Extractor Pro - Push to GitHub
#  雙擊或在 Terminal 中運行此腳本
# ============================================================

set -e

PROJECT_DIR="/Users/js/WorkBuddy/youtube-extractor"
REPO_NAME="youtube-extractor-pro"
BRANCH="main"

cd "$PROJECT_DIR"

echo ""
echo "  ╔═══════════════════════════════════════════════╗"
echo "  ║   YouTube Extractor Pro → GitHub Push         ║"
echo "  ╚═══════════════════════════════════════════════╝"
echo ""

# ---- Step 1: Check gh CLI auth ----
echo "🔍 [1/5] 檢查 GitHub 登入狀態..."
if ! gh auth status &>/dev/null; then
    echo ""
    echo "⚠️  你還未登入 GitHub CLI"
    echo "正在啟動登入流程..."
    echo ""
    gh auth login
    if [ $? -ne 0 ]; then
        echo "❌ GitHub 登入失敗，請重試"
        exit 1
    fi
fi
echo "✅ GitHub 已登入"

# ---- Step 2: Initialize git ----
echo ""
echo "📦 [2/5] 初始化 Git 倉庫..."
if [ ! -d ".git" ]; then
    git init
    git branch -m "$BRANCH"
    echo "✅ Git 倉庫已初始化"
else
    echo "✅ Git 倉庫已存在"
fi

# ---- Step 3: Add and commit ----
echo ""
echo "📝 [3/5] 添加文件並提交..."
git add -A

# Check if there are changes to commit
if git diff --cached --quiet 2>/dev/null && [ "$(git log --oneline 2>/dev/null | wc -l)" -gt 0 ]; then
    echo "✅ 沒有新的變更需要提交"
else
    git commit -m "feat: YouTube Extractor Pro v2.0.0 - 初始提交

- 模塊化架構 (config/core/app)
- MP4 下載、MP3+字幕提取、AI 語音轉錄
- 健壯性：日誌系統、URL驗證、磁盤檢查、任務超時
- 效率：並發控制、懶加載Whisper
- 升級預留：API版本化、數據庫接口、Webhook
- 前端：深色/淺色主題、提取歷史、鍵盤快捷鍵
- 桌面App：macOS .app bundle"
    echo "✅ 提交成功"
fi

# ---- Step 4: Create GitHub repo ----
echo ""
echo "🌐 [4/5] 創建 GitHub Repository..."

# Check if remote already exists
if git remote get-url origin &>/dev/null; then
    echo "✅ Remote origin 已存在: $(git remote get-url origin)"
else
    gh repo create "$REPO_NAME" --public --source=. --description "🎬 YouTube Extractor Pro - 智能視頻下載·MP3+字幕·AI轉錄"
    echo "✅ GitHub Repository 已創建"
fi

# ---- Step 5: Push ----
echo ""
echo "🚀 [5/5] 推送到 GitHub..."
git push -u origin "$BRANCH" --force-with-lease 2>&1 || git push -u origin "$BRANCH"
echo ""
echo "  ╔═══════════════════════════════════════════════╗"
echo "  ║            🎉 推送成功！                       ║"
echo "  ╚═══════════════════════════════════════════════╝"
echo ""

# Get repo URL
REPO_URL=$(git remote get-url origin 2>/dev/null | sed 's/\.git$//')
if [ -n "$REPO_URL" ]; then
    echo "📂 Repository: $REPO_URL"
    echo ""
    echo "正在打開瀏覽器..."
    open "$REPO_URL"
fi
