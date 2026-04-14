# 教师数字人系统

一个基于人工智能技术的智能化教学平台，能够自动解析教学文档、生成 AI 讲解内容、合成语音并驱动数字人完成教学演示。

## 功能特点

- � **文档处理**：支持 PPT、Word、PDF 等主流教学文档格式的智能解析
- 🤖 **AI 讲解生成**：基于大语言模型自动生成专业教学讲解内容
- 🎙️ **语音合成**：支持语音克隆技术，输出自然流畅的教学语音
- � **数字人视频**：一键生成数字人教学视频，支持在线播放
- 💬 **实时交互**：基于 WebSocket 的实时消息推送与状态同步
- 🎨 **现代化界面**：响应式设计，支持深色/浅色主题切换

## 技术栈

- **后端**：Python 3.11 + Flask + Flask-SocketIO
- **前端**：Vue 3 + Element Plus
- **AI 服务**：阿里云 DashScope API（通义千问）
- **语音合成**：阿里云 CosyVoice
- **文档处理**：python-pptx、python-docx、PyMuPDF
- **数字人引擎**：DUIX-Avatar

## 系统架构

```
digital_human/
├── digital_teacher/          # 主应用目录
│   ├── app.py                # Flask 主应用入口
│   ├── main.py               # 命令行启动入口
│   ├── core/                 # 核心业务逻辑
│   │   ├── agents/           # AI Agent 模块
│   │   │   ├── knowledge_graph_agent.py    # 知识图谱构建
│   │   │   ├── slide_explanation_agent.py  # 幻灯片讲解生成
│   │   │   ├── course_optimizer_agent.py   # 课程优化
│   │   │   └── ...
│   │   ├── processors/        # 文档处理器
│   │   │   ├── document_processor.py       # 统一文档接口
│   │   │   ├── ppt_processor.py            # PPT 处理器
│   │   │   ├── word_processor.py           # Word 处理器
│   │   │   └── pdf_processor.py            # PDF 处理器
│   │   ├── tts/              # 语音合成模块
│   │   │   ├── manager.py    # TTS 管理器
│   │   │   └── callback.py   # 合成回调处理
│   │   └── integrations/     # 外部集成
│   │       └── face2face_client.py  # 数字人接口
│   ├── templates/             # HTML 模板
│   │   ├── index.html        # 主页面
│   │   ├── login.html        # 登录页面
│   │   └── pdf_viewer.html   # PDF 查看器
│   ├── static/               # 静态资源
│   │   ├── css/              # 样式文件
│   │   ├── js/               # JavaScript 文件
│   │   └── images/           # 图片资源
│   └── utils/                # 工具函数
│       └── ppt_utils.py      # PPT 工具
├── uploads/                  # 上传文件目录
└── outputs/                  # 输出文件目录
    └── audio/                # 生成的音频文件
```

## 环境要求

- Python 3.11+
- Windows 10/11 或 Linux
- Microsoft Office（用于 PPT/Word 文档处理）
- Docker（用于数字人视频生成）

## 安装说明

### 1. 克隆项目

```bash
git clone <项目地址>
cd digital_human
```

### 2. 创建虚拟环境（推荐）

```bash
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

### 4. 配置环境变量

创建 `.env` 文件或设置系统环境变量：

```bash
# 阿里云百炼 API 密钥（必填）
# 获取地址：https://dashscope.console.aliyun.com/
DASHSCOPE_API_KEY=你的API密钥
```

### 5. 安装 Microsoft Office

PPT 和 Word 文档处理依赖 Windows COM 接口，需要安装 Microsoft Office（Word、PowerPoint）。

## 使用方法

### 启动服务

```bash
# 方式一：直接启动
python digital_teacher/app.py

# 方式二：使用主入口
python digital_teacher/main.py
```

服务启动后访问 `http://localhost:5000/`

### 登录账号

- **账号**：123456
- **密码**：000000

### 操作流程

1. **上传课件**：登录后点击上传区域，选择 PPT、Word 或 PDF 文件
2. **文件预览**：上传成功后可在左侧预览文件内容
3. **生成讲解**：系统自动解析文档并生成 AI 讲解内容
4. **语音合成**：将讲解内容转换为语音
5. **生成视频**：点击生成视频按钮，驱动数字人进行教学演示

## 目录说明

| 目录 | 说明 |
|------|------|
| `uploads/` | 用户上传的课件文件 |
| `outputs/audio/` | 生成的语音文件 |
| `duix_avatar_data/face2face/temp/` | 生成的数字人视频 |

## 常见问题

### PPT/Word 文档无法处理

确保已安装 Microsoft Office，并且 Office 程序可以正常运行。系统使用 COM 接口调用 Office 进行文档处理。

### API 调用失败

1. 检查 `DASHSCOPE_API_KEY` 环境变量是否正确配置
2. 确认 API 密钥是否有足够的调用额度
3. 检查网络连接是否正常

### 数字人视频无法生成

1. 确保 Docker Desktop 已启动
2. 检查数字人服务是否正常运行
3. 确认 `duix_avatar_data` 目录映射正确

## 开发说明

### 添加新的文档处理器

1. 在 `digital_teacher/core/processors/` 目录下创建新的处理器类
2. 继承 `BaseProcessor` 类并实现相应方法
3. 在 `document_processor.py` 中注册新的处理器

### 添加新的 AI Agent

1. 在 `digital_teacher/core/agents/` 目录下创建新的 Agent 类
2. 在 `app.py` 中初始化并调用新的 Agent

## 许可证

本项目仅供学习和研究使用。

## 致谢

- 阿里云 DashScope API
- Flask 框架
- Vue.js 框架
- Element Plus 组件库
