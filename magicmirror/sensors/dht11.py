"""
DHT11 温湿度传感器驱动
优先使用adafruit-circuitpython-dht库（C语言实现，时序精确）
降级使用纯GPIO实现（兼容性）
"""
import logging
import time
from typing import Optional, Tuple

logger = logging.getLogger('mirror.sensors.dht11')

# 尝试导入adafruit DHT库（推荐，C实现，时序精确）
DHT_LIB_AVAILABLE = False
try:
    import board
    import adafruit_dht
    DHT_LIB_AVAILABLE = True
    logger.info("已加载 adafruit-circuitpython-dht 库（推荐）")
except ImportError:
    logger.warning("未安装 adafruit-circuitpython-dht 库，将使用备用方案")
    logger.warning("建议安装: pip3 install adafruit-circuitpython-dht")

# 备用：RPi.GPIO
GPIO_AVAILABLE = False
if not DHT_LIB_AVAILABLE:
    try:
        import RPi.GPIO as GPIO
        GPIO_AVAILABLE = True
        logger.info("使用 RPi.GPIO 备用方案（时序可能不精确）")
    except ImportError:
        logger.warning("RPi.GPIO库未安装，DHT11传感器将运行在模拟模式")


class DHT11Sensor:
    """DHT11温湿度传感器类"""

    def __init__(self, pin: int = 4, min_interval: float = 2.0):
        """
        初始化DHT11传感器

        Args:
            pin: GPIO引脚号（BCM编码）
            min_interval: 最小读取间隔（秒），DHT11建议至少2秒
        """
        self.pin = pin
        self.min_interval = min_interval
        self.last_read_time = 0
        self.last_humidity = None
        self.last_temperature = None
        self.is_initialized = False
        self.dht_device = None
        self.use_adafruit_lib = False

        logger.info(f"DHT11传感器初始化: GPIO引脚={pin}, 最小间隔={min_interval}秒")

        if DHT_LIB_AVAILABLE:
            self._init_adafruit_dht()
        elif GPIO_AVAILABLE:
            self._init_gpio()
        else:
            logger.warning("当前非树莓派环境，DHT11传感器将运行在模拟模式")

    def _init_adafruit_dht(self):
        """使用adafruit库初始化DHT11"""
        try:
            # 将BCM引脚号映射到board引脚
            pin_map = {
                4: board.D4,
                17: board.D17,
                18: board.D18,
                22: board.D22,
                23: board.D23,
                24: board.D24,
                25: board.D25,
                27: board.D27,
            }

            board_pin = pin_map.get(self.pin)
            if board_pin is None:
                logger.error(f"GPIO {self.pin} 不支持adafruit库，降级到GPIO方案")
                if GPIO_AVAILABLE:
                    self._init_gpio()
                return

            self.dht_device = adafruit_dht.DHT11(board_pin, use_pulseio=False)
            self.use_adafruit_lib = True
            self.is_initialized = True
            logger.info(f"DHT11传感器初始化成功 (adafruit库, GPIO {self.pin})")
        except Exception as e:
            logger.error(f"adafruit DHT11初始化失败: {e}")
            logger.info("降级到GPIO方案")
            if GPIO_AVAILABLE:
                self._init_gpio()

    def _init_gpio(self):
        """初始化GPIO"""
        try:
            GPIO.setmode(GPIO.BCM)
            GPIO.setwarnings(False)
            self.is_initialized = True
            logger.info("DHT11传感器GPIO初始化成功")
        except Exception as e:
            logger.error(f"DHT11传感器GPIO初始化失败: {e}")
            self.is_initialized = False

    def _read_data(self) -> Tuple[Optional[float], Optional[float]]:
        """
        通过GPIO读取DHT11数据（单总线协议）

        Returns:
            tuple: (湿度%, 温度°C)
        """
        try:
            # 发送开始信号
            GPIO.setup(self.pin, GPIO.OUT)
            GPIO.output(self.pin, GPIO.LOW)
            time.sleep(0.018)  # 拉低至少18ms
            GPIO.output(self.pin, GPIO.HIGH)
            time.sleep(0.00004)  # 拉高40μs

            # 切换为输入模式，读取响应
            GPIO.setup(self.pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)

            # 等待DHT11响应（拉低80μs + 拉高80μs）
            timeout = 10000
            count = 0
            while GPIO.input(self.pin) == GPIO.HIGH:
                count += 1
                if count > timeout:
                    logger.warning("DHT11响应超时")
                    return None, None

            # 读取40位数据
            data = []
            for i in range(40):
                # 等待数据位开始（拉低50μs）
                count = 0
                while GPIO.input(self.pin) == GPIO.LOW:
                    count += 1
                    if count > timeout:
                        break

                # 读取数据位（拉高26-28μs为0，拉高70μs为1）
                count = 0
                while GPIO.input(self.pin) == GPIO.HIGH:
                    count += 1
                    if count > timeout:
                        break

                # 根据高电平持续时间判断0或1
                data.append(1 if count > 50 else 0)

            # 转换为字节
            humidity_int = 0
            humidity_dec = 0
            temperature_int = 0
            temperature_dec = 0
            checksum = 0

            for i in range(8):
                humidity_int = (humidity_int << 1) | data[i]
                humidity_dec = (humidity_dec << 1) | data[i + 8]
                temperature_int = (temperature_int << 1) | data[i + 16]
                temperature_dec = (temperature_dec << 1) | data[i + 24]
                checksum = (checksum << 1) | data[i + 32]

            # 校验和验证
            calc_checksum = (humidity_int + humidity_dec + temperature_int + temperature_dec) & 0xFF
            if calc_checksum != checksum:
                logger.warning(f"DHT11校验和错误: 计算={calc_checksum}, 接收={checksum}")
                return None, None

            # DHT11只使用整数部分
            humidity = float(humidity_int)
            temperature = float(temperature_int)

            return humidity, temperature

        except Exception as e:
            logger.error(f"DHT11 GPIO读取异常: {e}")
            return None, None

    def _read_simulated(self) -> Tuple[Optional[float], Optional[float]]:
        """
        模拟温湿度数据（Windows开发环境）

        Returns:
            tuple: (湿度%, 温度°C)
        """
        import random

        # 模拟正常室内温湿度
        humidity = round(random.uniform(45.0, 65.0), 1)
        temperature = round(random.uniform(20.0, 26.0), 1)

        logger.debug(f"DHT11模拟: H={humidity}%, T={temperature}°C")
        return humidity, temperature

    def _read_adafruit(self) -> Tuple[Optional[float], Optional[float]]:
        """
        使用adafruit库读取温湿度

        Returns:
            tuple: (湿度%, 温度°C)
        """
        try:
            temperature = self.dht_device.temperature
            humidity = self.dht_device.humidity

            if temperature is not None and humidity is not None:
                return float(humidity), float(temperature)
            else:
                return None, None

        except RuntimeError as e:
            # DHT传感器偶尔会超时，这是正常的
            logger.debug(f"DHT11读取超时: {e}")
            return None, None
        except Exception as e:
            logger.error(f"DHT11 adafruit读取异常: {e}")
            return None, None

    def read(self) -> Tuple[Optional[float], Optional[float]]:
        """
        读取温湿度

        Returns:
            tuple: (湿度%, 温度°C)，失败返回(None, None)
        """
        current_time = time.time()

        # 检查是否满足最小读取间隔
        if current_time - self.last_read_time < self.min_interval:
            logger.debug("DHT11读取间隔过短，返回缓存值")
            return self.last_humidity, self.last_temperature

        self.last_read_time = current_time

        # 使用adafruit库读取（优先）
        if self.use_adafruit_lib and self.dht_device is not None:
            for attempt in range(3):
                humidity, temperature = self._read_adafruit()
                if humidity is not None and temperature is not None:
                    self.last_humidity = round(humidity, 1)
                    self.last_temperature = round(temperature, 1)
                    logger.debug(f"DHT11读取成功 (adafruit): H={self.last_humidity}%, T={self.last_temperature}°C")
                    return self.last_humidity, self.last_temperature

                if attempt < 2:  # 不在最后一次重试后sleep
                    time.sleep(0.5)

            logger.warning("DHT11读取失败 (adafruit)，已重试3次")
            return None, None

        # 使用GPIO读取（备用）
        elif GPIO_AVAILABLE and self.is_initialized:
            # 真实硬件读取，带重试机制
            for attempt in range(3):
                humidity, temperature = self._read_data()
                if humidity is not None and temperature is not None:
                    # DHT11精度：湿度±5%，温度±2°C
                    self.last_humidity = round(humidity, 1)
                    self.last_temperature = round(temperature, 1)
                    logger.debug(f"DHT11读取成功 (GPIO): H={self.last_humidity}%, T={self.last_temperature}°C")
                    return self.last_humidity, self.last_temperature

                logger.warning(f"DHT11读取失败 (GPIO)，重试 {attempt + 1}/3")
                time.sleep(0.5)

            logger.error("DHT11读取失败 (GPIO)，已重试3次")
            return None, None
        else:
            # 模拟模式
            humidity, temperature = self._read_simulated()
            self.last_humidity = humidity
            self.last_temperature = temperature
            return humidity, temperature

    def get_humidity(self) -> Optional[float]:
        """获取湿度"""
        humidity, _ = self.read()
        return humidity

    def get_temperature(self) -> Optional[float]:
        """获取温度"""
        _, temperature = self.read()
        return temperature

    def get_status(self) -> dict:
        """
        获取传感器状态

        Returns:
            dict: 传感器状态信息
        """
        if self.use_adafruit_lib:
            mode = 'adafruit_lib'
        elif GPIO_AVAILABLE and self.is_initialized:
            mode = 'gpio'
        else:
            mode = 'simulated'

        return {
            'available': self.is_initialized,
            'pin': self.pin,
            'humidity': self.last_humidity,
            'temperature': self.last_temperature,
            'last_read_time': self.last_read_time,
            'mode': mode
        }

    def is_available(self) -> bool:
        """
        检查传感器是否可用

        Returns:
            bool: 是否可用
        """
        return self.is_initialized

    def cleanup(self):
        """清理资源"""
        # 清理adafruit设备
        if self.use_adafruit_lib and self.dht_device is not None:
            try:
                self.dht_device.exit()
                logger.info("DHT11传感器 (adafruit) 资源已清理")
            except Exception as e:
                logger.error(f"DHT11传感器 (adafruit) 清理失败: {e}")

        # 清理GPIO
        if GPIO_AVAILABLE and self.is_initialized and not self.use_adafruit_lib:
            try:
                GPIO.cleanup(self.pin)
                logger.info("DHT11传感器 (GPIO) 资源已清理")
            except Exception as e:
                logger.error(f"DHT11传感器 (GPIO) 清理失败: {e}")

    def __del__(self):
        """析构函数"""
        self.cleanup()
