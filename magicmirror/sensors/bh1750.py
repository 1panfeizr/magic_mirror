"""
BH1750光照传感器驱动
使用I2C通信，用于智能亮度调节
"""
import logging
import time
from typing import Optional

logger = logging.getLogger('mirror.sensors.bh1750')

# 尝试导入I2C库
try:
    from smbus2 import SMBus
    I2C_AVAILABLE = True
except ImportError:
    I2C_AVAILABLE = False
    logger.warning("smbus2库未安装，BH1750传感器不可用")


class BH1750Sensor:
    """BH1750光照传感器类"""

    # BH1750命令
    POWER_DOWN = 0x00
    POWER_ON = 0x01
    RESET = 0x07

    # 测量模式
    CONTINUOUS_HIGH_RES_MODE = 0x10  # 连续高分辨率模式 1lx
    CONTINUOUS_HIGH_RES_MODE_2 = 0x11  # 连续高分辨率模式2 0.5lx
    CONTINUOUS_LOW_RES_MODE = 0x13  # 连续低分辨率模式 4lx
    ONE_TIME_HIGH_RES_MODE = 0x20  # 单次高分辨率模式
    ONE_TIME_HIGH_RES_MODE_2 = 0x21  # 单次高分辨率模式2
    ONE_TIME_LOW_RES_MODE = 0x23  # 单次低分辨率模式

    def __init__(self, address: int = 0x23, bus: int = 1, mode: int = None):
        """
        初始化BH1750传感器

        Args:
            address: I2C设备地址 (默认0x23)
            bus: I2C总线编号 (树莓派默认为1)
            mode: 测量模式（默认为连续高分辨率模式）
        """
        self.address = address
        self.bus_num = bus
        self.mode = mode or self.CONTINUOUS_HIGH_RES_MODE
        self.bus: Optional[SMBus] = None
        self.last_light_level = None
        self.last_read_time = 0

        logger.info(f"初始化BH1750传感器: I2C地址=0x{address:02X}, 总线={bus}")

        if I2C_AVAILABLE:
            try:
                self.bus = SMBus(bus)
                self._power_on()
                self._set_mode(self.mode)
                logger.info("BH1750传感器初始化成功")
            except Exception as e:
                logger.error(f"BH1750传感器初始化失败: {e}")
                self.bus = None
        else:
            logger.warning("当前非树莓派环境，BH1750不可用")

    def _power_on(self):
        """打开传感器电源"""
        if self.bus is not None:
            try:
                self.bus.write_byte(self.address, self.POWER_ON)
                time.sleep(0.01)
            except Exception as e:
                logger.error(f"BH1750电源开启失败: {e}")

    def _power_down(self):
        """关闭传感器电源"""
        if self.bus is not None:
            try:
                self.bus.write_byte(self.address, self.POWER_DOWN)
            except Exception as e:
                logger.error(f"BH1750电源关闭失败: {e}")

    def _reset(self):
        """重置传感器"""
        if self.bus is not None:
            try:
                self._power_on()
                self.bus.write_byte(self.address, self.RESET)
                time.sleep(0.01)
            except Exception as e:
                logger.error(f"BH1750重置失败: {e}")

    def _set_mode(self, mode: int):
        """
        设置测量模式

        Args:
            mode: 测量模式
        """
        if self.bus is not None:
            try:
                self.bus.write_byte(self.address, mode)
                self.mode = mode
                time.sleep(0.18)  # 等待测量完成（高分辨率模式需要180ms）
            except Exception as e:
                logger.error(f"BH1750设置模式失败: {e}")

    def read(self) -> Optional[float]:
        """
        读取光照强度

        Returns:
            float: 光照强度(lux) 或 None
        """
        if I2C_AVAILABLE and self.bus is not None:
            light_level = self._read_hardware()
        else:
            light_level = self._read_simulated()

        if light_level is not None:
            self.last_light_level = light_level
            self.last_read_time = time.time()
            logger.debug(f"BH1750光照强度: {light_level:.1f} lux")

        return light_level

    def _read_hardware(self) -> Optional[float]:
        """
        从真实硬件读取光照数据

        Returns:
            float: 光照强度(lux) 或 None
        """
        try:
            # 读取2字节数据
            data = self.bus.read_i2c_block_data(self.address, self.mode, 2)

            # 转换为光照强度值
            # BH1750输出格式: (data[0] << 8 | data[1]) / 1.2
            light_level = (data[0] << 8 | data[1]) / 1.2

            # 数据验证（合理范围: 0-65535 lux）
            if 0 <= light_level <= 65535:
                return round(light_level, 1)
            else:
                logger.error(f"BH1750光照值超出范围: {light_level}")
                return None

        except Exception as e:
            logger.error(f"BH1750读取失败: {e}")
            return None

    def _read_simulated(self) -> Optional[float]:
        """
        生成模拟光照数据（已禁用）

        Returns:
            None: 无真实传感器时返回空值
        """
        # 不返回模拟数据，等待真实传感器
        return None

    def get_brightness_level(self) -> str:
        """
        根据光照强度返回亮度等级

        Returns:
            str: 亮度等级 (low/medium/high)
        """
        light_level = self.read()

        if light_level is None:
            return "medium"

        if light_level < 50:
            return "low"
        elif light_level < 200:
            return "medium"
        else:
            return "high"

    def get_recommended_brightness(self) -> int:
        """
        获取推荐的屏幕亮度百分比

        Returns:
            int: 推荐亮度 (0-100)
        """
        light_level = self.read()

        if light_level is None:
            return 60

        # 根据环境光照调节屏幕亮度
        if light_level < 50:
            return 30  # 暗环境，低亮度
        elif light_level < 200:
            return 60  # 一般光照，中等亮度
        else:
            return 100  # 强光环境，高亮度

    def get_status(self) -> dict:
        """
        获取传感器状态

        Returns:
            dict: 传感器状态信息
        """
        light_level = self.read()

        status = {
            'available': I2C_AVAILABLE and self.bus is not None,
            'address': f"0x{self.address:02X}",
            'bus': self.bus_num,
            'light_level': light_level,
            'brightness_level': self.get_brightness_level(),
            'recommended_brightness': self.get_recommended_brightness(),
            'last_read_time': self.last_read_time,
            'mode': 'hardware' if (I2C_AVAILABLE and self.bus is not None) else 'simulated'
        }

        # 光照评估
        if light_level is not None:
            status['light_condition'] = self._evaluate_light_condition(light_level)

        return status

    def _evaluate_light_condition(self, light_level: float) -> str:
        """
        评估光照条件

        Args:
            light_level: 光照强度

        Returns:
            str: 光照条件描述
        """
        if light_level < 10:
            return "极暗"
        elif light_level < 50:
            return "较暗"
        elif light_level < 200:
            return "适中"
        elif light_level < 500:
            return "明亮"
        else:
            return "强光"

    def is_available(self) -> bool:
        """
        检查传感器是否可用

        Returns:
            bool: 是否可用
        """
        return I2C_AVAILABLE and self.bus is not None

    def close(self):
        """关闭传感器"""
        self._power_down()
        if self.bus is not None:
            try:
                self.bus.close()
                logger.info("BH1750传感器已关闭")
            except Exception as e:
                logger.error(f"BH1750关闭失败: {e}")

    def __del__(self):
        """析构函数"""
        self.close()
