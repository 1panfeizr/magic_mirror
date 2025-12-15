"""
百度天气API服务
获取实时天气和未来天气预报
"""
import logging
import requests
from typing import Optional, Dict, Any
from datetime import datetime

logger = logging.getLogger('mirror.services.weather')


class WeatherService:
    """百度天气API服务类"""

    def __init__(self, api_key: str, city: str = "青岛", cache_duration: int = 300):
        """
        初始化天气服务

        Args:
            api_key: 百度天气API密钥
            city: 城市名称，默认青岛
            cache_duration: 缓存时长（秒），默认300秒（5分钟）
        """
        self.api_key = api_key
        self.city = city
        self.base_url = "http://api.map.baidu.com/weather/v1/"
        self.cache = {}  # 缓存天气数据
        self.cache_time = None
        self.cache_duration = cache_duration

        logger.info(f"初始化百度天气服务: 城市={city}, 缓存时长={cache_duration}秒")

    def get_weather(self, district_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        获取天气信息

        Args:
            district_id: 区县ID，如果不提供则使用"370200"(青岛市行政区划代码)

        Returns:
            dict: 天气信息，包含now(实时)和forecasts(预报)
        """
        # 检查缓存
        if self._is_cache_valid():
            logger.debug("使用缓存的天气数据")
            return self.cache

        try:
            # 青岛默认使用行政区划代码370200
            default_district_id = "370200" if self.city == "青岛" else self.city

            params = {
                'district_id': district_id if district_id else default_district_id,
                'data_type': 'all',  # 获取实时天气和预报
                'ak': self.api_key
            }

            logger.info(f"请求百度天气API: {self.city}")
            response = requests.get(self.base_url, params=params, timeout=10)
            response.raise_for_status()

            data = response.json()

            if data.get('status') == 0:
                result = data.get('result', {})
                weather_data = self._parse_weather_data(result)

                # 更新缓存
                self.cache = weather_data
                self.cache_time = datetime.now()

                logger.info(f"天气数据获取成功: {self.city}")
                return weather_data
            else:
                logger.error(f"百度天气API返回错误: {data.get('message')}")
                return None

        except requests.exceptions.RequestException as e:
            logger.error(f"请求百度天气API失败: {e}")
            return None
        except Exception as e:
            logger.error(f"解析天气数据失败: {e}")
            return None

    def _parse_weather_data(self, result: Dict) -> Dict[str, Any]:
        """
        解析百度天气API返回的数据

        Args:
            result: API返回的result字段

        Returns:
            dict: 格式化的天气数据
        """
        now = result.get('now', {})
        forecasts = result.get('forecasts', [])
        location = result.get('location', {})

        return {
            'location': {
                'country': location.get('country', '中国'),
                'province': location.get('province', ''),
                'city': location.get('city', self.city),
                'name': location.get('name', self.city)
            },
            'now': {
                'temp': now.get('temp', '--'),  # 当前温度
                'feels_like': now.get('feels_like', '--'),  # 体感温度
                'text': now.get('text', '未知'),  # 天气描述
                'wind_class': now.get('wind_class', '--'),  # 风力等级
                'wind_dir': now.get('wind_dir', '--'),  # 风向
                'humidity': now.get('rh', '--'),  # 相对湿度
                'pressure': now.get('pres', '--'),  # 气压
                'uptime': now.get('uptime', '')  # 数据更新时间
            },
            'forecasts': [
                {
                    'date': f.get('date', ''),
                    'week': f.get('week', ''),
                    'text_day': f.get('text_day', ''),  # 白天天气
                    'text_night': f.get('text_night', ''),  # 夜间天气
                    'high': f.get('high', '--'),  # 最高温度
                    'low': f.get('low', '--'),  # 最低温度
                    'wc_day': f.get('wc_day', '--'),  # 白天风力
                    'wd_day': f.get('wd_day', '--'),  # 白天风向
                    'wc_night': f.get('wc_night', '--'),  # 夜间风力
                    'wd_night': f.get('wd_night', '--')  # 夜间风向
                }
                for f in forecasts
            ],
            'updated_at': datetime.now().isoformat()
        }

    def _is_cache_valid(self) -> bool:
        """
        检查缓存是否有效

        Returns:
            bool: 缓存是否有效
        """
        if not self.cache or not self.cache_time:
            return False

        elapsed = (datetime.now() - self.cache_time).total_seconds()
        return elapsed < self.cache_duration

    def get_weather_summary(self) -> str:
        """
        获取天气摘要（简短描述）

        Returns:
            str: 天气摘要，如"北京 晴 25°C"
        """
        weather = self.get_weather()
        if not weather:
            return "天气数据获取失败"

        location = weather['location']['city']
        now = weather['now']
        return f"{location} {now['text']} {now['temp']}°C"

    def get_status(self) -> Dict[str, Any]:
        """
        获取服务状态

        Returns:
            dict: 服务状态信息
        """
        return {
            'available': bool(self.api_key),
            'city': self.city,
            'cache_valid': self._is_cache_valid(),
            'last_update': self.cache_time.isoformat() if self.cache_time else None
        }

    def set_city(self, city: str):
        """
        设置城市

        Args:
            city: 城市名称
        """
        if city != self.city:
            self.city = city
            self.cache = {}  # 清空缓存
            self.cache_time = None
            logger.info(f"城市已更改为: {city}")
