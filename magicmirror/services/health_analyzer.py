"""
健康数据分析服务
综合传感器数据和AI分析结果，提供健康评估和建议
"""
import logging
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta

logger = logging.getLogger('mirror.services.health')


class HealthAnalyzer:
    """健康数据分析器"""

    # 健康指标正常范围
    NORMAL_RANGES = {
        'body_temp': (36.0, 37.3),      # 体温正常范围 (°C)
        'temperature': (18.0, 26.0),     # 环境温度舒适范围 (°C)
        'humidity': (40.0, 70.0),        # 湿度舒适范围 (%)
        'skin_score': (60, 100),         # 皮肤评分正常范围
    }

    def __init__(self, llm_chat=None):
        """
        初始化健康分析器

        Args:
            llm_chat: LLM对话助手（用于生成个性化建议）
        """
        self.llm_chat = llm_chat
        logger.info("健康分析器初始化完成")

    def analyze_health_status(self, sensor_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        综合分析健康状态

        Args:
            sensor_data: 传感器数据字典

        Returns:
            dict: 健康分析结果
                {
                    'overall_score': 85,           # 综合健康评分 0-100
                    'body_status': 'good',         # 身体状态 (excellent/good/fair/poor)
                    'environment_status': 'good',  # 环境状态
                    'alerts': [],                  # 健康警报列表
                    'suggestions': [],             # 建议列表
                    'details': {...}               # 详细分析
                }
        """
        try:
            result = {
                'overall_score': 0,
                'body_status': 'unknown',
                'environment_status': 'unknown',
                'alerts': [],
                'suggestions': [],
                'details': {},
                'timestamp': datetime.now()
            }

            # 1. 分析体温
            body_temp_analysis = self._analyze_body_temperature(
                sensor_data.get('body_temp')
            )
            result['details']['body_temp'] = body_temp_analysis
            if body_temp_analysis.get('alert'):
                result['alerts'].append(body_temp_analysis['alert'])
            if body_temp_analysis.get('suggestion'):
                result['suggestions'].append(body_temp_analysis['suggestion'])

            # 2. 分析情绪
            emotion_analysis = self._analyze_emotion(
                sensor_data.get('emotion')
            )
            result['details']['emotion'] = emotion_analysis
            if emotion_analysis.get('suggestion'):
                result['suggestions'].append(emotion_analysis['suggestion'])

            # 3. 分析皮肤状态
            skin_analysis = self._analyze_skin(
                sensor_data.get('skin_score')
            )
            result['details']['skin'] = skin_analysis
            if skin_analysis.get('suggestion'):
                result['suggestions'].append(skin_analysis['suggestion'])

            # 4. 分析环境舒适度
            env_analysis = self._analyze_environment(
                sensor_data.get('temperature'),
                sensor_data.get('humidity'),
                sensor_data.get('light_level')
            )
            result['details']['environment'] = env_analysis
            result['environment_status'] = env_analysis['status']
            if env_analysis.get('suggestions'):
                result['suggestions'].extend(env_analysis['suggestions'])

            # 5. 计算综合评分
            result['overall_score'] = self._calculate_overall_score(result['details'])

            # 6. 确定整体身体状态
            result['body_status'] = self._determine_body_status(result['overall_score'])

            logger.info(f"健康分析完成: 综合评分={result['overall_score']}, "
                       f"状态={result['body_status']}")

            return result

        except Exception as e:
            logger.error(f"健康分析失败: {e}")
            return {
                'overall_score': 0,
                'body_status': 'unknown',
                'environment_status': 'unknown',
                'alerts': [f'分析失败: {str(e)}'],
                'suggestions': [],
                'details': {},
                'timestamp': datetime.now()
            }

    def _analyze_body_temperature(self, body_temp: Optional[float]) -> Dict[str, Any]:
        """分析体温"""
        if body_temp is None:
            return {'status': 'unknown', 'score': 50}

        min_temp, max_temp = self.NORMAL_RANGES['body_temp']

        if min_temp <= body_temp <= max_temp:
            return {
                'status': 'normal',
                'score': 100,
                'value': body_temp,
                'message': '体温正常'
            }
        elif body_temp > max_temp:
            severity = 'high' if body_temp > 37.5 else 'moderate'
            return {
                'status': 'high',
                'severity': severity,
                'score': max(0, 100 - (body_temp - max_temp) * 30),
                'value': body_temp,
                'alert': f'体温偏高 ({body_temp:.1f}°C)',
                'suggestion': '体温偏高，建议多喝水休息，如持续发热请就医'
            }
        else:  # body_temp < min_temp
            return {
                'status': 'low',
                'score': max(0, 100 - (min_temp - body_temp) * 30),
                'value': body_temp,
                'alert': f'体温偏低 ({body_temp:.1f}°C)',
                'suggestion': '体温偏低，注意保暖'
            }

    def _analyze_emotion(self, emotion: Optional[str]) -> Dict[str, Any]:
        """分析情绪状态"""
        if not emotion:
            return {'status': 'unknown', 'score': 50}

        emotion_scores = {
            'happy': 100,
            'neutral': 70,
            'surprised': 60,
            'sad': 40,
            'angry': 30
        }

        emotion_suggestions = {
            'happy': '心情愉快，继续保持！',
            'neutral': '心情平静，适合专注工作',
            'surprised': '情绪波动，注意调节',
            'sad': '心情低落，建议出门走走或听听音乐放松',
            'angry': '情绪不佳，深呼吸放松，避免冲动决策'
        }

        score = emotion_scores.get(emotion, 50)
        suggestion = emotion_suggestions.get(emotion, '')

        return {
            'status': emotion,
            'score': score,
            'suggestion': suggestion if score < 70 else None
        }

    def _analyze_skin(self, skin_score: Optional[int]) -> Dict[str, Any]:
        """分析皮肤状态"""
        if skin_score is None:
            return {'status': 'unknown', 'score': 50}

        if skin_score >= 80:
            status = 'excellent'
            message = '皮肤状态极佳'
            suggestion = None
        elif skin_score >= 60:
            status = 'good'
            message = '皮肤状态良好'
            suggestion = '建议多补水，保持规律作息'
        elif skin_score >= 40:
            status = 'fair'
            message = '皮肤状态一般'
            suggestion = '皮肤偏干，建议使用保湿产品，多喝水'
        else:
            status = 'poor'
            message = '皮肤状态欠佳'
            suggestion = '建议注意补水保湿，保证充足睡眠，必要时咨询皮肤科医生'

        return {
            'status': status,
            'score': skin_score,
            'message': message,
            'suggestion': suggestion
        }

    def _analyze_environment(
        self,
        temperature: Optional[float],
        humidity: Optional[float],
        light_level: Optional[float]
    ) -> Dict[str, Any]:
        """分析环境舒适度"""
        suggestions = []
        scores = []

        # 分析温度
        if temperature is not None:
            min_temp, max_temp = self.NORMAL_RANGES['temperature']
            if temperature < min_temp:
                suggestions.append(f'环境温度较低({temperature:.1f}°C)，建议开启暖气')
                temp_score = max(0, 100 - (min_temp - temperature) * 5)
            elif temperature > max_temp:
                suggestions.append(f'环境温度较高({temperature:.1f}°C)，建议开启空调')
                temp_score = max(0, 100 - (temperature - max_temp) * 5)
            else:
                temp_score = 100
            scores.append(temp_score)

        # 分析湿度
        if humidity is not None:
            min_hum, max_hum = self.NORMAL_RANGES['humidity']
            if humidity < min_hum:
                suggestions.append(f'空气干燥({humidity:.1f}%)，建议使用加湿器')
                hum_score = max(0, 100 - (min_hum - humidity) * 2)
            elif humidity > max_hum:
                suggestions.append(f'湿度偏高({humidity:.1f}%)，建议通风除湿')
                hum_score = max(0, 100 - (humidity - max_hum) * 2)
            else:
                hum_score = 100
            scores.append(hum_score)

        # 分析光照
        if light_level is not None:
            if light_level < 50:
                suggestions.append(f'光线较暗({light_level:.0f} lux)，建议开灯')
                light_score = 60
            elif light_level > 1000:
                suggestions.append(f'光线过强({light_level:.0f} lux)，建议拉窗帘')
                light_score = 70
            else:
                light_score = 100
            scores.append(light_score)

        # 计算环境综合评分
        env_score = sum(scores) / len(scores) if scores else 50

        # 确定环境状态
        if env_score >= 80:
            status = 'excellent'
        elif env_score >= 60:
            status = 'good'
        elif env_score >= 40:
            status = 'fair'
        else:
            status = 'poor'

        return {
            'status': status,
            'score': int(env_score),
            'suggestions': suggestions,
            'details': {
                'temperature': temperature,
                'humidity': humidity,
                'light_level': light_level
            }
        }

    def _calculate_overall_score(self, details: Dict[str, Any]) -> int:
        """
        计算综合健康评分

        权重分配：
        - 体温: 30%
        - 情绪: 25%
        - 皮肤: 20%
        - 环境: 25%
        """
        try:
            weights = {
                'body_temp': 0.30,
                'emotion': 0.25,
                'skin': 0.20,
                'environment': 0.25
            }

            total_score = 0
            total_weight = 0

            for key, weight in weights.items():
                if key in details and 'score' in details[key]:
                    total_score += details[key]['score'] * weight
                    total_weight += weight

            # 归一化到0-100
            if total_weight > 0:
                final_score = int(total_score / total_weight)
            else:
                final_score = 50  # 默认中等评分

            return max(0, min(100, final_score))

        except Exception as e:
            logger.error(f"计算综合评分失败: {e}")
            return 50

    def _determine_body_status(self, overall_score: int) -> str:
        """根据综合评分确定身体状态"""
        if overall_score >= 85:
            return 'excellent'
        elif overall_score >= 70:
            return 'good'
        elif overall_score >= 50:
            return 'fair'
        else:
            return 'poor'

    def generate_personalized_suggestion(
        self,
        sensor_data: Dict[str, Any],
        user_history: Optional[List[Dict]] = None
    ) -> Optional[str]:
        """
        生成个性化健康建议（使用LLM）

        Args:
            sensor_data: 当前传感器数据
            user_history: 用户历史数据（可选）

        Returns:
            str: 个性化建议
        """
        if not self.llm_chat:
            logger.warning("LLM未初始化，无法生成个性化建议")
            return None

        try:
            suggestion = self.llm_chat.generate_health_suggestion(
                temperature=sensor_data.get('temperature'),
                humidity=sensor_data.get('humidity'),
                body_temp=sensor_data.get('body_temp'),
                emotion=sensor_data.get('emotion'),
                skin_score=sensor_data.get('skin_score')
            )

            return suggestion

        except Exception as e:
            logger.error(f"生成个性化建议失败: {e}")
            return None
