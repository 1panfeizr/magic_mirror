"""
UI快速测试脚本 - 直接运行完整UI测试
"""
import sys
import os
import logging

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from smart_mirror.sensors.sensor_manager import SensorManager
from smart_mirror.ai.emotion_recognition import EmotionRecognizer
from smart_mirror.ai.skin_analysis import SkinAnalyzer
from smart_mirror.ai.llm_chat import LLMChat
from smart_mirror.ui.mirror_ui import MirrorUI
from smart_mirror.config import AI_CONFIG, GPIO_CONFIG, I2C_CONFIG, USB_CONFIG

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger('test_ui_quick')


def main():
    """快速测试完整UI"""
    print("\n" + "="*60)
    print("智能魔镜UI快速测试（完整模式）")
    print("="*60)

    sensor_manager = None

    try:
        # 1. 初始化传感器管理器
        print("\n[1/3] 初始化传感器管理器...")

        sensor_config = {
            'GPIO_CONFIG': GPIO_CONFIG,
            'I2C_CONFIG': I2C_CONFIG,
            'USB_CONFIG': USB_CONFIG
        }

        sensor_manager = SensorManager(config=sensor_config)
        init_success = sensor_manager.initialize_all()

        if not init_success:
            print("      ⚠️  部分传感器初始化失败，将使用模拟数据")

        # 2. 初始化AI模块
        print("\n[2/3] 初始化AI模块...")
        emotion_recognizer = EmotionRecognizer()
        skin_analyzer = SkinAnalyzer()

        llm_chat = None
        if AI_CONFIG.get('DEEPSEEK_API_KEY'):
            print("      - DeepSeek LLM已配置")
            llm_chat = LLMChat(
                api_key=AI_CONFIG['DEEPSEEK_API_KEY'],
                base_url=AI_CONFIG['DEEPSEEK_BASE_URL'],
                model=AI_CONFIG['DEEPSEEK_MODEL']
            )
        else:
            print("      ⚠️  未配置DeepSeek API密钥，将使用规则引擎")

        # 3. 启动镜面UI
        print("\n[3/3] 启动镜面UI...")
        print("\n" + "-"*60)
        print("💡 使用提示：")
        print("   - 按 ESC 键退出全屏模式")
        print("   - 关闭窗口或按 Ctrl+C 停止程序")
        print("   - UI将实时显示摄像头画面和传感器数据")
        print("-"*60 + "\n")

        ui = MirrorUI(
            sensor_manager=sensor_manager,
            emotion_recognizer=emotion_recognizer,
            skin_analyzer=skin_analyzer,
            llm_chat=llm_chat,
            fullscreen=False  # 开发模式：窗口模式
        )

        # 启动UI（阻塞调用）
        ui.start()

    except KeyboardInterrupt:
        print("\n\n✓ 收到中断信号，正在退出...")
    except Exception as e:
        logger.error(f"\n✗ UI测试失败: {e}", exc_info=True)
    finally:
        # 清理资源
        print("\n清理资源...")
        if sensor_manager:
            sensor_manager.cleanup()
        print("✓ 测试结束\n")


if __name__ == '__main__':
    main()
