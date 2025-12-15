"""
PIR人体红外传感器驱动
用于检测人体移动，实现自动亮屏功能
"""
import logging
import time
from typing import Optional, Callable

logger = logging.getLogger('mirror.sensors.pir')

# 尝试导入树莓派GPIO库
try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
except ImportError:
    GPIO_AVAILABLE = False
    logger.warning("RPi.GPIO库未安装，PIR传感器将运行在模拟模式")


class PIRSensor:
    """PIR人体红外传感器类"""

    def __init__(self, pin: int, callback: Optional[Callable] = None):
        """
        初始化PIR传感器

        Args:
            pin: GPIO引脚号 (BCM编号)
            callback: 检测到人体时的回调函数
        """
        self.pin = pin
        self.callback = callback
        self.is_initialized = False
        self.last_motion_time = 0
        self.motion_detected = False
        self.simulated_motion = False  # 模拟模式下的人体检测状态

        logger.info(f"初始化PIR传感器: GPIO引脚={pin}")

        if GPIO_AVAILABLE:
            self._init_gpio()
        else:
            logger.warning("当前非树莓派环境，PIR传感器将运行在模拟模式")

    def _init_gpio(self):
        """初始化GPIO"""
        try:
            # 设置GPIO模式为BCM编号
            GPIO.setmode(GPIO.BCM)
            # 设置警告为False
            GPIO.setwarnings(False)
            # 设置引脚为输入模式
            GPIO.setup(self.pin, GPIO.IN)

            # 如果提供了回调函数，设置事件检测
            if self.callback is not None:
                GPIO.add_event_detect(
                    self.pin,
                    GPIO.RISING,
                    callback=self._motion_callback,
                    bouncetime=300  # 消抖时间300ms
                )

            self.is_initialized = True
            logger.info("PIR传感器GPIO初始化成功")

        except Exception as e:
            logger.error(f"PIR传感器GPIO初始化失败: {e}")
            self.is_initialized = False

    def _motion_callback(self, channel):
        """
        GPIO中断回调函数

        Args:
            channel: 触发中断的引脚
        """
        self.last_motion_time = time.time()
        self.motion_detected = True
        logger.info(f"PIR传感器检测到人体移动 (GPIO {channel})")

        # 调用用户自定义回调
        if self.callback is not None:
            try:
                self.callback()
            except Exception as e:
                logger.error(f"PIR回调函数执行失败: {e}")

    def read(self) -> bool:
        """
        读取当前状态

        Returns:
            bool: True表示检测到人体，False表示无人
        """
        if GPIO_AVAILABLE and self.is_initialized:
            # 真实硬件读取
            state = GPIO.input(self.pin)
            if state:
                self.last_motion_time = time.time()
                self.motion_detected = True
            return bool(state)
        else:
            # 模拟模式
            return self._read_simulated()

    def _read_simulated(self) -> bool:
        """
        模拟人体检测

        Returns:
            bool: 模拟的检测状态
        """
        import random

        # 70%的概率检测到人体（模拟有人在镜前的常见场景）
        if random.random() < 0.7:
            if not self.simulated_motion:
                self.simulated_motion = True
                self.last_motion_time = time.time()
                logger.debug("PIR模拟: 检测到人体")
            return True
        else:
            if self.simulated_motion:
                self.simulated_motion = False
                logger.debug("PIR模拟: 无人体检测")
            return False

    def get_last_motion_time(self) -> float:
        """
        获取最后一次检测到人体的时间

        Returns:
            float: Unix时间戳
        """
        return self.last_motion_time

    def get_idle_time(self) -> float:
        """
        获取空闲时间（自上次检测到人体后经过的秒数）

        Returns:
            float: 空闲时间(秒)
        """
        if self.last_motion_time == 0:
            return 0

        return time.time() - self.last_motion_time

    def is_motion_detected(self) -> bool:
        """
        是否检测到人体

        Returns:
            bool: 检测状态
        """
        return self.motion_detected

    def reset_motion_flag(self):
        """重置人体检测标志"""
        self.motion_detected = False

    def wait_for_motion(self, timeout: Optional[float] = None) -> bool:
        """
        等待检测到人体

        Args:
            timeout: 超时时间(秒)，None表示无限等待

        Returns:
            bool: 是否检测到人体
        """
        start_time = time.time()

        while True:
            if self.read():
                return True

            if timeout is not None:
                if time.time() - start_time > timeout:
                    return False

            time.sleep(0.1)

    def get_status(self) -> dict:
        """
        获取传感器状态

        Returns:
            dict: 传感器状态信息
        """
        current_state = self.read()

        return {
            'available': GPIO_AVAILABLE and self.is_initialized,
            'pin': self.pin,
            'motion_detected': current_state,
            'last_motion_time': self.last_motion_time,
            'idle_time': self.get_idle_time(),
            'mode': 'hardware' if (GPIO_AVAILABLE and self.is_initialized) else 'simulated'
        }

    def is_available(self) -> bool:
        """
        检查传感器是否可用

        Returns:
            bool: 是否可用
        """
        return GPIO_AVAILABLE and self.is_initialized

    def cleanup(self):
        """清理GPIO资源"""
        if GPIO_AVAILABLE and self.is_initialized:
            try:
                GPIO.remove_event_detect(self.pin)
                GPIO.cleanup(self.pin)
                logger.info("PIR传感器GPIO资源已清理")
            except Exception as e:
                logger.error(f"PIR传感器GPIO清理失败: {e}")

    def __del__(self):
        """析构函数"""
        self.cleanup()
