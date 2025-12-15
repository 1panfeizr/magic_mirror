"""
传感器统一管理器
集中管理所有传感器的初始化、数据采集和状态监控
"""
import logging
import time
import platform
import threading
from datetime import datetime
from typing import Optional, Dict, Any
from threading import Lock

# USB摄像头驱动（使用OpenCV，兼容所有平台）
logger = logging.getLogger('mirror.sensors.manager')

from .camera import Camera
logger.info("使用OpenCV标准摄像头驱动 (USB摄像头)")

from .dht11 import DHT11Sensor
from .mlx90614 import MLX90614Sensor
from .pir_sensor import PIRSensor
from .bh1750 import BH1750Sensor
from .microphone import Microphone
from .speaker import Speaker


class SensorManager:
    """传感器统一管理器"""

    def __init__(self, config: dict, oss_manager=None):
        """
        初始化传感器管理器

        Args:
            config: 配置字典，包含GPIO_CONFIG, I2C_CONFIG, USB_CONFIG等
            oss_manager: OSS管理器实例（可选）
        """
        self.config = config
        self.oss_manager = oss_manager
        self.lock = Lock()

        # 传感器实例
        self.camera: Optional[Camera] = None
        self.dht11: Optional[DHT11Sensor] = None
        self.mlx90614: Optional[MLX90614Sensor] = None
        self.pir: Optional[PIRSensor] = None
        self.bh1750: Optional[BH1750Sensor] = None
        self.microphone: Optional[Microphone] = None
        self.speaker: Optional[Speaker] = None

        # 最新传感器数据缓存
        self.sensor_data: Dict[str, Any] = {}
        self.last_update_time = 0

        # 定时读取线程
        self.is_running = False
        self.update_thread: Optional[threading.Thread] = None
        self.update_interval = 1  # 每1秒读取一次传感器（DHT11有2秒缓存）

        logger.info("传感器管理器初始化中...")

    def initialize_all(self) -> bool:
        """
        初始化所有传感器

        Returns:
            bool: 是否全部初始化成功
        """
        success = True

        try:
            # 初始化摄像头（不立即打开，按需打开）
            logger.info("初始化摄像头（不打开，按需使用）...")
            usb_config = self.config.get('USB_CONFIG', {})
            self.camera = Camera(
                device_id=usb_config.get('CAMERA_DEVICE', 0),
                width=usb_config.get('CAMERA_WIDTH', 640),
                height=usb_config.get('CAMERA_HEIGHT', 480),
                fps=usb_config.get('CAMERA_FPS', 30)
            )
            # 不在初始化时打开摄像头，只在需要时（拍照）才打开
            logger.info("摄像头已准备就绪（未打开）")

            # 初始化DHT11温湿度传感器
            logger.info("初始化DHT11温湿度传感器...")
            gpio_config = self.config.get('GPIO_CONFIG', {})
            self.dht11 = DHT11Sensor(
                pin=gpio_config.get('DHT11_DATA_PIN', 4),
                min_interval=2.0
            )

            # 初始化MLX90614红外测温传感器
            logger.info("初始化MLX90614红外测温传感器...")
            i2c_config = self.config.get('I2C_CONFIG', {})
            self.mlx90614 = MLX90614Sensor(
                address=i2c_config.get('MLX90614_ADDR', 0x5A),
                bus=1
            )

            # 初始化PIR人体红外传感器
            logger.info("初始化PIR人体红外传感器...")
            self.pir = PIRSensor(
                pin=gpio_config.get('PIR_SENSOR_PIN', 17),
                callback=self._on_motion_detected
            )

            # 初始化BH1750光照传感器
            logger.info("初始化BH1750光照传感器...")
            self.bh1750 = BH1750Sensor(
                address=i2c_config.get('BH1750_ADDR', 0x23),
                bus=1
            )

            # 初始化麦克风
            logger.info("初始化麦克风...")
            self.microphone = Microphone(
                device_index=usb_config.get('MICROPHONE_INDEX', None),
                sample_rate=48000,  # 使用硬件支持的采样率
                channels=1
            )

            # 初始化扬声器（Edge TTS）
            logger.info("初始化扬声器(Edge TTS - 完全免费)...")
            self.speaker = Speaker(
                voice="zh-CN-XiaoxiaoNeural",  # 晓晓（女声，温柔）
                rate="+10%",     # 语速稍快
                volume="+0%",    # 音量正常
                pitch="+0Hz"     # 音调正常
            )

            logger.info(f"传感器管理器初始化完成 {'(部分失败)' if not success else '(全部成功)'}")
            return success

        except Exception as e:
            logger.error(f"传感器管理器初始化失败: {e}")
            return False

    def _on_motion_detected(self):
        """PIR传感器检测到人体的回调"""
        logger.info("检测到人体移动")
        # 这里可以触发自动亮屏等操作
        # 由上层应用处理

    def read_all_sensors(self) -> Dict[str, Any]:
        """
        读取所有传感器数据

        Returns:
            dict: 包含所有传感器数据的字典
        """
        with self.lock:
            try:
                data = {
                    'timestamp': datetime.now(),
                    'temperature': None,
                    'humidity': None,
                    'body_temp': None,
                    'light_level': None,
                    'motion_detected': False,
                    'sound_detected': False,
                    'camera_frame': None,
                    'emotion': None,
                    'skin_score': None,
                }

                # 读取温湿度（DHT11）
                if self.dht11:
                    humidity, temperature = self.dht11.read()
                    data['temperature'] = temperature
                    data['humidity'] = humidity

                # 读取体温
                if self.mlx90614:
                    data['body_temp'] = self.mlx90614.read_object_temperature()

                # 读取光照
                if self.bh1750:
                    data['light_level'] = self.bh1750.read()

                # 读取人体检测
                if self.pir:
                    data['motion_detected'] = self.pir.read()

                # 不读取摄像头（按需读取，避免长时间占用）
                # 摄像头只在拍照时临时打开
                data['camera_frame'] = None

                # 更新缓存
                self.sensor_data = data
                self.last_update_time = time.time()

                logger.debug(f"传感器数据更新: T={data['temperature']}°C, "
                           f"H={data['humidity']}%, "
                           f"Body={data['body_temp']}°C, "
                           f"Light={data['light_level']}lux")

                # 实时上传到OSS（不影响主流程）
                if self.oss_manager:
                    try:
                        sensor_data_for_oss = {
                            'temperature': data.get('temperature'),
                            'humidity': data.get('humidity'),
                            'body_temperature': data.get('body_temp'),
                            'light': data.get('light_level'),
                            'motion_detected': data.get('motion_detected'),
                        }
                        self.oss_manager.upload_sensor_data(sensor_data_for_oss)
                        logger.debug("传感器数据已上传到OSS")
                    except Exception as oss_e:
                        logger.debug(f"OSS上传失败（不影响主流程）: {oss_e}")

                return data

            except Exception as e:
                logger.error(f"读取传感器数据失败: {e}")
                return {}

    def get_camera_frame(self):
        """
        获取摄像头当前帧

        Returns:
            tuple: (成功标志, 图像数据)
        """
        if self.camera:
            return self.camera.read()
        return False, None

    def get_temperature_humidity(self) -> tuple:
        """
        获取温湿度数据

        Returns:
            tuple: (湿度%, 温度°C)
        """
        if self.dht11:
            return self.dht11.read()
        return None, None

    def get_body_temperature(self) -> Optional[float]:
        """
        获取体温

        Returns:
            float: 体温°C
        """
        if self.mlx90614:
            return self.mlx90614.read_object_temperature()
        return None

    def get_light_level(self) -> Optional[float]:
        """
        获取光照强度

        Returns:
            float: 光照强度lux
        """
        if self.bh1750:
            return self.bh1750.read()
        return None

    def is_motion_detected(self) -> bool:
        """
        是否检测到人体

        Returns:
            bool: 检测结果
        """
        if self.pir:
            return self.pir.read()
        return False

    def get_idle_time(self) -> float:
        """
        获取空闲时间（距离上次检测到人体的时间）

        Returns:
            float: 空闲时间(秒)
        """
        if self.pir:
            return self.pir.get_idle_time()
        return 0.0

    def capture_photo(self, save_path: str) -> bool:
        """
        拍照

        Args:
            save_path: 保存路径

        Returns:
            bool: 是否成功
        """
        if self.camera:
            return self.camera.capture_photo(save_path)
        return False

    def speak(self, text: str, block: bool = True) -> bool:
        """
        语音播报

        Args:
            text: 播报文本
            block: 是否阻塞

        Returns:
            bool: 是否成功
        """
        if self.speaker:
            return self.speaker.speak(text, block)
        return False

    def record_audio(self, duration: float, save_path: Optional[str] = None) -> Optional[bytes]:
        """
        录音并返回WAV格式数据

        Args:
            duration: 录音时长(秒)
            save_path: 保存路径(可选)

        Returns:
            bytes: WAV格式音频数据
        """
        if self.microphone:
            if not self.microphone.stream:
                self.microphone.open()

            # 录制原始PCM数据
            pcm_data = self.microphone.record(duration, save_path=None)
            if not pcm_data:
                return None

            # 将PCM数据转换为WAV格式
            import io
            import wave

            wav_buffer = io.BytesIO()
            with wave.open(wav_buffer, 'wb') as wav_file:
                wav_file.setnchannels(self.microphone.channels)
                wav_file.setsampwidth(self.microphone.audio.get_sample_size(self.microphone.format_type))
                wav_file.setframerate(self.microphone.sample_rate)
                wav_file.writeframes(pcm_data)

            wav_data = wav_buffer.getvalue()

            # 如果提供了保存路径，保存文件
            if save_path:
                with open(save_path, 'wb') as f:
                    f.write(wav_data)
                logger.info(f"音频已保存到: {save_path}")

            return wav_data
        return None

    def get_sensor_status(self) -> Dict[str, Any]:
        """
        获取所有传感器状态

        Returns:
            dict: 传感器状态信息
        """
        # 摄像头状态（摄像头按需打开，只要对象存在就是可用）
        camera_status = {'available': False}
        if self.camera:
            # 摄像头设计为按需打开，存在即可用
            camera_status = {
                'available': True,  # 摄像头对象存在即可用
                'is_opened': self.camera.is_opened,
                **self.camera.get_properties()
            }

        # DHT11状态：检查是否有adafruit-circuitpython-dht库
        dht11_status = {'available': False}
        if self.dht11:
            try:
                # 尝试读取一次数据来验证传感器可用
                humidity, temperature = self.dht11.read()
                dht11_status = {
                    'available': temperature is not None,
                    'last_reading': {
                        'temperature': temperature,
                        'humidity': humidity
                    }
                }
            except:
                dht11_status = {'available': False}

        # PIR状态：实际测试读取
        pir_status = {'available': False}
        if self.pir:
            try:
                # 尝试读取PIR状态来验证可用
                motion = self.pir.read()
                pir_status = {
                    'available': True,  # 能读取就是可用
                    'motion_detected': motion,
                    'pin': self.pir.pin if hasattr(self.pir, 'pin') else None
                }
            except Exception as e:
                logger.warning(f"PIR读取失败: {e}")
                pir_status = {'available': False}

        # 获取其他传感器状态（添加异常处理）
        def safe_get_status(sensor, name):
            """安全获取传感器状态"""
            if not sensor:
                return {'available': False}
            try:
                return sensor.get_status()
            except Exception as e:
                logger.warning(f"获取{name}状态失败: {e}")
                # 传感器对象存在，即使获取状态失败也认为可用
                return {'available': True if sensor else False}

        return {
            'camera': camera_status,
            'dht11': dht11_status,
            'mlx90614': safe_get_status(self.mlx90614, 'MLX90614'),
            'pir': pir_status,  # 使用实际测试的结果
            'bh1750': safe_get_status(self.bh1750, 'BH1750'),
            'microphone': safe_get_status(self.microphone, '麦克风'),
            'speaker': safe_get_status(self.speaker, '扬声器'),
        }

    def get_all_available_sensors(self) -> list:
        """
        获取所有可用的传感器列表

        Returns:
            list: 可用传感器名称列表
        """
        available = []

        if self.camera and self.camera.is_opened:
            available.append('camera')

        # DHT11：检查Adafruit库
        if self.dht11:
            try:
                import Adafruit_DHT
                available.append('dht11')
            except ImportError:
                pass

        if self.mlx90614 and self.mlx90614.is_available():
            available.append('mlx90614')
        if self.pir and self.pir.is_available():
            available.append('pir')
        if self.bh1750 and self.bh1750.is_available():
            available.append('bh1750')

        if self.microphone and self.microphone.is_available():
            available.append('microphone')
        if self.speaker and self.speaker.is_available():
            available.append('speaker')

        return available

    def start_auto_update(self):
        """启动自动更新传感器数据的后台线程"""
        if self.is_running:
            logger.warning("自动更新线程已在运行")
            return

        self.is_running = True
        self.update_thread = threading.Thread(target=self._update_loop, daemon=True)
        self.update_thread.start()
        logger.info(f"传感器自动更新线程已启动（间隔{self.update_interval}秒）")

    def stop_auto_update(self):
        """停止自动更新线程"""
        self.is_running = False
        if self.update_thread:
            self.update_thread.join(timeout=2)
        logger.info("传感器自动更新线程已停止")

    def _update_loop(self):
        """后台更新循环 - 定时读取传感器并上传OSS"""
        logger.info("传感器自动更新循环已启动")

        while self.is_running:
            try:
                # 读取所有传感器（会自动上传到OSS）
                data = self.read_all_sensors()
                logger.debug(f"传感器数据已更新: T={data.get('temperature')}°C, H={data.get('humidity')}%")

            except Exception as exc:
                logger.error(f"传感器更新循环异常: {exc}")

            # 等待下一次更新
            time.sleep(self.update_interval)

        logger.info("传感器自动更新循环已退出")

    def cleanup(self):
        """清理所有传感器资源"""
        logger.info("清理传感器资源...")

        # 停止自动更新线程
        self.stop_auto_update()

        if self.camera:
            self.camera.release()

        if self.mlx90614:
            self.mlx90614.close()

        if self.pir:
            self.pir.cleanup()

        if self.bh1750:
            self.bh1750.close()

        if self.microphone:
            self.microphone.close()

        logger.info("传感器资源清理完成")

    def __del__(self):
        """析构函数"""
        self.cleanup()
