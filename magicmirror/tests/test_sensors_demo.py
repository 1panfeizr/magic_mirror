"""
传感器测试演示脚本
用于在Windows上测试传感器驱动的模拟模式
"""
import sys
import time
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from sensors import SensorManager
from config import GPIO_CONFIG, I2C_CONFIG, USB_CONFIG
from utils import setup_logger

# 设置日志
logger = setup_logger('test', Path('data/logs'), 'DEBUG')


def test_sensor_manager():
    """测试传感器管理器"""
    print("=" * 60)
    print("智能健康魔镜系统 - 传感器测试")
    print("=" * 60)

    # 初始化传感器管理器
    print("\n[1] 初始化传感器管理器...")
    manager = SensorManager({
        'GPIO_CONFIG': GPIO_CONFIG,
        'I2C_CONFIG': I2C_CONFIG,
        'USB_CONFIG': USB_CONFIG
    })

    # 初始化所有传感器
    print("\n[2] 初始化所有传感器...")
    success = manager.initialize_all()
    print(f"   初始化结果: {'成功' if success else '部分失败'}")

    # 显示可用传感器
    print("\n[3] 检测可用传感器...")
    available = manager.get_all_available_sensors()
    print(f"   可用传感器: {', '.join(available)}")

    # 读取传感器数据
    print("\n[4] 读取传感器数据...")
    data = manager.read_all_sensors()

    print(f"\n📊 传感器数据:")
    print(f"   ├─ 环境温度: {data.get('temperature')}°C")
    print(f"   ├─ 环境湿度: {data.get('humidity')}%")
    print(f"   ├─ 体温: {data.get('body_temp')}°C")
    print(f"   ├─ 光照强度: {data.get('light_level')} lux")
    print(f"   ├─ 人体检测: {'是' if data.get('motion_detected') else '否'}")
    print(f"   └─ 摄像头: {'已采集' if data.get('camera_frame') is not None else '未采集'}")

    # 测试摄像头
    if manager.camera:
        print("\n[5] 测试摄像头功能...")
        ret, frame = manager.get_camera_frame()
        if ret:
            print(f"   摄像头帧: {frame.shape if frame is not None else None}")

            # 尝试拍照
            photo_path = Path('data/photos/test_photo.jpg')
            photo_path.parent.mkdir(parents=True, exist_ok=True)
            if manager.capture_photo(str(photo_path)):
                print(f"   测试照片已保存: {photo_path}")

    # 测试语音播报
    if manager.speaker:
        print("\n[6] 测试语音播报...")
        test_text = "智能魔镜传感器测试完成"
        print(f"   播报文本: {test_text}")
        manager.speak(test_text, block=False)

    # 获取传感器状态
    print("\n[7] 传感器详细状态:")
    status = manager.get_sensor_status()

    for sensor_name, sensor_status in status.items():
        if sensor_status:
            print(f"\n   {sensor_name.upper()}:")
            mode = sensor_status.get('mode', 'unknown')
            available = sensor_status.get('available', False)
            print(f"      运行模式: {mode}")
            print(f"      是否可用: {available}")

    # 清理资源
    print("\n[8] 清理传感器资源...")
    manager.cleanup()

    print("\n" + "=" * 60)
    print("测试完成！")
    print("=" * 60)


def test_individual_sensors():
    """测试单个传感器"""
    from sensors import (
        Camera, DHT11Sensor, MLX90614Sensor,
        PIRSensor, BH1750Sensor, Speaker, CZN15ESoundSensor
    )

    print("\n\n" + "=" * 60)
    print("单个传感器测试")
    print("=" * 60)

    # 测试温湿度传感器
    print("\n[温湿度传感器 DHT11]")
    dht = DHT11Sensor(pin=4)
    humidity, temperature = dht.read()
    print(f"  温度: {temperature}°C")
    print(f"  湿度: {humidity}%")

    # 测试红外测温
    print("\n[红外测温传感器 MLX90614]")
    mlx = MLX90614Sensor()
    body_temp = mlx.read_object_temperature()
    ambient_temp = mlx.read_ambient_temperature()
    print(f"  物体温度: {body_temp}°C")
    print(f"  环境温度: {ambient_temp}°C")
    print(f"  体温状态: {mlx.get_status().get('body_temp_status', 'N/A')}")

    # 测试人体检测
    print("\n[人体红外传感器 PIR]")
    pir = PIRSensor(pin=17)
    motion = pir.read()
    print(f"  检测到人体: {motion}")
    print(f"  空闲时间: {pir.get_idle_time():.1f}秒")

    # 测试光照传感器
    print("\n[光照传感器 BH1750]")
    bh = BH1750Sensor()
    light = bh.read()
    brightness = bh.get_recommended_brightness()
    print(f"  光照强度: {light} lux")
    print(f"  推荐亮度: {brightness}%")
    print(f"  光照条件: {bh.get_status().get('light_condition', 'N/A')}")

    # 测试TTS
    print("\n[扬声器 TTS]")
    speaker = Speaker()
    voices = speaker.get_voices()
    print(f"  可用语音数: {len(voices)}")
    if voices:
        print(f"  当前语音: {voices[0].get('name', 'Unknown')}")


if __name__ == '__main__':
    try:
        # 测试传感器管理器
        test_sensor_manager()

        # 等待一秒
        time.sleep(1)

        # 测试单个传感器
        test_individual_sensors()

    except KeyboardInterrupt:
        print("\n\n测试被用户中断")
    except Exception as e:
        print(f"\n\n测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
