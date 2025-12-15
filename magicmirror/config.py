"""
智能健康魔镜系统 - 全局配置文件
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# 项目根目录
BASE_DIR = Path(__file__).parent.absolute()

# 加载 .env 文件
env_path = BASE_DIR / '.env'
if env_path.exists():
    load_dotenv(dotenv_path=env_path)
DATA_DIR = BASE_DIR / 'data'
PHOTOS_DIR = DATA_DIR / 'photos'
MODELS_DIR = DATA_DIR / 'models'
LOGS_DIR = DATA_DIR / 'logs'

# 确保目录存在
for directory in [DATA_DIR, PHOTOS_DIR, MODELS_DIR, LOGS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# ============ 阿里云OSS对象存储配置 ============
OSS_CONFIG = {

}

# ============ GPIO引脚配置 ============
GPIO_CONFIG = {
    'PIR_SENSOR_PIN': 17,       # 人体红外传感器
    'DHT11_DATA_PIN': 4,        # DHT11温湿度数据线
}

# ============ I2C设备地址 ============
I2C_CONFIG = {
    'MLX90614_ADDR': 0x5A,      # 红外测温传感器
    'BH1750_ADDR': 0x23,        # 光照传感器
}

# ============ USB设备配置 ============
USB_CONFIG = {
    'CAMERA_DEVICE': 0,          # /dev/video0
    'CAMERA_WIDTH': 640,
    'CAMERA_HEIGHT': 480,
    'CAMERA_FPS': 30,
    'MICROPHONE_INDEX': None,    # 默认麦克风
    'SPEAKER_INDEX': None,       # 默认扬声器
}

# ============ UI配置 ============
# 配色方案
COLORS = {
    'background': '#000000',      # 黑色背景（镜面效果）
    'text_primary': '#FFFFFF',    # 白色主文字
    'text_secondary': '#999999',  # 灰色次要文字
    'temp_normal': '#FF6B6B',     # 体温正常（红色）
    'temp_high': '#FF4444',       # 体温偏高（深红）
    'temp_low': '#87CEEB',        # 体温偏低（蓝色）
    'humidity': '#4ECDC4',        # 湿度（青色）
    'emotion_happy': '#90EE90',   # 愉快（绿色）
    'emotion_sad': '#6495ED',     # 低落（蓝色）
    'skin_excellent': '#FFD93D',  # 皮肤优秀（金色）
    'suggestion': '#FFA500'       # 建议提示（橙色）
}

# 字体规范
FONTS = {
    'time': ('Arial', 72, 'bold'),         # 时间
    'data_large': ('Arial', 96, 'bold'),   # 体温等大数据
    'data_medium': ('Arial', 48),          # 次要数据
    'text_small': ('Arial', 32),           # 提示文字
    'label': ('Arial', 28)                 # 标签文字
}

# ============ Web服务配置 ============
WEB_CONFIG = {
    'HOST': '0.0.0.0',
    'PORT': 5000,
    'DEBUG': os.getenv('DEBUG', 'False').lower() == 'true',
    'SECRET_KEY': os.getenv('FLASK_SECRET_KEY', 'smart-mirror-secret-key-2025'),
}

# ============ AI配置 ============
AI_CONFIG = {
    # DeepSeek API (兼容OpenAI接口)
    'DEEPSEEK_API_KEY': os.getenv('DEEPSEEK_API_KEY', ''),
    'DEEPSEEK_BASE_URL': 'https://api.deepseek.com',
    'DEEPSEEK_MODEL': 'deepseek-chat',
    'LLM_MAX_TOKENS': 200,

    # 百度语音API（免费5万次/天，推荐）
    'BAIDU_APP_ID': os.getenv('BAIDU_APP_ID', ''),
    'BAIDU_API_KEY': os.getenv('BAIDU_API_KEY', ''),
    'BAIDU_SECRET_KEY': os.getenv('BAIDU_SECRET_KEY', ''),

    # 百度天气API
    'BAIDU_WEATHER_API_KEY': os.getenv('BAIDU_WEATHER_API_KEY', 'myqN8tBLXtNFokV83utBi1bJz1w4F7pF'),
    'WEATHER_CITY': os.getenv('WEATHER_CITY', '青岛'),
    'WEATHER_CACHE_DURATION': 300,  # 天气缓存时间（秒），5分钟

    # 情绪识别模型路径
    'FACE_CASCADE_PATH': str(MODELS_DIR / 'haarcascade_frontalface_default.xml'),

    # AI推理参数
    'EMOTION_DETECT_INTERVAL': 3,  # 每3秒进行一次情绪分析
    'AI_FRAME_WIDTH': 320,         # AI处理时的图像宽度
    'AI_FRAME_HEIGHT': 240,        # AI处理时的图像高度
}

# ============ 传感器采集配置 ============
SENSOR_CONFIG = {
    'SENSOR_READ_INTERVAL': 5,      # 传感器读取间隔（秒）
    'DHT11_READ_INTERVAL': 2,       # DHT11最小读取间隔（秒）
    'DB_SAVE_INTERVAL': 30,         # 数据库保存间隔（秒）
    'TEMP_NORMAL_RANGE': (36.0, 37.5),  # 正常体温范围
    'ENV_TEMP_RANGE': (20.0, 26.0),     # 舒适环境温度
    'HUMIDITY_RANGE': (40.0, 70.0),     # 舒适湿度范围
}

# ============ 智能控制配置 ============
CONTROL_CONFIG = {
    'MOTION_TIMEOUT': 300,          # 无人体检测后熄屏时间（秒）
    'BRIGHTNESS_LEVELS': {
        'low': 30,       # 光照 < 50 lux
        'medium': 60,    # 光照 50-200 lux
        'high': 100,     # 光照 > 200 lux
    },
    'LIGHT_THRESHOLDS': {
        'low': 50,
        'high': 200,
    }
}

# ============ 日志配置 ============
LOGGING_CONFIG = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'standard': {
            'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        },
    },
    'handlers': {
        'file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': str(LOGS_DIR / 'mirror.log'),
            'maxBytes': 10485760,  # 10MB
            'backupCount': 5,
            'formatter': 'standard',
        },
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'standard',
        }
    },
    'loggers': {
        'mirror': {
            'handlers': ['file', 'console'],
            'level': os.getenv('LOG_LEVEL', 'INFO'),
            'propagate': False
        }
    }
}

# ============ 系统配置 ============
SYSTEM_CONFIG = {
    'TIMEZONE': 'Asia/Shanghai',
    'PHOTO_MAX_COUNT': 100,         # 最多保存照片数量
    'HISTORY_DAYS': 30,             # 历史数据保留天数
}
