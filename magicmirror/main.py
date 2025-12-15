"""
智能健康魔镜系统 - 主程序入口
整合所有模块，启动镜面UI和Web服务
"""
import sys
import threading
import time
import signal
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# 导入配置
from config import (
    LOGGING_CONFIG, GPIO_CONFIG, I2C_CONFIG, USB_CONFIG, AI_CONFIG, WEB_CONFIG, OSS_CONFIG
)

# 导入传感器模块
from sensors.sensor_manager import SensorManager

# 导入AI模块
from ai.emotion_recognition import EmotionRecognizer
from ai.voice_recognition import VoiceRecognizer
from ai.llm_chat import LLMChat

# UI模块已移除，将使用 PyQt 替代

# 导入服务模块
from services.health_analyzer import HealthAnalyzer
from services.voice_assistant import VoiceAssistant
from services.photo_manager import PhotoManager
from services.smart_control import SmartControl
from services.weather_service import WeatherService

# 导入Web模块
from web.app import create_app

# 导入工具
from utils.logger import setup_logger
from utils.oss_manager import OSSManager

# 设置日志
from config import LOGS_DIR
logger = setup_logger('mirror', log_dir=LOGS_DIR, level='INFO')


class SmartMirrorSystem:
    """智能魔镜系统主类"""

    def __init__(self, enable_web=True):
        """
        初始化智能魔镜系统

        Args:
            enable_web: 是否启用Web服务
        """
        self.enable_web = enable_web

        # 组件实例
        self.sensor_manager = None
        self.emotion_recognizer = None
        self.skin_analyzer = None
        self.voice_recognizer = None
        self.llm_chat = None
        self.health_analyzer = None
        self.voice_assistant = None
        self.photo_manager = None
        self.smart_control = None
        self.weather_service = None
        self.oss_manager = None
        self.web_app = None
        self.web_thread = None

        # 运行状态
        self.is_running = False

        logger.info("=" * 60)
        logger.info("智能健康魔镜系统初始化")
        logger.info("=" * 60)

    def initialize_all(self):
        """初始化所有模块"""
        try:
            # 1. 初始化OSS对象存储（可选）
            self._init_oss()

            # 2. 初始化天气服务
            self._init_weather()

            # 3. 初始化传感器
            self._init_sensors()

            # 4. 初始化AI模块
            self._init_ai_modules()

            # 5. 初始化服务层
            self._init_services()

            # 6. 初始化Web服务（如果启用）
            if self.enable_web:
                self._init_web()

            logger.info("所有模块初始化完成")
            return True

        except Exception as e:
            logger.error(f"模块初始化失败: {e}", exc_info=True)
            return False

    def _init_oss(self):
        """初始化OSS对象存储"""
        logger.info("初始化OSS对象存储...")
        try:
            self.oss_manager = OSSManager(OSS_CONFIG)
            logger.info("OSS对象存储初始化成功")
        except Exception as e:
            logger.warning(f"OSS初始化失败（可选功能）: {e}")
            self.oss_manager = None

    def _init_weather(self):
        """初始化天气服务"""
        logger.info("初始化百度天气服务...")
        try:
            api_key = AI_CONFIG.get('BAIDU_WEATHER_API_KEY', '')
            city = AI_CONFIG.get('WEATHER_CITY', '青岛')
            cache_duration = AI_CONFIG.get('WEATHER_CACHE_DURATION', 300)

            if api_key:
                self.weather_service = WeatherService(
                    api_key=api_key,
                    city=city,
                    cache_duration=cache_duration
                )
                logger.info(f"百度天气服务初始化成功 (城市: {city}, 缓存: {cache_duration}秒)")
            else:
                logger.warning("未配置百度天气API密钥，天气功能将不可用")
                self.weather_service = None
        except Exception as e:
            logger.warning(f"天气服务初始化失败（可选功能）: {e}")
            self.weather_service = None

    def _init_sensors(self):
        """初始化传感器"""
        logger.info("初始化传感器管理器...")

        sensor_config = {
            'GPIO_CONFIG': GPIO_CONFIG,
            'I2C_CONFIG': I2C_CONFIG,
            'USB_CONFIG': USB_CONFIG
        }

        self.sensor_manager = SensorManager(config=sensor_config, oss_manager=self.oss_manager)
        success = self.sensor_manager.initialize_all()

        if not success:
            logger.warning("部分传感器初始化失败")

        logger.info("传感器管理器初始化完成")

        # 启动传感器自动更新（定时读取并上传OSS）
        self.sensor_manager.start_auto_update()

    def _init_ai_modules(self):
        """初始化AI模块"""
        logger.info("初始化AI模块...")

        # 情绪识别 + 皮肤分析 (轻量级HSV分析,树莓派优化)
        self.emotion_recognizer = EmotionRecognizer(use_mediapipe=True)
        logger.info("- 情绪识别器初始化完成 (包含轻量级皮肤分析)")

        # 保持兼容性
        self.skin_analyzer = None  # 已集成到 EmotionRecognizer

        # 语音识别（优先百度，备选Google）
        voice_config = {
            'BAIDU_APP_ID': AI_CONFIG.get('BAIDU_APP_ID'),
            'BAIDU_API_KEY': AI_CONFIG.get('BAIDU_API_KEY'),
            'BAIDU_SECRET_KEY': AI_CONFIG.get('BAIDU_SECRET_KEY'),
        }
        self.voice_recognizer = VoiceRecognizer(voice_config=voice_config)
        logger.info("- 语音识别器初始化完成（百度 -> Google -> Sphinx）")

        # LLM对话
        if AI_CONFIG.get('DEEPSEEK_API_KEY'):
            self.llm_chat = LLMChat(
                api_key=AI_CONFIG['DEEPSEEK_API_KEY'],
                base_url=AI_CONFIG.get('DEEPSEEK_BASE_URL', 'https://api.deepseek.com'),
                model=AI_CONFIG.get('DEEPSEEK_MODEL', 'deepseek-chat')
            )
            logger.info("- LLM对话助手初始化完成")
        else:
            logger.warning("- 未配置DeepSeek API密钥，LLM功能将受限")

        logger.info("AI模块初始化完成")

    def _init_services(self):
        """初始化服务层"""
        logger.info("初始化服务层...")

        # 健康分析器
        self.health_analyzer = HealthAnalyzer(
            llm_chat=self.llm_chat
        )
        logger.info("- 健康分析器初始化完成")

        # 语音助手
        self.voice_assistant = VoiceAssistant(
            voice_recognizer=self.voice_recognizer,
            speaker=self.sensor_manager.speaker if self.sensor_manager else None,
            llm_chat=self.llm_chat,
            sensor_manager=self.sensor_manager
        )
        logger.info("- 语音助手初始化完成")

        # 照片管理器
        self.photo_manager = PhotoManager(
            camera=self.sensor_manager.camera if self.sensor_manager else None,
            emotion_recognizer=self.emotion_recognizer,
            oss_manager=self.oss_manager,
            storage_path='data/photos'
        )
        logger.info("- 照片管理器初始化完成")

        # 智能控制
        self.smart_control = SmartControl(
            pir_sensor=self.sensor_manager.pir if self.sensor_manager else None,
            light_sensor=self.sensor_manager.bh1750 if self.sensor_manager else None
        )
        logger.info("- 智能控制初始化完成")

        logger.info("服务层初始化完成")

    def _init_web(self):
        """初始化Web服务"""
        logger.info("初始化Web服务...")

        self.web_app = create_app(
            sensor_manager=self.sensor_manager,
            health_analyzer=self.health_analyzer,
            voice_assistant=self.voice_assistant,
            photo_manager=self.photo_manager,
            smart_control=self.smart_control,
            weather_service=self.weather_service,
            oss_manager=self.oss_manager
        )

        logger.info("Web服务初始化完成")

    def start(self):
        """启动系统"""
        if not self.initialize_all():
            logger.error("系统初始化失败，无法启动")
            return

        self.is_running = True

        # 启动智能控制
        if self.smart_control:
            self.smart_control.start()

        # 启动Web服务（后台线程）
        if self.enable_web and self.web_app:
            self._start_web_server()

        # 启动语音监听（可选，注释掉以避免麦克风占用）
        # if self.voice_assistant:
        #     self.voice_assistant.start_listening()

        # 系统启动（Web服务模式）
        logger.info("=" * 60)
        logger.info("智能魔镜系统启动完成（Web服务模式）")
        logger.info("=" * 60)
        if self.enable_web:
            logger.info(f"Web服务: http://localhost:{WEB_CONFIG.get('PORT', 5000)}")
        logger.info("PyQt UI 请单独启动")
        logger.info("按 Ctrl+C 退出系统")
        logger.info("=" * 60)

        # 保持运行
        try:
            while self.is_running:
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("收到中断信号")

        # 停止系统
        self.stop()

    def _start_web_server(self):
        """启动Web服务器（后台线程）"""
        def run_web():
            host = WEB_CONFIG.get('HOST', '0.0.0.0')
            port = WEB_CONFIG.get('PORT', 5000)
            debug = WEB_CONFIG.get('DEBUG', False)

            logger.info(f"Web服务器启动中: {host}:{port}")

            self.web_app.run(
                host=host,
                port=port,
                debug=debug,
                use_reloader=False,  # 禁用重载器，避免多进程问题
                threaded=True
            )

        self.web_thread = threading.Thread(target=run_web, daemon=True)
        self.web_thread.start()

        # 等待Web服务器启动
        time.sleep(2)

    def stop(self):
        """停止系统"""
        logger.info("正在停止系统...")

        self.is_running = False

        # 停止智能控制
        if self.smart_control:
            self.smart_control.stop()

        # 停止语音助手
        if self.voice_assistant:
            self.voice_assistant.stop_listening()

        # 清理传感器
        if self.sensor_manager:
            self.sensor_manager.cleanup()

        logger.info("系统已停止")

def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='智能健康魔镜系统（Web服务模式）')
    parser.add_argument('--no-web', action='store_true', help='禁用Web服务')

    args = parser.parse_args()

    # 创建系统实例
    system = SmartMirrorSystem(
        enable_web=not args.no_web
    )

    # 注册信号处理
    def signal_handler(sig, frame):
        logger.info("收到终止信号，正在退出...")
        system.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    if hasattr(signal, 'SIGTERM'):
        signal.signal(signal.SIGTERM, signal_handler)

    # 启动系统
    try:
        system.start()
    except Exception as e:
        logger.error(f"系统运行异常: {e}", exc_info=True)
        system.stop()
        sys.exit(1)

if __name__ == '__main__':
    main()
