@echo off
chcp 65001 >nul
echo ======================================
echo 🚀 YouTube Extractor Pro - 启动脚本
echo ======================================

REM 检查 Python 是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ 错误: 未找到 Python，请先安装 Python 3.8+
    pause
    exit /b 1
)

echo ✅ Python 已安装

REM 检查 FFmpeg 是否安装
where ffmpeg >nul 2>&1
if errorlevel 1 (
    echo ⚠️  警告: 未找到 FFmpeg
    echo    请安装 FFmpeg: https://ffmpeg.org/download.html
    echo.
    set /p answer=是否继续？(y/n): 
    if /i not "%answer%"=="y" exit /b 1
)

REM 进入后端目录
cd /d "%~dp0backend"

REM 检查虚拟环境
if not exist "venv" (
    echo 📦 创建 Python 虚拟环境...
    python -m venv venv
)

REM 激活虚拟环境
echo 🔧 激活虚拟环境...
call venv\Scripts\activate.bat

REM 安装/更新依赖
echo 📥 检查依赖...
pip install -q -r requirements.txt

echo.
echo ✅ 启动后端服务...
echo 🌐 服务地址: <ADDRESS_REDACTED>
echo 📱 前端界面: ..\frontend\index.html
echo.
echo 💡 使用提示:
echo    1. 在浏览器中打开 frontend\index.html
echo    2. 粘贴 YouTube 链接并开始提取
echo    3. 按 Ctrl+C 停止服务
echo.
echo ======================================
echo.

REM 启动 FastAPI
python main.py

pause
