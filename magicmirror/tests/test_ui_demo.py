"""
UI界面测试脚本
测试智能魔镜主界面的显示和交互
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

logger = logging.getLogger('test_ui')


def test_ui_with_all_modules():
    """测试完整UI（集成所有模块）"""
    print("\n" + "="*60)
    print("智能魔镜UI完整测试")
    print("="*60)

    sensor_manager = None

    try:
        # 初始化传感器管理器
        print("\n1. 初始化传感器管理器...")

        # 构建配置字典
        sensor_config = {
            'GPIO_CONFIG': GPIO_CONFIG,
            'I2C_CONFIG': I2C_CONFIG,
            'USB_CONFIG': USB_CONFIG
        }

        sensor_manager = SensorManager(config=sensor_config)

        # 初始化所有传感器
        print("   初始化所有传感器...")
        init_success = sensor_manager.initialize_all()

        if not init_success:
            print("   ⚠️  部分传感器初始化失败，但会继续运行（使用模拟数据）")

        # 初始化AI模块
        print("\n2. 初始化AI模块...")
        emotion_recognizer = EmotionRecognizer()
        skin_analyzer = SkinAnalyzer()

        # 初始化LLM（如果有API密钥）
        llm_chat = None
        if AI_CONFIG.get('DEEPSEEK_API_KEY'):
            print("   初始化DeepSeek LLM...")
            llm_chat = LLMChat(
                api_key=AI_CONFIG['DEEPSEEK_API_KEY'],
                base_url=AI_CONFIG['DEEPSEEK_BASE_URL'],
                model=AI_CONFIG['DEEPSEEK_MODEL']
            )
        else:
            print("   ⚠️  未配置DeepSeek API密钥，健康建议将使用规则引擎")

        # 创建并启动UI
        print("\n3. 启动镜面UI...")
        print("   提示：")
        print("   - 按ESC键退出全屏模式")
        print("   - 关闭窗口或按Ctrl+C停止程序")
        print("   - UI将实时显示摄像头画面、传感器数据和AI分析结果")
        print("\n" + "="*60 + "\n")

        ui = MirrorUI(
            sensor_manager=sensor_manager,
            emotion_recognizer=emotion_recognizer,
            skin_analyzer=skin_analyzer,
            llm_chat=llm_chat,
            fullscreen=False  # 开发模式，使用窗口模式
        )

        # 启动UI（阻塞调用）
        ui.start()

    except KeyboardInterrupt:
        print("\n收到中断信号，正在退出...")
    except Exception as e:
        logger.error(f"UI测试失败: {e}", exc_info=True)
    finally:
        # 清理资源
        print("\n清理资源...")
        if sensor_manager:
            sensor_manager.cleanup()
        print("测试结束")


def test_ui_minimal():
    """测试最小化UI（不集成传感器和AI）"""
    print("\n" + "="*60)
    print("智能魔镜UI最小化测试")
    print("="*60)

    try:
        print("\n启动UI（无传感器、无AI模块）...")
        print("提示：")
        print("- 按ESC键退出全屏模式")
        print("- 按Ctrl+C停止程序")
        print("- 数据显示将保持默认值 '--'")
        print("\n" + "="*60 + "\n")

        ui = MirrorUI(
            sensor_manager=None,
            emotion_recognizer=None,
            skin_analyzer=None,
            llm_chat=None,
            fullscreen=False
        )

        ui.start()

    except KeyboardInterrupt:
        print("\n收到中断信号，正在退出...")
    except Exception as e:
        logger.error(f"UI测试失败: {e}", exc_info=True)
    finally:
        print("测试结束")


def test_ui_components():
    """测试UI组件（独立测试各个组件）"""
    import tkinter as tk
    from smart_mirror.ui.components import DataCard, EmotionIndicator, SuggestionBar

    print("\n" + "="*60)
    print("UI组件独立测试")
    print("="*60)

    root = tk.Tk()
    root.title("组件测试")
    root.geometry('800x600')
    root.configure(bg='#000000')

    # 测试DataCard
    print("\n测试DataCard组件...")
    card1 = DataCard(root, title="体温", value="36.5", unit="°C", text_color='#FF6B6B')
    card1.pack(pady=10)

    card2 = DataCard(root, title="环境温度", value="24.0", unit="°C", text_color='#4ECDC4')
    card2.pack(pady=10)

    # 测试EmotionIndicator
    print("测试EmotionIndicator组件...")
    emotion = EmotionIndicator(root, bg_color='#000000')
    emotion.pack(pady=20)
    emotion.update('happy')

    # 测试SuggestionBar
    print("测试SuggestionBar组件...")
    suggestion = SuggestionBar(root, text="今日建议：保持良好作息，多喝水")
    suggestion.pack(pady=10, fill=tk.X)

    print("\n组件测试窗口已打开")
    print("关闭窗口以结束测试")
    root.mainloop()


def main():
    """主函数"""
    print("\n智能魔镜UI测试工具")
    print("="*60)
    print("选择测试模式：")
    print("1. 完整UI测试（集成传感器和AI模块）")
    print("2. 最小化UI测试（无传感器、无AI）")
    print("3. UI组件独立测试")
    print("="*60)

    choice = input("\n请输入选项 (1/2/3): ").strip()

    if choice == '1':
        test_ui_with_all_modules()
    elif choice == '2':
        test_ui_minimal()
    elif choice == '3':
        test_ui_components()
    else:
        print("无效选项，退出")


if __name__ == '__main__':
    main()
