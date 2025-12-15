"""
Smart control service
提供自动亮屏、亮度调节、背光 PWM 控制
"""
import logging
import threading
import time
from typing import Optional, Callable
from datetime import datetime

from config import GPIO_CONFIG

# 树莓派 GPIO/PWM 支持
try:
    import RPi.GPIO as GPIO

    GPIO_AVAILABLE = True
except ImportError:
    GPIO_AVAILABLE = False
    GPIO = None

logger = logging.getLogger('mirror.services.control')


class SmartControl:
    """智能控制服务"""

    def __init__(
        self,
        pir_sensor=None,
        light_sensor=None
    ):
        """
        初始化智能控制服务
        Args:
            pir_sensor: 人体红外传感器
            light_sensor: 光照传感器
        """
        self.pir_sensor = pir_sensor
        self.light_sensor = light_sensor

        # 屏幕状态
        self.screen_on = True
        self.current_brightness = 100  # 当前亮度 (0-100)

        # 自动控制配置
        self.auto_screen = True  # 自动亮屏/息屏
        self.auto_brightness = True  # 自动亮度调节

        # 超时配置
        self.no_motion_timeout = 300  # 无人体检测自动息屏时长(秒)
        self.last_motion_time = datetime.now()

        # 背光 PWM
        self.pwm_pin = GPIO_CONFIG.get('BACKLIGHT_PWM_PIN', 18)
        self.pwm_freq = 200  # Hz
        self.pwm: Optional['GPIO.PWM'] = None
        if GPIO_AVAILABLE:
            try:
                GPIO.setmode(GPIO.BCM)
                GPIO.setup(self.pwm_pin, GPIO.OUT)
                self.pwm = GPIO.PWM(self.pwm_pin, self.pwm_freq)
                self.pwm.start(self.current_brightness)
                logger.info(f"PWM 初始化成功: GPIO{self.pwm_pin} @ {self.pwm_freq}Hz")
            except Exception as exc:  # pragma: no cover - 硬件相关
                logger.warning(f"PWM 初始化失败，使用模拟模式: {exc}")
                self.pwm = None
        else:
            logger.debug("未检测到 RPi.GPIO，PWM 调节以日志模拟")

        # 亮度调节映射（光照lux -> 亮度%）
        self.brightness_map = [
            (0, 50, 30),      # 0-50 lux -> 30% 亮度
            (50, 200, 60),    # 50-200 lux -> 60% 亮度
            (200, 500, 80),   # 200-500 lux -> 80% 亮度
            (500, 10000, 100) # 500+ lux -> 100% 亮度
        ]

        # 控制线程
        self.is_running = False
        self.control_thread: Optional[threading.Thread] = None

        # 回调函数
        self.on_screen_on: Optional[Callable] = None
        self.on_screen_off: Optional[Callable] = None
        self.on_brightness_change: Optional[Callable[[int], None]] = None

        logger.info("智能控制服务初始化完成")

    def start(self):
        """启动智能控制服务"""
        if self.is_running:
            logger.warning("智能控制服务已在运行")
            return

        self.is_running = True
        self.control_thread = threading.Thread(target=self._control_loop, daemon=True)
        self.control_thread.start()

        # 注册PIR传感器回调
        if self.pir_sensor and hasattr(self.pir_sensor, 'set_callback'):
            self.pir_sensor.set_callback(self._on_motion_detected)

        logger.info("智能控制服务已启动")

    def stop(self):
        """停止智能控制服务"""
        self.is_running = False
        if self.control_thread:
            self.control_thread.join(timeout=2)
        self._cleanup_pwm()
        logger.info("智能控制服务已停止")

    def _cleanup_pwm(self):
        """释放 PWM 资源"""
        if self.pwm:
            try:
                self.pwm.stop()
                if GPIO_AVAILABLE:
                    GPIO.cleanup(self.pwm_pin)
            except Exception as exc:  # pragma: no cover - 硬件相关
                logger.warning(f"清理 PWM 失败: {exc}")
            finally:
                self.pwm = None

    def _control_loop(self):
        """控制循环（后台线程）"""
        logger.info("智能控制循环已启动")

        while self.is_running:
            try:
                if self.auto_screen:
                    self._check_auto_screen()

                if self.auto_brightness and self.screen_on:
                    self._adjust_brightness()

                time.sleep(5)

            except Exception as exc:
                logger.error(f"智能控制循环异常: {exc}")
                time.sleep(1)

    def _on_motion_detected(self):
        """PIR传感器检测到人体的回调"""
        logger.info("检测到人体移动")
        self.last_motion_time = datetime.now()

        if not self.screen_on:
            self.turn_on_screen()

    def _check_auto_screen(self):
        """检查是否需要自动息屏"""
        try:
            motion_detected = False

            if self.pir_sensor:
                motion_detected = self.pir_sensor.read()
                if motion_detected:
                    self.last_motion_time = datetime.now()

            time_since_last_motion = (datetime.now() - self.last_motion_time).total_seconds()

            if time_since_last_motion > self.no_motion_timeout and self.screen_on:
                logger.info(f"无人体检测超过 {self.no_motion_timeout}s，自动息屏")
                self.turn_off_screen()

        except Exception as exc:
            logger.error(f"检查自动息屏失败: {exc}")

    def _adjust_brightness(self):
        """自动亮度调节"""
        try:
            if not self.light_sensor:
                return

            light_level = self.light_sensor.read()
            if light_level is None:
                return

            target_brightness = self._calculate_brightness(light_level)

            if abs(target_brightness - self.current_brightness) > 10:
                logger.info(
                    f"光照 {light_level:.0f} lux，调整亮度 {self.current_brightness}% -> {target_brightness}%"
                )
                self.set_brightness(target_brightness)

        except Exception as exc:
            logger.error(f"自动亮度调节失败: {exc}")

    def _calculate_brightness(self, light_level: float) -> int:
        """根据光照计算目标亮度"""
        for min_lux, max_lux, brightness in self.brightness_map:
            if min_lux <= light_level < max_lux:
                return brightness
        return 100

    def turn_on_screen(self):
        """点亮屏幕"""
        if self.screen_on:
            return

        logger.info("点亮屏幕")
        self.screen_on = True
        self._fade_brightness(0, self.current_brightness)

        if self.on_screen_on:
            self.on_screen_on()

        self._save_config('screen_on', True)

    def turn_off_screen(self):
        """关闭屏幕"""
        if not self.screen_on:
            return

        logger.info("关闭屏幕")
        self._fade_brightness(self.current_brightness, 0)
        self.screen_on = False

        if self.on_screen_off:
            self.on_screen_off()

        self._save_config('screen_on', False)

    def set_brightness(self, brightness: int, smooth: bool = True):
        """
        设置屏幕亮度
        Args:
            brightness: 0-100
            smooth: 是否平滑过渡
        """
        brightness = max(0, min(100, brightness))

        if smooth:
            self._fade_brightness(self.current_brightness, brightness)
        else:
            self.current_brightness = brightness
            self._apply_brightness(brightness)

        logger.info(f"已设置亮度为: {brightness}%")
        self._save_config('brightness', brightness)

    def _fade_brightness(self, from_brightness: int, to_brightness: int):
        """平滑亮度过渡"""
        try:
            steps = 10
            step_delay = 0.05
            step_size = (to_brightness - from_brightness) / steps

            for i in range(steps + 1):
                current = int(from_brightness + step_size * i)
                self._apply_brightness(current)
                time.sleep(step_delay)

            self.current_brightness = to_brightness

        except Exception as exc:
            logger.error(f"亮度渐变失败: {exc}")
            self._apply_brightness(to_brightness)
            self.current_brightness = to_brightness

    def _apply_brightness(self, brightness: int):
        """应用亮度到硬件（PWM），无硬件时仅回调记录"""
        try:
            if self.pwm:
                self.pwm.ChangeDutyCycle(brightness)
            else:
                logger.debug(f"模拟亮度调整: {brightness}% (无 PWM)")

            if self.on_brightness_change:
                self.on_brightness_change(brightness)

        except Exception as exc:
            logger.error(f"应用亮度失败: {exc}")

    def _save_config(self, key: str, value):
        """保存配置（暂时不持久化，仅内存）"""
        # 配置已在内存中保存（self.screen_on, self.current_brightness等）
        # 可选：未来可改为保存到配置文件
        pass

    def enable_auto_screen(self, enabled: bool = True):
        """开关自动亮屏/息屏"""
        self.auto_screen = enabled
        logger.info(f"自动亮屏/息屏: {'开启' if enabled else '关闭'}")

    def enable_auto_brightness(self, enabled: bool = True):
        """开关自动亮度调节"""
        self.auto_brightness = enabled
        logger.info(f"自动亮度调节: {'开启' if enabled else '关闭'}")

    def set_no_motion_timeout(self, timeout: int):
        """设置无人体检测超时时间"""
        self.no_motion_timeout = timeout
        logger.info(f"无人体超时时间设置为: {timeout} 秒")

    def get_status(self) -> dict:
        """获取当前控制状态"""
        return {
            'screen_on': self.screen_on,
            'current_brightness': self.current_brightness,
            'auto_screen': self.auto_screen,
            'auto_brightness': self.auto_brightness,
            'no_motion_timeout': self.no_motion_timeout,
            'time_since_last_motion': (datetime.now() - self.last_motion_time).total_seconds(),
            'is_running': self.is_running,
            'pwm_enabled': self.pwm is not None
        }

    def get_settings(self) -> dict:
        """获取控制配置（用于前端显示）"""
        return {
            'pir_enabled': self.auto_screen,
            'auto_brightness_enabled': self.auto_brightness,
            'no_motion_timeout': self.no_motion_timeout,
            'current_brightness': self.current_brightness,
            'screen_on': self.screen_on
        }

    def update_settings(self, settings: dict):
        """
        更新控制配置（前端提交）
        Args:
            settings: 包含 pir_enabled / auto_brightness_enabled / brightness / no_motion_timeout
        """
        if 'pir_enabled' in settings:
            self.enable_auto_screen(bool(settings['pir_enabled']))

        if 'auto_brightness_enabled' in settings:
            self.enable_auto_brightness(bool(settings['auto_brightness_enabled']))

        if 'brightness' in settings:
            brightness = int(settings['brightness'])
            if 0 <= brightness <= 100:
                self.set_brightness(brightness, smooth=False)
            else:
                logger.warning(f"无效亮度值: {brightness}，应在 0-100 之间")

        if 'no_motion_timeout' in settings:
            timeout = int(settings['no_motion_timeout'])
            if 30 <= timeout <= 600:
                self.set_no_motion_timeout(timeout)
            else:
                logger.warning(f"无效的超时时间: {timeout}，应在 30-600 秒之间")

        logger.info(f"智能控制配置已更新: {settings}")
