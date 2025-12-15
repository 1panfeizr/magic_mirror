"""
大模型对话模块
使用 DeepSeek API 进行智能对话和健康建议生成
"""
import logging
from typing import Optional, List, Dict
from openai import OpenAI

logger = logging.getLogger('mirror.ai.llm')


class LLMChat:
    """大模型对话助手"""

    def __init__(self, api_key: str, base_url: str = "https://api.deepseek.com", model: str = "deepseek-chat"):
        """
        初始化LLM对话助手

        Args:
            api_key: DeepSeek API密钥
            base_url: API基础URL
            model: 模型名称
        """
        self.api_key = api_key
        self.base_url = base_url
        self.model = model
        self.client = None
        self.conversation_history = []

        logger.info(f"初始化LLM对话助手: model={model}")

        if api_key:
            try:
                self.client = OpenAI(
                    api_key=api_key,
                    base_url=base_url
                )
                logger.info("DeepSeek客户端初始化成功")
            except Exception as e:
                logger.error(f"DeepSeek客户端初始化失败: {e}")
        else:
            logger.warning("未提供API密钥，LLM功能将不可用")


    def generate_health_suggestion(
        self,
        temperature: Optional[float] = None,
        humidity: Optional[float] = None,
        body_temp: Optional[float] = None,
        emotion: Optional[str] = None,
        skin_score: Optional[int] = None
    ) -> Optional[str]:
        """
        生成健康建议

        Args:
            temperature: 环境温度
            humidity: 环境湿度
            body_temp: 体温
            emotion: 情绪
            skin_score: 皮肤评分

        Returns:
            str: 健康建议
        """
        if not self.client:
            return self._generate_simple_suggestion(temperature, humidity, body_temp, emotion, skin_score)

        try:
            # 构建健康上下文
            context_parts = []

            if temperature is not None:
                context_parts.append(f"环境温度{temperature}°C")
            if humidity is not None:
                context_parts.append(f"环境湿度{humidity}%")
            if body_temp is not None:
                temp_status = "正常" if 36.0 <= body_temp <= 37.3 else ("偏高" if body_temp > 37.3 else "偏低")
                context_parts.append(f"体温{body_temp}°C({temp_status})")
            if emotion:
                emotion_cn = self._translate_emotion(emotion)
                context_parts.append(f"心情{emotion_cn}")
            if skin_score is not None:
                skin_level = "优秀" if skin_score >= 80 else ("良好" if skin_score >= 60 else "一般")
                context_parts.append(f"皮肤评分{skin_score}分({skin_level})")

            if not context_parts:
                context_parts.append("用户使用智能魔镜")

            context = "，".join(context_parts)

            # 构建prompt
            prompt = f"""你是一位专业的健康顾问。请根据以下数据给出科学、实用的健康建议：

{context}

            要求：
            1. 分条列举建议，使用"1. 2. 3."格式
            2. 每条建议包含：具体问题分析 + 实用建议 + 科学依据
            3. 数值异常时要说明健康风险和改善方法
            4. 建议要具体可执行，不要空洞的鼓励话
            5. 字数200-300字，确保信息全面
            6. 语气专业但不失温暖
            7. 可以适当使用emoji表情符号"""

            # 清空历史，单次对话
            self.conversation_history = [
                {
                    "role": "system",
                    "content": "你是一个专业的健康助手，擅长根据用户的健康数据提供详细实用的建议。"
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ]

            response = self.client.chat.completions.create(
                model=self.model,
                messages=self.conversation_history,
                max_tokens=500,  # 增加到 500 tokens 以支持 150 字的中文
                temperature=0.7
            )

            suggestion = response.choices[0].message.content.strip()
            logger.info(f"生成健康建议: {suggestion}")

            return suggestion

        except Exception as e:
            logger.error(f"生成健康建议失败: {e}")
            # 降级到简单规则引擎
            return self._generate_simple_suggestion(temperature, humidity, body_temp, emotion, skin_score)

    def _generate_simple_suggestion(
        self,
        temperature: Optional[float],
        humidity: Optional[float],
        body_temp: Optional[float],
        emotion: Optional[str],
        skin_score: Optional[int]
    ) -> str:
        """
        简单规则引擎生成建议（备用方案，Markdown格式）

        Returns:
            str: 健康建议（Markdown格式）
        """
        suggestions = []

        # 体温建议（Markdown格式）
        if body_temp:
            if body_temp > 37.5:
                suggestions.append(f"🌡️ 您的体温**{body_temp}°C**偏高，建议多喝温水休息。")
            elif body_temp < 36.0:
                suggestions.append(f"🌡️ 您的体温**{body_temp}°C**偏低，注意添加衣物保暖。")

        # 情绪建议
        if emotion in ['sad', 'angry']:
            emotion_cn = self._translate_emotion(emotion)
            suggestions.append(f"😊 检测到您心情**{emotion_cn}**，建议出门走走或听听音乐放松心情。")

        # 皮肤建议
        if skin_score and skin_score < 60:
            suggestions.append(f"✨ 皮肤状态评分**{skin_score}分**，建议多补水保湿，注意防晒。")

        # 环境建议
        if temperature and temperature > 28:
            suggestions.append(f"🌡️ 室温**{temperature}°C**较高，建议开启空调降温。")
        elif temperature and temperature < 18:
            suggestions.append(f"❄️ 室温**{temperature}°C**较低，建议开启暖气。")

        if humidity and humidity < 40:
            suggestions.append(f"💧 室内湿度**{humidity}%**偏低，建议使用加湿器，多喝水。")
        elif humidity and humidity > 70:
            suggestions.append(f"💨 室内湿度**{humidity}%**偏高，建议开窗通风。")

        # 如果没有特殊建议，给出通用建议
        if not suggestions:
            suggestions = [
                "😊 您好！您的体温和环境数据都很理想，这是保持健康的好基础。\n\n**环境方面**：室温**{temp}°C**非常舒适，湿度**{hum}%**也在合理范围，建议在室内使用加湿器或开窗通风，能有效降低感冒风险。\n\n**日常健康**：请继续保持规律作息，每天进行30分钟左右的户外活动，如散步，这对提升整体活力很有帮助。祝您健康愉快！".format(
                    temp=temperature if temperature else 22.5,
                    hum=humidity if humidity else 50
                ),
                "🌟 身体状况良好，各项指标正常。建议保持规律作息，多喝水。",
                "✨ 健康状态不错！继续保持良好的生活习惯。"
            ]

        import random
        result = "\n\n".join(suggestions[:3]) if len(suggestions) > 1 else suggestions[0]
        return result

    def _translate_emotion(self, emotion: str) -> str:
        """翻译情绪到中文"""
        emotion_map = {
            'happy': '愉快',
            'sad': '悲伤',
            'angry': '愤怒',
            'neutral': '平静',
            'surprised': '惊讶'
        }
        return emotion_map.get(emotion, emotion)

    def _build_system_message(self, health_context: Dict) -> str:
        """构建系统消息，包含健康上下文"""
        context_parts = []

        if health_context.get('temperature'):
            context_parts.append(f"环境温度: {health_context['temperature']}°C")
        if health_context.get('humidity'):
            context_parts.append(f"环境湿度: {health_context['humidity']}%")
        if health_context.get('body_temp'):
            context_parts.append(f"用户体温: {health_context['body_temp']}°C")
        if health_context.get('emotion'):
            emotion_cn = self._translate_emotion(health_context['emotion'])
            context_parts.append(f"用户情绪: {emotion_cn}")
        if health_context.get('skin_score'):
            context_parts.append(f"皮肤评分: {health_context['skin_score']}分")

        context_str = "，".join(context_parts) if context_parts else "暂无健康数据"

        return f"""你是一位专业的健康顾问。当前用户的健康数据如下：
{context_str}

要求：
1. 分点回答（1. 2. 3.）
2. 每点包含：数据分析 + 实用建议 + 科学依据
3. 建议要具体可执行
4. 可以适当使用emoji表情符号
5. 字数控制在200字左右"""

    def clear_history(self):
        """清空对话历史"""
        self.conversation_history = []
        logger.info("对话历史已清空")

    def get_status(self) -> dict:
        """
        获取LLM状态

        Returns:
            dict: 状态信息
        """
        return {
            'available': self.client is not None,
            'model': self.model,
            'api_configured': bool(self.api_key),
            'conversation_length': len(self.conversation_history)
        }

    def stream_chat(
        self,
        user_query: str,
        health_context: Dict = None,
        conversation_history: List[Dict] = None,
        max_tokens: int = 500,
        temperature: float = 0.7
    ):
        """
        流式对话生成器（支持 DeepSeek 流式响应）

        Args:
            user_query: 用户查询文本
            health_context: 健康上下文数据
            conversation_history: 对话历史记录
            max_tokens: 最大token数
            temperature: 温度参数(0-1)

        Yields:
            str: 逐个生成的文本片段
        """
        if not self.client:
            logger.error("DeepSeek客户端未初始化")
            yield "抱歉，AI功能暂不可用，请检查 API 配置。"
            return

        try:
            # 构建消息列表
            messages = []

            # 1. 系统提示（包含健康上下文）
            if health_context:
                system_message = self._build_system_message(health_context)
            else:
                system_message = """你是一个智能魔镜助手。

要求：
1. 回答要专业、实用、有科学依据
2. 如果需要，分点回答（1. 2. 3.）
3. 可以适当使用emoji表情符号
4. 字数控制在150字以内
5. 语气温和但专业"""

            messages.append({
                "role": "system",
                "content": system_message
            })

            # 2. 添加对话历史（如果有）
            if conversation_history:
                messages.extend(conversation_history)

            # 3. 添加当前用户查询
            messages.append({
                "role": "user",
                "content": user_query
            })

            logger.info(f"开始流式对话: {user_query[:50]}...")

            # 4. 调用 DeepSeek 流式 API
            stream = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
                stream=True  # 启用流式输出
            )

            # 5. 逐个 yield 生成的文本片段
            for chunk in stream:
                if chunk.choices[0].delta.content is not None:
                    content = chunk.choices[0].delta.content
                    yield content

            logger.info("流式对话完成")

        except Exception as e:
            logger.error(f"流式对话失败: {e}")
            yield f"抱歉，对话出现错误: {str(e)}"
