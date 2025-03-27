# 数字人教师系统

一个基于人工智能的数字人教师系统，能够自动处理教学文档并进行智能教学。

## 功能特点

- 📚 支持多种文档格式（PPT、Word、PDF）
- 🤖 智能教学讲解
- 💬 实时互动问答
- 🎙️ 自然语音合成
- 🌐 实时WebSocket通信
- 🎨 美观的用户界面

## 技术栈

- 后端：Python + Flask + WebSocket
- 前端：Vue.js + Element Plus
- AI：DashScope API（通义千问）
- 语音：DashScope TTS
- 文档处理：python-pptx, python-docx, PyPDF2

## 安装说明

1. 克隆项目
```bash
git clone [项目地址]
cd digital_teacher
```

2. 安装依赖
```bash
pip install -r requirements.txt
```

3. 配置环境变量
```bash
# Windows
set DASHSCOPE_API_KEY=你的API密钥

# Linux/Mac
export DASHSCOPE_API_KEY=你的API密钥
```

## 使用方法

1. 启动服务器
```bash
python digital_teacher/app.py
```

2. 访问系统
打开浏览器访问：`http://localhost:5000`

3. 上传教学文件
- 支持的文件格式：PPT、Word、PDF
- 点击上传区域或拖拽文件到上传区域

4. 开始教学
- 系统会自动处理文档内容
- 实时显示教学内容
- 提供互动问答功能
- 支持语音讲解

## 项目结构

```
digital_teacher/
├── app.py                 # 主应用入口
├── main.py               # 命令行入口
├── requirements.txt      # 项目依赖
├── static/              # 静态文件
│   ├── css/            # 样式文件
│   └── js/             # JavaScript文件
├── templates/           # HTML模板
└── core/               # 核心功能模块
    ├── agents/         # 智能代理
    ├── processors/     # 文档处理器
    └── tts/           # 语音合成
```

## 注意事项

1. 需要有效的 DashScope API 密钥
2. 确保网络连接稳定
3. 建议使用现代浏览器访问

## 持续更新中...

- [ ] 添加更多文档格式支持
- [ ] 优化语音合成效果
- [ ] 增加更多互动功能
- [ ] 支持自定义教学风格
- [ ] 添加教学进度保存功能
- [ ] 优化用户界面体验

## 贡献指南

欢迎提交 Issue 和 Pull Request 来帮助改进项目。

## 许可证

MIT License 