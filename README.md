# 🎬 YouTube Extractor Pro

**智能 YouTube 视频/字幕提取工具** - 科技时尚风 UI，支持本地 AI 语音转录

## ✨ 核心功能

- ✅ **视频下载**：支持多种清晰度选择 (1080p/720p/480p/最佳画质)
- ✅ **字幕提取**：自动提取 YouTube 官方字幕
- ✅ **AI 转录**：使用 OpenAI Whisper 进行本地语音识别（无字幕时自动启用）
- ✅ **多语言支持**：繁体中文、简体中文、English、日本語、한국어
- ✅ **科技 UI**：现代感设计，流畅动画效果
- ✅ **本地运行**：无需云端，保护隐私

## 🛠️ 技术栈

### 后端
- **FastAPI**：高性能异步 API 框架
- **yt-dlp**：YouTube 视频下载引擎
- **OpenAI Whisper**：本地语音识别模型
- **FFmpeg**：音视频处理

### 前端
- **HTML5 + CSS3**：原生开发，无框架依赖
- **Vanilla JavaScript**：轻量级交互
- **响应式设计**：支持桌面/平板/手机

## 📦 安装步骤

### 1. 系统依赖

确保已安装 **FFmpeg**：

```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt update
sudo apt install ffmpeg

# Windows (使用 Chocolatey)
choco install ffmpeg
```

### 2. Python 环境

```bash
cd youtube-extractor/backend

# 创建虚拟环境（推荐）
python3 -m venv venv

# 激活虚拟环境
# macOS/Linux:
source venv/bin/activate
# Windows:
venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt
```

⚠️ **注意**：首次运行会自动下载 Whisper 模型（约 140MB），请保持网络畅通。

## 🚀 使用方法

### 启动后端服务

```bash
cd youtube-extractor/backend
python main.py
```

服务将在 **http://localhost:8000** 启动。

### 打开前端界面

直接在浏览器中打开：

```bash
# 方法1：直接打开文件
open frontend/index.html

# 方法2：使用 Python 简易服务器
cd frontend
python -m http.server 8080
# 然后访问 http://localhost:8080
```

## 📖 使用指南

### 1. 下载视频

1. 粘贴 YouTube 链接
2. 勾选 "下载视频 (MP4)"
3. 选择清晰度（建议选"最佳画质"）
4. 点击 "开始提取"

### 2. 提取字幕

1. 粘贴 YouTube 链接
2. 勾选 "提取字幕"
3. 点击 "开始提取"
4. 如果视频有字幕，会自动下载 `.srt` 文件

### 3. AI 语音转录

当视频没有字幕时：

1. 勾选 "AI 语音转录"
2. 选择语言（默认：繁体中文）
3. 点击 "开始提取"
4. Whisper 会自动识别语音并生成文本文件

⏰ **转录时间**：
- `tiny` 模型：约 0.5x 实时
- `base` 模型：约 1x 实时（默认）
- `small` 模型：约 2x 实时

## 🎛️ 高级配置

### 修改 Whisper 模型大小

编辑 `backend/main.py` 第 26 行：

```python
WHISPER_MODEL_SIZE = "base"  # 可选: tiny, base, small, medium, large
```

**模型对比**：

| 模型 | 大小 | 速度 | 准确度 |
|------|------|------|--------|
| tiny | 75 MB | ⚡⚡⚡⚡ | ⭐⭐ |
| base | 140 MB | ⚡⚡⚡ | ⭐⭐⭐ |
| small | 460 MB | ⚡⚡ | ⭐⭐⭐⭐ |
| medium | 1.5 GB | ⚡ | ⭐⭐⭐⭐⭐ |
| large | 2.9 GB | 🐢 | ⭐⭐⭐⭐⭐⭐ |

### 修改下载目录

编辑 `backend/main.py` 第 33 行：

```python
DOWNLOAD_DIR = BASE_DIR / "downloads"  # 改成你想要的目录
```

## 🐛 常见问题

### Q1: 启动时提示 "No module named 'whisper'"

**A**: 确保在虚拟环境中安装了依赖：

```bash
pip install -r requirements.txt
```

### Q2: 转录速度很慢

**A**: 换用更小的模型（`tiny` 或 `base`），或在有 GPU 的机器上运行。

### Q3: 下载失败，提示 "ERROR: [youtube] ..."

**A**: 更新 yt-dlp 到最新版本：

```bash
pip install -U yt-dlp
```

### Q4: 前端无法连接后端

**A**: 确保后端已在 `http://localhost:8000` 运行，检查浏览器控制台是否有 CORS 错误。

## 📁 项目结构

```
youtube-extractor/
├── backend/
│   ├── main.py              # FastAPI 后端服务
│   └── requirements.txt     # Python 依赖
├── frontend/
│   └── index.html          # 科技风前端界面
├── downloads/              # 下载文件保存目录
└── README.md              # 本文件
```

## 🔒 隐私声明

- ✅ 所有处理在本地完成
- ✅ 无需上传视频到云端
- ✅ Whisper 模型完全离线运行
- ✅ 不收集任何用户数据

## 📄 许可证

MIT License - 可自由使用和修改

## 🙏 致谢

- [yt-dlp](https://github.com/yt-dlp/yt-dlp) - YouTube 下载引擎
- [OpenAI Whisper](https://github.com/openai/whisper) - 语音识别模型
- [FastAPI](https://fastapi.tiangolo.com/) - 现代 Python API 框架

---

**开发者**: Senior Developer J  
**版本**: 1.0.0  
**最后更新**: 2026-06-13
