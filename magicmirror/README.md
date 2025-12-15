# 智能健康魔镜系统 (Smart Health Magic Mirror)

<div align="center">

![Version](https://img.shields.io/badge/version-1.0.0-blue.svg)
![Python](https://img.shields.io/badge/python-3.8+-green.svg)
![License](https://img.shields.io/badge/license-MIT-orange.svg)
![Platform](https://img.shields.io/badge/platform-Raspberry%20Pi%20%7C%20Windows-lightgrey.svg)

**一个基于树莓派的智能健康监测魔镜系统**

集成 7 种传感器 + 4 种 AI 算法，提供全方位健康监测与智能交互

[快速开始](#快速开始) • [功能特性](#功能特性) • [系统架构](#系统架构) • [API 文档](#api-文档)

</div>

> **⚠️ 重要更新**：Tkinter UI 已移除，系统现在以 Web 服务模式运行。PyQt 图形界面将单独集成。
> 本文档中涉及镜面 UI 的部分仅供参考，实际使用请参考 Web API 文档。

---

## 📋 目录

- [项目简介](#项目简介)
- [功能特性](#功能特性)
- [系统架构](#系统架构)
- [硬件清单](#硬件清单)
- [快速开始](#快速开始)
- [配置说明](#配置说明)
- [使用指南](#使用指南)
- [API 文档](#api-文档)
- [开发指南](#开发指南)
- [常见问题](#常见问题)
- [项目结构](#项目结构)
- [技术栈](#技术栈)
- [成本分析](#成本分析)
- [贡献指南](#贡献指南)
- [许可证](#许可证)

---

## 🎯 项目简介

智能健康魔镜是一款结合了物联网、人工智能和健康监测技术的创新产品。通过在镜子上集成多种传感器和 AI 算法，实时监测用户的健康状态，并提供个性化的健康建议。

### 核心亮点

- 🎥 **实时视觉分析**：面部情绪识别、皮肤状态分析
- 🌡️ **多维健康监测**：体温、环境温湿度、光照强度
- 🎤 **智能语音交互**：语音控制、AI 对话助手
- 📊 **数据可视化**：Web 仪表盘、历史数据图表
- 🤖 **AI 驱动**：DeepSeek 大模型提供智能健康建议
- 💰 **成本优化**：年运营成本仅需 ¥10 左右

### 适用场景

- 🏠 家庭健康管理
- 💄 美容护肤监测
- 👴 老人健康看护
- 🏥 医疗辅助设备
- 🎓 教育科研项目

---

## ✨ 功能特性

### 1. 健康监测功能

#### 生理指标监测
- ✅ **体温监测**：非接触式红外体温测量（MLX90614）
- ✅ **情绪识别**：基于面部表情的情绪分析（5种情绪）
- ✅ **皮肤分析**：肤色均匀度、亮度、红润度、细腻度评分

#### 环境监测
- ✅ **温湿度监测**：环境温度 + 湿度实时监测（DHT11）
- ✅ **光照强度**：自动调节屏幕亮度（BH1750）
- ✅ **人体感应**：PIR 红外感应，自动唤醒/休眠
- ✅ **声音检测**：CZN-15E声音传感器，检测环境噪音

### 2. AI 智能功能

#### 情绪识别 (Emotion Recognition)
- 基于 OpenCV + Haar Cascade 面部检测
- 支持 5 种情绪：开心、悲伤、生气、平静、惊讶
- 实时情绪状态显示

#### 皮肤分析 (Skin Analysis)
- HSV 色彩空间分析
- 4 维度评分：
  - 均匀度（Uniformity）：0-100分
  - 亮度（Brightness）：0-100分
  - 红润度（Redness）：0-100分
  - 细腻度（Smoothness）：0-100分
- 综合皮肤健康评分

#### 语音识别 (Voice Recognition)
- **三级智能降级策略**：
  1. 百度语音 API（免费 5万次/天，推荐）
  2. Google 语音识别（免费，备用）
  3. CMU Sphinx（离线，最后备选）
- 支持语音命令：拍照、查询温度、健康建议、时间、天气、聊天

#### LLM 对话助手 (DeepSeek)
- 基于 DeepSeek API 的智能对话
- 个性化健康建议生成
- 上下文理解能力
- 成本：仅 ¥0.14/百万 tokens

### 3. 智能控制功能

#### 自动化控制
- ✅ **自动唤醒/休眠**：PIR 感应，5分钟无人自动休眠
- ✅ **亮度自适应**：根据环境光自动调节屏幕亮度
- ✅ **省电模式**：智能电源管理

#### 照片管理
- ✅ **自动拍照**：检测到人脸自动拍照
- ✅ **情绪标注**：照片自动标注情绪信息
- ✅ **照片导出**：支持导出到本地
- ✅ **存储管理**：保留最新 100 张照片

### 4. 用户界面

#### 镜面 UI（Tkinter + Pygame）
- 🖼️ **全屏显示**：沉浸式镜面体验
- 📹 **实时视频**：Pygame 硬件加速，30fps 流畅渲染
- 📊 **数据卡片**：温度、湿度、光照、情绪、皮肤等实时显示
- 💡 **健康建议**：AI 生成的个性化建议滚动显示
- 🎨 **美观界面**：渐变背景、圆角卡片、emoji 表情

#### Web 管理界面（Flask + Bootstrap 5）
- 📱 **响应式设计**：支持手机、平板、电脑访问
- 📊 **数据可视化**：ECharts 图表展示历史数据
- ⚙️ **系统控制**：远程控制屏幕、亮度、自动化设置
- 📷 **照片管理**：浏览、下载、删除照片
- 🔄 **实时刷新**：5秒自动刷新传感器数据

---

## 🏗️ 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                      用户交互层                                │
│  ┌─────────────────────┐      ┌─────────────────────┐       │
│  │   镜面 UI (Tkinter)  │      │  Web 界面 (Flask)   │       │
│  │  - 实时视频显示       │      │  - 数据仪表盘        │       │
│  │  - 健康数据展示       │      │  - 远程控制          │       │
│  │  - 语音交互          │      │  - 照片管理          │       │
│  └─────────────────────┘      └─────────────────────┘       │
└─────────────────────────────────────────────────────────────┘
                              ↕
┌─────────────────────────────────────────────────────────────┐
│                      服务层                                   │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐        │
│  │ 健康分析器    │ │ 语音助手      │ │ 照片管理器    │        │
│  └──────────────┘ └──────────────┘ └──────────────┘        │
│  ┌──────────────┐                                           │
│  │ 智能控制      │  - 自动唤醒/休眠                          │
│  └──────────────┘  - 亮度自适应                             │
└─────────────────────────────────────────────────────────────┘
                              ↕
┌─────────────────────────────────────────────────────────────┐
│                      AI 模块层                                │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐        │
│  │ 情绪识别      │ │ 皮肤分析      │ │ 语音识别      │        │
│  │ (OpenCV)     │ │ (HSV分析)    │ │ (百度/Google) │        │
│  └──────────────┘ └──────────────┘ └──────────────┘        │
│  ┌──────────────┐                                           │
│  │ LLM对话       │  - DeepSeek API                          │
│  └──────────────┘  - 健康建议生成                           │
└─────────────────────────────────────────────────────────────┘
                              ↕
┌─────────────────────────────────────────────────────────────┐
│                      硬件层                                   │
│  ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐   │
│  │摄像头│ │DHT22 │ │MLX   │ │PIR   │ │BH1750│ │麦克风│   │
│  │      │ │温湿度│ │体温  │ │人感  │ │光照  │ │扬声器│   │
│  └──────┘ └──────┘ └──────┘ └──────┘ └──────┘ └──────┘   │
│                   Raspberry Pi 4B                            │
└─────────────────────────────────────────────────────────────┘
                              ↕
┌─────────────────────────────────────────────────────────────┐
│                      数据层                                   │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  MySQL 数据库                                        │   │
│  │  - 用户表、健康记录表、照片表、环境数据表等          │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

### 架构特点

- **分层设计**：UI → 服务 → AI → 硬件，职责清晰
- **模块化**：每个模块独立开发、测试、部署
- **跨平台**：自动检测运行环境（Windows 模拟 / 树莓派硬件）
- **高性能**：多线程并发，UI 渲染 30fps
- **容错性**：传感器/API 失败自动降级，不影响整体运行

---

## 🛒 硬件清单

### 必需硬件

| 硬件 | 型号 | 数量 | 用途 | 参考价格 |
|------|------|------|------|----------|
| 主控板 | Raspberry Pi 4B (4GB) | 1 | 主控制器 | ¥400 |
| 摄像头 | USB 摄像头 (720p+) | 1 | 人脸识别、拍照 | ¥50 |
| 温湿度传感器 | DHT22 | 1 | 环境监测 | ¥15 |
| 体温传感器 | MLX90614 | 1 | 非接触体温 | ¥35 |
| 人体传感器 | HC-SR501 PIR | 1 | 人体检测 | ¥5 |
| 光照传感器 | BH1750 | 1 | 环境光检测 | ¥8 |
| 麦克风 | USB 麦克风 | 1 | 语音输入 | ¥20 |
| 扬声器 | USB 扬声器/3.5mm | 1 | 语音输出 | ¥30 |
| 显示屏 | HDMI 显示器 (15-24寸) | 1 | 镜面显示 | ¥300-800 |
| 单向镜 | 亚克力单向镜 | 1 | 魔镜效果 | ¥100-200 |
| 电源 | 5V 3A 电源适配器 | 1 | 树莓派供电 | ¥30 |

**总成本**：约 ¥1000-1600（不含外壳）

### 可选硬件

| 硬件 | 用途 | 参考价格 |
|------|------|----------|
| 木质/亚克力外框 | 美观固定 | ¥50-200 |
| LED 灯带 | 氛围照明 | ¥20-50 |
| 散热风扇 | 树莓派散热 | ¥10 |
| TF 卡 (64GB) | 系统存储 | ¥50 |

### 硬件连接

```
树莓派 GPIO 接口：
  - DHT22    → GPIO 4  (数据)
  - PIR      → GPIO 17 (信号)
  - BH1750   → I2C (SDA: GPIO 2, SCL: GPIO 3)
  - MLX90614 → I2C (SDA: GPIO 2, SCL: GPIO 3)

USB 接口：
  - 摄像头   → USB 2.0
  - 麦克风   → USB 2.0
  - 扬声器   → USB 2.0 或 3.5mm 音频口

HDMI：
  - 显示屏   → HDMI 0
```

---

## 🚀 快速开始

### 环境要求

- **Python**：3.8 或更高版本
- **操作系统**：
  - Windows 10/11 (开发调试)
  - Raspberry Pi OS (生产部署)
- **数据库**：MySQL 5.7+ (可选)

### 5 分钟快速安装

#### 1. 克隆项目

```bash
git clone https://github.com/yourusername/smart-mirror.git
cd smart-mirror/magicmirror
```

#### 2. 安装依赖

```bash
# 创建虚拟环境（推荐）
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

#### 3. 配置环境变量

复制 `.env.example` 到 `.env`，然后编辑配置：

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```env
# ============ 数据库配置 ============
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_password
MYSQL_DATABASE=mm

# ============ API密钥配置 ============
# DeepSeek API (必需)
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxx

# 百度语音识别 (推荐)
BAIDU_APP_ID=your_app_id
BAIDU_API_KEY=your_api_key
BAIDU_SECRET_KEY=your_secret_key
```

#### 4. 初始化数据库（可选）

```bash
mysql -u root -p < database/schema.sql
```

#### 5. 启动系统

```bash
# 启动完整系统（UI + Web）
python main.py

# 仅 Web 服务
python main.py --no-ui

# 仅镜面 UI
python main.py --no-web

# 全屏模式
python main.py --fullscreen
```

#### 6. 访问界面

- **镜面 UI**：启动后自动打开
- **Web 管理界面**：http://localhost:5000

---

## ⚙️ 配置说明

### API 密钥获取

#### DeepSeek API（必需）

1. 访问 [DeepSeek 平台](https://platform.deepseek.com)
2. 注册账号并登录
3. 进入 API Keys 页面
4. 创建新的 API Key
5. 复制 Key 到 `.env` 文件中的 `DEEPSEEK_API_KEY`

**费用**：¥0.14/百万 tokens（输入）+ ¥0.28/百万 tokens（输出）

#### 百度语音识别 API（推荐）

1. 访问 [百度智能云](https://cloud.baidu.com/product/speech)
2. 注册并实名认证
3. 创建语音识别应用
4. 获取 APP_ID、API_KEY、SECRET_KEY
5. 复制到 `.env` 文件

**费用**：免费 50,000 次/天

详细步骤见：[docs/BAIDU_VOICE_SETUP.md](docs/BAIDU_VOICE_SETUP.md)

### 配置文件说明

#### `.env` - 环境变量配置

```env
# 数据库配置
MYSQL_HOST=localhost          # 数据库主机
MYSQL_PORT=3306               # 数据库端口
MYSQL_USER=root               # 数据库用户
MYSQL_PASSWORD=password       # 数据库密码
MYSQL_DATABASE=mm             # 数据库名

# DeepSeek API
DEEPSEEK_API_KEY=sk-xxx       # DeepSeek API 密钥

# 百度语音 API
BAIDU_APP_ID=xxx              # 百度 APP ID
BAIDU_API_KEY=xxx             # 百度 API Key
BAIDU_SECRET_KEY=xxx          # 百度 Secret Key

# Flask 配置
FLASK_SECRET_KEY=xxx          # Flask 密钥
DEBUG=False                   # 调试模式

# 系统配置
LOG_LEVEL=INFO                # 日志级别
TIMEZONE=Asia/Shanghai        # 时区
```

#### `config.py` - 全局配置

包含所有模块的配置参数，如传感器引脚、I2C 地址、AI 参数等。

---

## 📖 使用指南

### 镜面 UI 使用

#### 界面布局

```
┌─────────────────────────────────────────────────────┐
│                  智能健康魔镜                         │
├──────────────────────┬──────────────────────────────┤
│                      │  📊 体温: 36.5°C              │
│                      │  🌡️ 环境: 25.0°C  💧 60%     │
│   📹 实时视频         │  💡 光照: 350 lux            │
│   (Pygame 渲染)      │  😊 情绪: 开心                │
│                      │  ✨ 皮肤: 85分 (优秀)         │
│                      │                              │
│   😊 当前情绪: 开心   │                              │
├──────────────────────┴──────────────────────────────┤
│  💡 健康建议: 您的体温正常，建议多喝水保持水分...     │
└─────────────────────────────────────────────────────┘
```

#### 操作说明

- **自动唤醒**：接近镜子，PIR 传感器自动唤醒屏幕
- **语音交互**：说出唤醒词"你好魔镜"，然后说出命令
  - "拍照" - 拍摄照片
  - "我的体温" - 查询当前体温
  - "健康建议" - 获取 AI 健康建议
  - "现在几点" - 查询时间
  - "今天天气" - 查询天气
  - 其他问题 - 直接与 AI 对话
- **退出程序**：按 `Ctrl+C` 或关闭窗口

### Web 界面使用

#### 访问地址

- 本机：http://localhost:5000
- 局域网：http://树莓派IP:5000

#### 功能页面

1. **仪表盘** (`/`)
   - 实时传感器数据
   - 健康状态分析
   - 图表可视化

2. **系统控制** (`/control`)
   - 屏幕开关
   - 亮度调节
   - 自动化设置

3. **照片管理** (`/photos`)
   - 照片浏览
   - 下载/删除
   - 情绪统计

4. **API 测试** (`/api/docs`)
   - 接口文档
   - 在线测试

---

## 🔌 API 文档

### RESTful API 端点

#### 传感器数据

```http
GET /api/sensors/current
```

返回当前所有传感器数据。

**响应示例**：
```json
{
  "success": true,
  "timestamp": "2025-01-29T10:30:00",
  "data": {
    "temperature": 25.5,
    "humidity": 60.0,
    "body_temp": 36.5,
    "light": 350,
    "motion": false,
    "emotion": "happy",
    "skin_score": 85
  }
}
```

#### 健康分析

```http
POST /api/health/analyze
```

执行综合健康分析。

**响应示例**：
```json
{
  "success": true,
  "score": 85,
  "level": "良好",
  "alerts": [],
  "suggestions": [
    "体温正常，建议多喝水",
    "情绪良好，保持心情愉快"
  ]
}
```

#### 语音识别

```http
POST /api/voice/recognize
Content-Type: multipart/form-data

audio: [音频文件]
```

上传音频文件进行语音识别。

**响应示例**：
```json
{
  "success": true,
  "text": "你好魔镜",
  "method": "baidu"
}
```

#### 完整 API 列表

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/sensors/current` | 获取当前传感器数据 |
| GET | `/api/sensors/history` | 获取历史数据 |
| POST | `/api/health/analyze` | 健康分析 |
| GET | `/api/health/history` | 健康记录历史 |
| POST | `/api/voice/recognize` | 语音识别 |
| POST | `/api/voice/speak` | 文字转语音 |
| POST | `/api/photos/capture` | 拍照 |
| GET | `/api/photos/list` | 照片列表 |
| GET | `/api/photos/<id>` | 获取照片 |
| DELETE | `/api/photos/<id>` | 删除照片 |
| GET | `/api/control/screen` | 屏幕状态 |
| POST | `/api/control/screen` | 控制屏幕 |
| GET | `/api/control/brightness` | 亮度状态 |
| POST | `/api/control/brightness` | 设置亮度 |
| GET | `/api/system/status` | 系统状态 |

详细 API 文档见：[docs/API_REFERENCE.md](docs/API_REFERENCE.md)

---

## 👨‍💻 开发指南

### 开发环境搭建

#### Windows 开发环境

```bash
# 1. 安装 Python 3.8+
# 从 python.org 下载安装

# 2. 克隆项目
git clone https://github.com/yourusername/smart-mirror.git
cd smart-mirror/magicmirror

# 3. 创建虚拟环境
python -m venv venv
venv\Scripts\activate

# 4. 安装依赖
pip install -r requirements.txt

# 5. 配置 .env
copy .env.example .env
# 编辑 .env 填入 API 密钥

# 6. 运行测试
python test_sensors_demo.py
python test_ui_demo.py
```

#### 树莓派部署

```bash
# 1. 更新系统
sudo apt update && sudo apt upgrade -y

# 2. 安装依赖
sudo apt install -y python3-pip python3-venv
sudo apt install -y python3-opencv
sudo apt install -y portaudio19-dev python3-pyaudio
sudo apt install -y libatlas-base-dev

# 3. 克隆项目
git clone https://github.com/yourusername/smart-mirror.git
cd smart-mirror/magicmirror

# 4. 创建虚拟环境
python3 -m venv venv
source venv/bin/activate

# 5. 安装 Python 依赖
pip install -r requirements.txt

# 6. 启用 I2C 和 Camera
sudo raspi-config
# Interface Options → I2C → Enable
# Interface Options → Camera → Enable

# 7. 配置 .env
cp .env.example .env
nano .env  # 填入配置

# 8. 启动系统
python main.py --fullscreen
```

### 项目结构

```
magicmirror/
├── main.py                 # 主程序入口
├── config.py               # 全局配置
├── requirements.txt        # Python 依赖
├── .env                    # 环境变量（不提交）
├── .env.example            # 环境变量示例
│
├── sensors/                # 传感器驱动层
│   ├── sensor_manager.py   # 传感器管理器
│   ├── camera.py           # 摄像头
│   ├── dht22.py            # 温湿度传感器
│   ├── mlx90614.py         # 体温传感器
│   ├── pir_sensor.py       # 人体传感器
│   ├── bh1750.py           # 光照传感器
│   ├── microphone.py       # 麦克风
│   └── speaker.py          # 扬声器
│
├── ai/                     # AI 模块层
│   ├── emotion_recognition.py  # 情绪识别
│   ├── skin_analysis.py        # 皮肤分析
│   ├── voice_recognition.py    # 语音识别
│   └── llm_chat.py             # LLM 对话
│
├── services/               # 业务服务层
│   ├── health_analyzer.py      # 健康分析
│   ├── voice_assistant.py      # 语音助手
│   ├── photo_manager.py        # 照片管理
│   └── smart_control.py        # 智能控制
│
├── ui/                     # 用户界面层
│   ├── mirror_ui.py        # 镜面 UI
│   └── components.py       # UI 组件
│
├── web/                    # Web 服务层
│   ├── app.py              # Flask 应用
│   ├── templates/          # HTML 模板
│   │   └── dashboard.html
│   └── static/             # 静态资源
│       ├── css/
│       └── js/
│
├── utils/                  # 工具模块
│   ├── logger.py           # 日志工具
│   └── database.py         # 数据库工具
│
├── database/               # 数据库
│   ├── schema.sql          # 数据库结构
│   └── seed.sql            # 测试数据
│
├── data/                   # 数据目录
│   ├── photos/             # 照片存储
│   ├── logs/               # 日志文件
│   └── models/             # AI 模型
│
├── tests/                  # 测试文件
│   ├── test_sensors_demo.py
│   └── test_ui_demo.py
│
└── docs/                   # 文档
    ├── API_REFERENCE.md
    ├── BAIDU_VOICE_SETUP.md
    ├── VOICE_SOLUTION.md
    └── PROJECT_COMPLETE.md
```

### 添加新传感器

1. 在 `sensors/` 目录创建传感器类
2. 实现 `read()` 方法
3. 在 `sensor_manager.py` 中注册
4. 更新 `config.py` 配置

示例：

```python
# sensors/new_sensor.py
class NewSensor:
    def __init__(self, config):
        self.config = config

    def initialize(self):
        # 初始化代码
        pass

    def read(self):
        # 读取数据
        return {"value": 123}

    def cleanup(self):
        # 清理资源
        pass
```

### 添加新 AI 功能

1. 在 `ai/` 目录创建 AI 模块
2. 实现分析方法
3. 在 `services/` 中集成
4. 更新 UI 显示

---

## ❓ 常见问题

### 安装问题

**Q: pip install 失败，提示 "error: Microsoft Visual C++ 14.0 is required"**

A: Windows 需要安装 Visual C++ Build Tools：
- 下载：https://visualstudio.microsoft.com/visual-cpp-build-tools/
- 安装时选择 "C++ build tools"

**Q: 树莓派上安装 OpenCV 很慢**

A: 使用系统包管理器安装：
```bash
sudo apt install python3-opencv
# 然后从 requirements.txt 中移除 opencv-contrib-python
```

**Q: PyAudio 安装失败**

A:
- Windows: 下载 wheel 文件手动安装
  ```bash
  pip install pipwin
  pipwin install pyaudio
  ```
- Linux: 先安装依赖
  ```bash
  sudo apt install portaudio19-dev python3-pyaudio
  ```

### 运行问题

**Q: 启动时报错 "No module named 'XXX'"**

A: 确保已激活虚拟环境并安装所有依赖：
```bash
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows
pip install -r requirements.txt
```

**Q: 摄像头打不开**

A:
1. 检查摄像头是否被其他程序占用
2. Windows: 检查隐私设置是否允许摄像头访问
3. Linux: 检查用户权限 `sudo usermod -a -G video $USER`

**Q: 树莓派上 I2C 传感器读取失败**

A:
1. 启用 I2C: `sudo raspi-config` → Interface Options → I2C
2. 检查连线是否正确
3. 安装 i2c-tools 测试: `sudo apt install i2c-tools && i2cdetect -y 1`

**Q: 语音识别不工作**

A:
1. 检查 API 密钥是否正确配置
2. 查看日志确认使用的是哪个识别引擎
3. 测试网络连接（百度/Google API 需要联网）
4. 最后会降级到离线 Sphinx

### 配置问题

**Q: DeepSeek API 返回错误**

A:
1. 检查 API Key 是否正确
2. 确认账户有余额
3. 检查网络连接
4. 查看日志获取详细错误信息

**Q: 如何修改默认端口**

A: 编辑 `config.py`:
```python
WEB_CONFIG = {
    'HOST': '0.0.0.0',
    'PORT': 8080,  # 修改为其他端口
    'DEBUG': False
}
```

**Q: 数据库连接失败**

A:
1. 确认 MySQL 服务已启动
2. 检查 `.env` 中的数据库配置
3. 确认数据库已创建: `CREATE DATABASE mm;`
4. 测试连接: `mysql -u root -p mm`

### 性能问题

**Q: UI 卡顿、帧率低**

A:
1. 降低摄像头分辨率（config.py 中修改）
2. 减少 AI 分析频率
3. 树莓派建议超频或使用 Pi 4

**Q: 树莓派运行发热**

A:
1. 安装散热片和风扇
2. 降低 CPU 频率
3. 减少同时运行的模块

---

## 💰 成本分析

### 硬件成本（一次性）

| 项目 | 费用 |
|------|------|
| 树莓派 4B (4GB) | ¥400 |
| 传感器套件 (7个) | ¥113 |
| USB 摄像头 | ¥50 |
| USB 麦克风 + 扬声器 | ¥50 |
| 显示器 (15寸) | ¥400 |
| 单向镜 | ¥150 |
| 其他配件 | ¥100 |
| **总计** | **¥1,263** |

### API 成本（年运营）

#### DeepSeek API

假设每天使用 10 次，每次对话 1000 tokens：

- 每日使用：10次 × 1000 tokens = 10,000 tokens
- 每月使用：10,000 × 30 = 300,000 tokens = 0.3M tokens
- 每年使用：0.3M × 12 = 3.6M tokens

**费用**：
- 输入：3.6M × ¥0.14 = ¥0.50
- 输出：3.6M × ¥0.28 = ¥1.01
- **年成本：约 ¥1.51**

#### 百度语音识别

- 免费额度：50,000 次/天
- 假设每天使用 10 次
- **年成本：¥0**（远低于免费额度）

#### Google 语音识别

- 免费使用（备用方案）
- **年成本：¥0**

### 总运营成本

**年运营成本：约 ¥1.51**（几乎免费！）

### 成本对比（vs 竞品）

| 方案 | 硬件成本 | 年运营成本 | 总计（3年） |
|------|----------|------------|-------------|
| **本项目** | ¥1,263 | ¥1.51/年 | ¥1,268 |
| 某米智能镜 | ¥2,999 | ¥0 | ¥2,999 |
| 某讯魔镜 Pro | ¥4,999 | ¥199/年 | ¥5,596 |
| 某为智慧屏 | ¥3,499 | ¥99/年 | ¥3,796 |

**性价比**：本项目 3 年总成本仅为商业产品的 1/3 - 1/4！

---

## 📊 技术栈

### 硬件

- **主控**: Raspberry Pi 4B
- **传感器**: DHT22, MLX90614, PIR, BH1750
- **输入**: USB Camera, USB Microphone
- **输出**: HDMI Display, USB Speaker

### 软件框架

- **语言**: Python 3.8+
- **UI 框架**: Tkinter + Pygame
- **Web 框架**: Flask + Bootstrap 5
- **数据库**: MySQL 5.7+
- **AI/ML**: OpenCV, NumPy, scikit-learn

### 第三方服务

- **LLM**: DeepSeek API
- **语音识别**: Baidu Speech API, Google Speech Recognition
- **数据可视化**: ECharts

### Python 核心库

```
opencv-contrib-python  # 计算机视觉
pygame                 # 游戏引擎（用于高性能渲染）
Flask                  # Web 框架
pymysql                # MySQL 驱动
SpeechRecognition      # 语音识别
pyttsx3                # 文字转语音
requests               # HTTP 客户端
python-dotenv          # 环境变量管理
RPi.GPIO               # 树莓派 GPIO（仅树莓派）
Adafruit-DHT           # DHT22 驱动（仅树莓派）
smbus2                 # I2C 通信
```

---

## 🤝 贡献指南

欢迎贡献代码、报告问题或提出建议！

### 贡献流程

1. Fork 本项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

### 代码规范

- 遵循 PEP 8 风格指南
- 添加必要的注释和文档字符串
- 编写单元测试
- 更新相关文档

### 报告问题

提交 Issue 时请包含：
- 问题描述
- 复现步骤
- 预期行为 vs 实际行为
- 环境信息（OS, Python 版本等）
- 日志输出

---

## 📝 更新日志

### v1.0.0 (2025-01-29)

**首次发布**

- ✅ 完整的 7 种传感器驱动
- ✅ 4 种 AI 算法（情绪识别、皮肤分析、语音识别、LLM 对话）
- ✅ 镜面 UI（Tkinter + Pygame）
- ✅ Web 管理界面（Flask + Bootstrap 5）
- ✅ 15 个 RESTful API 端点
- ✅ MySQL 数据库集成
- ✅ 跨平台支持（Windows + Raspberry Pi）
- ✅ 完整文档和示例

**成本优化**

- 使用 DeepSeek API（¥0.14/M tokens vs Claude ¥3/M）
- 使用百度语音识别（免费 5万次/天 vs 火山引擎 ¥2.2/小时）
- 年运营成本从 ¥600+ 降至 ¥1.51

---

## 📄 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件。

---

## 👥 作者

- **项目作者**: Your Name
- **Email**: your.email@example.com
- **GitHub**: [@yourusername](https://github.com/yourusername)

---

## 🙏 致谢

- 感谢 [OpenCV](https://opencv.org/) 提供强大的计算机视觉库
- 感谢 [DeepSeek](https://www.deepseek.com/) 提供高性价比的 LLM API
- 感谢 [百度智能云](https://cloud.baidu.com/) 提供免费语音识别服务
- 感谢 Raspberry Pi 基金会提供优秀的硬件平台
- 感谢所有开源项目的贡献者

---

## 📞 联系方式

如有问题或建议，欢迎通过以下方式联系：

- 📧 Email: your.email@example.com
- 💬 GitHub Issues: [提交问题](https://github.com/yourusername/smart-mirror/issues)
- 📝 GitHub Discussions: [参与讨论](https://github.com/yourusername/smart-mirror/discussions)
- 🐦 Twitter: [@yourusername](https://twitter.com/yourusername)

---

## 🌟 Star History

如果这个项目对你有帮助，请给个 ⭐️ Star 支持一下！

[![Star History Chart](https://api.star-history.com/svg?repos=yourusername/smart-mirror&type=Date)](https://star-history.com/#yourusername/smart-mirror&Date)

---

<div align="center">

**Made with ❤️ by [Your Name]**

[⬆ 回到顶部](#智能健康魔镜系统-smart-health-magic-mirror)

</div>
