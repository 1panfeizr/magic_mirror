"""
MLX90614红外测温传感器驱动
使用I2C通信协议，需要smbus2库
"""
import logging
import time
from typing import Optional

logger = logging.getLogger('mirror.sensors.mlx90614')

# 尝试导入I2C库
try:
    from smbus2 import SMBus
    I2C_AVAILABLE = True
except ImportError:
    I2C_AVAILABLE = False
    logger.warning("smbus2库未安装，MLX90614传感器将运行在模拟模式")


class MLX90614Sensor:
    """MLX90614红外测温传感器类"""

    # MLX90614寄存器地址
    MLX90614_RAWIR1 = 0x04
    MLX90614_RAWIR2 = 0x05
    MLX90614_TA = 0x06      # 环境温度
    MLX90614_TOBJ1 = 0x07   # 物体温度1
    MLX90614_TOBJ2 = 0x08   # 物体温度2

    def __init__(self, address: int = 0x5A, bus: int = 1):
        """
        初始化MLX90614传感器

        Args:
            address: I2C设备地址 (默认0x5A)
            bus: I2C总线编号 (树莓派默认为1)
        """
        self.address = address
        self.bus_num = bus
        self.bus: Optional[SMBus] = None
        self.last_temperature = None
        self.last_read_time = 0

        logger.info(f"初始化MLX90614传感器: I2C地址=0x{address:02X}, 总线={bus}")

        if I2C_AVAILABLE:
            try:
                self.bus = SMBus(bus)
                logger.info("MLX90614传感器初始化成功")
            except Exception as e:
                logger.error(f"MLX90614传感器初始化失败: {e}")
                self.bus = None
        else:
            logger.warning("当前非树莓派环境，MLX90614将返回模拟数据")

    def read_object_temperature(self) -> Optional[float]:
        """
        读取物体温度（用于测量体温）

        Returns:
            float: 物体温度(°C) 或 None
        """
        if I2C_AVAILABLE and self.bus is not None:
            temperature = self._read_temperature(self.MLX90614_TOBJ1)
        else:
            temperature = self._read_simulated_body_temp()

        if temperature is not None:
            self.last_temperature = temperature
            self.last_read_time = time.time()
            logger.debug(f"MLX90614物体温度: {temperature:.2f}°C")

        return temperature

    def read_ambient_temperature(self) -> Optional[float]:
        """
        读取环境温度

        Returns:
            float: 环境温度(°C) 或 None
        """
        if I2C_AVAILABLE and self.bus is not None:
            temperature = self._read_temperature(self.MLX90614_TA)
        else:
            import random
            temperature = round(22 + random.uniform(-2, 3), 1)

        if temperature is not None:
            logger.debug(f"MLX90614环境温度: {temperature:.2f}°C")

        return temperature

    def _read_temperature(self, register: int) -> Optional[float]:
        """
        从指定寄存器读取温度

        Args:
            register: 寄存器地址

        Returns:
            float: 温度(°C) 或 None
        """
        try:
            # 读取2字节温度数据
            data = self.bus.read_word_data(self.address, register)

            # 数据格式转换
            # MLX90614返回的是14位数据，单位是0.02K
            temp_k = data * 0.02  # 开尔文温度
            temp_c = temp_k - 273.15  # 转换为摄氏度

            # 数据验证（合理范围: -40~125°C）
            if -40 <= temp_c <= 125:
                return round(temp_c, 2)
            else:
                logger.error(f"MLX90614温度超出合理范围: {temp_c:.2f}°C")
                return None

        except Exception as e:
            logger.error(f"MLX90614读取温度失败: {e}")
            return None

    def _read_simulated_body_temp(self) -> Optional[float]:
        """
        生成模拟体温数据（已禁用）

        Returns:
            None: 无真实传感器时返回空值
        """
        # 不返回模拟数据，等待真实传感器
        return None

    def read_dual_temperature(self) -> tuple:
        """
        同时读取环境温度和物体温度

        Returns:
            tuple: (环境温度°C, 物体温度°C)
        """
        ambient = self.read_ambient_temperature()
        object_temp = self.read_object_temperature()
        return ambient, object_temp

    def get_status(self) -> dict:
        """
        获取传感器状态

        Returns:
            dict: 传感器状态信息
        """
        ambient_temp = self.read_ambient_temperature()
        object_temp = self.read_object_temperature()

        status = {
            'available': I2C_AVAILABLE and self.bus is not None,
            'address': f"0x{self.address:02X}",
            'bus': self.bus_num,
            'ambient_temperature': ambient_temp,
            'object_temperature': object_temp,
            'last_read_time': self.last_read_time,
            'mode': 'hardware' if (I2C_AVAILABLE and self.bus is not None) else 'simulated'
        }

        # 体温评估
        if object_temp is not None:
            status['body_temp_status'] = self._evaluate_body_temperature(object_temp)

        return status

    def _evaluate_body_temperature(self, temperature: float) -> str:
        """
        评估体温状态

        Args:
            temperature: 体温值

        Returns:
            str: 体温状态
        """
        if temperature < 36.0:
            return "偏低"
        elif 36.0 <= temperature <= 37.3:
            return "正常"
        elif 37.4 <= temperature <= 38.0:
            return "偏高"
        else:
            return "发热"

    def is_available(self) -> bool:
        """
        检查传感器是否可用

        Returns:
            bool: 是否可用
        """
        return I2C_AVAILABLE and self.bus is not None

    def close(self):
        """关闭I2C总线"""
        if self.bus is not None:
            try:
                self.bus.close()
                logger.info("MLX90614传感器I2C总线已关闭")
            except Exception as e:
                logger.error(f"关闭MLX90614 I2C总线失败: {e}")

    def __del__(self):
        """析构函数"""
        self.close()
