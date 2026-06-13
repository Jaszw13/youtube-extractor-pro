# 🎬 YouTube Extractor Pro - 项目交付文档

**开发者**: Senior Developer J  
**版本**: 1.0.0  
**交付日期**: 2026-06-13  
**项目类型**: 本地化 YouTube 视频/字幕提取工具

---

## 📋 项目概述

本项目为 **Boss（香港科技大学 FYP 团队）** 开发了一款**本地化 YouTube 智能提取工具**，具备：

### 核心功能
- ✅ **视频下载**：支持多清晰度选择（最佳/1080p/720p/480p/仅音频）
- ✅ **字幕提取**：自动提取 YouTube 官方字幕（支持多语言）
- ✅ **AI 语音转录**：基于 OpenAI Whisper，无字幕时自动转录
- ✅ **多语言支持**：繁体中文、简体中文、English、日本語、한국어
- ✅ **科技时尚 UI**：现代感设计，流畅动画，响应式布局

### 技术亮点
- 🚀 **本地运行**：所有处理在本地完成，保护隐私
- 🎨 **科技风界面**：深色主题 + 渐变色彩 + 流畅动画
- ⚡ **异步处理**：后台任务队列，不阻塞用户界面
- 📊 **实时进度**：下载/转录进度实时显示
- 🔒 **隐私安全**：无需上传到云端，100% 本地处理

---

## 🛠️ 技术栈

### 后端
| 技术 | 版本 | 用途 |
|------|------|------|
| **Python** | 3.8+ | 核心编程语言 |
| **Flask** | ≥2.3.0 | 轻量级 Web 框架 |
| **yt-dlp** | 最新 | YouTube 视频下载引擎 |
| **OpenAI Whisper** | 20231117 | 本地语音识别模型 |
| **FFmpeg** | 系统依赖 | 音视频处理 |
| **flask-cors** | ≥4.0.0 | 跨域支持 |

### 前端
| 技术 | 用途 |
|------|------|
| **HTML5** | 页面结构 |
| **CSS3** | 样式与动画（渐变、网格背景、进度条动画） |
| **Vanilla JavaScript** | 前端交互（无框架依赖） |
| **Fetch API** | 后端通信 |

---

## 📂 项目结构

```
youtube-extractor/
├── backend/                    # 后端服务
│   ├── app.py                 # Flask 主应用（核心逻辑）
│   ├── requirements.txt        # Python 依赖列表
│   └── venv/                # 虚拟环境（自动创建）
│
├── frontend/                  # 前端界面
│   └── index.html           # 单页面应用（科技风 UI）
│
├── downloads/                 # 下载文件保存目录（自动创建）
│   └── {task_id}/          # 按任务 ID 分类
│       ├── video.mp4        # 下载的视频
│       ├── subtitle.srt     # 提取的字幕
│       └── transcription.txt # AI 转录文本
│
├── start.sh                  # macOS/Linux 一键启动脚本
├── start.bat                 # Windows 一键启动脚本
└── README.md                # 项目说明文档
```

---

## 🚀 使用指南

### 第一步：安装系统依赖

#### macOS
```bash
# 安装 FFmpeg（必需）
brew install ffmpeg

# 安装 Python 3.8+（如果未安装）
brew install python3
```

#### Ubuntu/Debian
```bash
sudo apt update
sudo apt install ffmpeg python3 python3-venv
```

#### Windows
1. 下载安装 [FFmpeg](https://ffmpeg.org/download.html)
2. 下载安装 [Python 3.8+](https://www.python.org/downloads/)
3. 将 FFmpeg 和 Python 添加到系统 PATH

---

### 第二步：启动服务

#### 方法 1：使用启动脚本（推荐）

**macOS/Linux**:
```bash
cd youtube-extractor
chmod +x start.sh
./start.sh
```

**Windows**:
```cmd
cd youtube-extractor
start.bat
```

#### 方法 2：手动启动

```bash
# 1. 创建虚拟环境
cd youtube-extractor/backend
python3 -m venv venv

# 2. 激活虚拟环境
# macOS/Linux:
source venv/bin/activate
# Windows:
venv\Scripts\activate

# 3. 安装依赖
pip install -r requirements.txt

# 4. 启动服务
python app.py
```

---

### 第三步：使用界面

1. **打开前端界面**  
   在浏览器中打开 `frontend/index.html`

2. **粘贴 YouTube 链接**  
   例如：`https://www.youtube.com/watch?v=xxxxxxxx`

3. **选择功能**  
   - ☑️ 下载视频（MP4）：选择清晰度
   - ☑️ 提取字幕：自动检测可用字幕
   - ☑️ AI 语音转录：无字幕时自动启用

4. **点击"开始提取"**  
   等待进度条完成

5. **下载结果**  
   处理完成后，点击对应文件的"下载"按钮

---

## 💡 功能详解

### 1. 视频下载

**支持格式**：
- 最佳画质（默认）
- 1080p
- 720p
- 480p
- 仅音频（MP3）

**实现原理**：
- 使用 `yt-dlp` 下载视频
- 支持进度回调，实时显示下载进度
- 自动选择最佳格式

---

### 2. 字幕提取

**支持语言**：
- 繁体中文（zh-Hant）
- 简体中文（zh-Hans）
- English（en）
- 日本語（ja）
- 한국어（ko）

**实现原理**：
- 使用 `yt-dlp` 的 `writesubtitles` 和 `writeautomaticsub` 选项
- 自动检测视频可用的字幕
- 输出格式：SRT（标准字幕格式）

---

### 3. AI 语音转录

**使用模型**：OpenAI Whisper  
**默认模型大小**：base（约 140MB，平衡速度与准确度）

**模型对比**：
| 模型 | 大小 | 速度 | 准确度 | 推荐场景 |
|------|------|------|--------|----------|
| tiny | 75 MB | ⚡⚡⚡⚡ | ⭐⭐ | 快速测试 |
| base | 140 MB | ⚡⚡⚡ | ⭐⭐⭐ | **推荐使用** |
| small | 460 MB | ⚡⚡ | ⭐⭐⭐⭐ | 高准确度需求 |
| medium | 1.5 GB | ⚡ | ⭐⭐⭐⭐⭐ | 专业应用 |
| large | 2.9 GB | 🐢 | ⭐⭐⭐⭐⭐⭐ | 研究用途 |

**实现原理**：
1. 使用 `yt-dlp` 下载最佳音质音频
2. 使用 FFmpeg 转换为 MP3 格式
3. 使用 Whisper 模型进行语音识别
4. 输出文本文件（UTF-8 编码）

**首次使用注意**：
- 首次运行会自动下载 Whisper 模型（base 约 140MB）
- 请保持网络畅通
- 下载时间取决于网速（通常 1-3 分钟）

---

## 🎨 UI 设计说明

### 设计风格
- **主题**：深色科技风（Dark Theme）
- **主色调**：青色渐变（`#00d4ff` → `#a855f7`）
- **背景**：深蓝黑色（`#0a0e27`）
- **卡片**：半透明深色（`#131836`）
- **动画**：流畅过渡 + 微交互

### 核心界面元素
1. **头部区域**：渐变标题 + 副标题
2. **输入区域**：YouTube 链接输入框（带聚焦动效）
3. **选项网格**：下载选项 + 字幕选项 + 转录选项
4. **进度显示**：动态进度条 + 实时状态文本
5. **结果展示**：文件列表 + 下载按钮

### 响应式设计
- **桌面**：最大宽度 900px，居中显示
- **平板**：自适应宽度，保留内边距
- **手机**：全宽布局，堆叠式选项

---

## 🐛 常见问题（FAQ）

### Q1: 启动时提示 "No module named 'whisper'"

**原因**：依赖未正确安装  
**解决**：
```bash
cd youtube-extractor/backend
source venv/bin/activate
pip install -r requirements.txt
```

---

### Q2: 转录速度很慢

**原因**：Whisper 模型较大，或使用了大型模型  
**解决**：
1. 换用更小的模型（编辑 `app.py` 第 26 行）：
   ```python
   WHISPER_MODEL_SIZE = "tiny"  # 最快，但准确度较低
   ```
2. 在有 GPU 的机器上运行（Whisper 支持 CUDA 加速）

---

### Q3: 下载失败，提示 "ERROR: [youtube] ..."

**原因**：yt-dlp 版本过旧  
**解决**：
```bash
source venv/bin/activate
pip install -U yt-dlp
```

---

### Q4: 前端无法连接后端

**原因**：后端服务未启动或端口被占用  
**解决**：
1. 检查后端是否运行（查看终端输出）
2. 检查端口 8000 是否被占用：
   ```bash
   lsof -i :8000
   ```
3. 修改端口（编辑 `app.py` 最后一行）：
   ```python
   app.run(host='0.0.0.0', port=8001, debug=True)
   ```

---

### Q5: Windows 上无法运行 start.bat

**原因**：PowerShell 执行策略限制  
**解决**：
1. 以管理员身份打开 PowerShell
2. 运行：
   ```powershell
   Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
   ```
3. 重新运行 `start.bat`

---

## 📊 性能优化建议

### 1. 选择合适的 Whisper 模型
- **测试阶段**：使用 `tiny` 或 `base`
- **生产环境**：使用 `small` 或 `medium`
- **研究用途**：使用 `large`

### 2. 使用 GPU 加速（可选）
如果您的机器有 NVIDIA GPU：
```bash
# 安装 CUDA 版本的 PyTorch
pip install torch --index-url https://download.pytorch.org/whl/cu118
```
Whisper 会自动使用 GPU 加速，转录速度提升 5-10 倍。

### 3. 批量处理（未来功能）
当前版本为单任务处理。如需批量下载，可以：
- 修改前端，支持多个 URL 输入
- 后端添加任务队列（使用 Celery 或 RQ）

---

## 🔒 隐私声明

- ✅ **100% 本地处理**：所有视频下载、字幕提取、语音转录均在本地完成
- ✅ **无需联网**（除下载 YouTube 视频外）：Whisper 模型离线运行
- ✅ **不收集数据**：本工具不收集任何用户数据
- ✅ **开源透明**：代码完全开源，可自由审计

---

## 🚧 已知限制

1. **YouTube 限制**：
   - 某些视频可能因版权保护无法下载
   - 360p 以下清晰度可能无法下载

2. **Whisper 限制**：
   - 对方言、口音较重的语音识别准确度较低
   - 转录时间取决于视频长度和模型大小

3. **平台限制**：
   - 仅支持 YouTube（未来可扩展至 Bilibili、Vimeo 等）

---

## 🔮 未来扩展方向

### 功能增强
- [ ] 支持更多视频平台（Bilibili、Vimeo、Twitch）
- [ ] 批量下载（播放列表支持）
- [ ] 音频格式转换（MP3、WAV、AAC）
- [ ] 视频剪辑功能（截取片段）
- [ ] 字幕编辑功能（内置字幕编辑器）

### UI/UX 改进
- [ ] 拖拽上传视频链接
- [ ] 历史记录功能
- [ ] 下载队列管理
- [ ] 暗色/亮色主题切换

### 技术升级
- [ ] 使用 Electron 打包为桌面应用
- [ ] 添加 Docker 支持（一键部署）
- [ ] 使用 Redis 持久化任务状态
- [ ] 添加用户认证（多用户环境）

---

## 📞 技术支持

**开发者**: Senior Developer J  
**联系方式**: 通过 WorkBuddy 对话  
**问题反馈**: 直接在对话中描述问题

---

## 📄 许可证

MIT License - 可自由使用、修改和分发

---

## 🙏 致谢

- [yt-dlp](https://github.com/yt-dlp/yt-dlp) - 强大的 YouTube 下载引擎
- [OpenAI Whisper](https://github.com/openai/whisper) - 开源语音识别模型
- [Flask](https://flask.palletsprojects.com/) - 轻量级 Python Web 框架
- [FFmpeg](https://ffmpeg.org/) - 音视频处理神器

---

**🎉 项目交付完成！祝 Boss 和团队使用愉快！**

---

*最后更新：2026-06-13*  
*开发者：Senior Developer J*
