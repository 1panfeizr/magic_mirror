"""
语音助手服务
集成语音识别、意图理解和语音播报功能
"""
import logging
from typing import Optional, Dict, Any
import threading
import re

logger = logging.getLogger('mirror.services.voice')


class VoiceAssistant:
    """智能语音助手"""

    def __init__(
        self,
        voice_recognizer=None,
        speaker=None,
        llm_chat=None,
        sensor_manager=None
    ):
        """
        初始化语音助手

        Args:
            voice_recognizer: 语音识别器
            speaker: 扬声器(TTS)
            llm_chat: LLM对话助手
            sensor_manager: 传感器管理器
        """
        self.voice_recognizer = voice_recognizer
        self.speaker = speaker
        self.llm_chat = llm_chat
        self.sensor_manager = sensor_manager

        # 语音播报队列
        import queue
        self.speech_queue = queue.Queue()
        self.speech_thread = None
        self._start_speech_worker()

        logger.info("语音助手初始化完成")

    def speak(self, text: str):
        """
        语音播报

        Args:
            text: 要播报的文本
        """
        if not self.speaker:
            logger.warning("扬声器未初始化，无法播报")
            return

        try:
            logger.info(f"播报: {text}")
            self.speaker.speak(text)
        except Exception as e:
            logger.error(f"语音播报失败: {e}")

    def get_status(self) -> Dict[str, Any]:
        """获取语音助手状态"""
        return {
            'voice_recognizer_available': self.voice_recognizer is not None,
            'speaker_available': self.speaker is not None,
            'llm_available': self.llm_chat is not None,
        }

    def recognize_audio(self, audio_data: bytes) -> Optional[str]:
        """
        识别音频数据（使用百度语音识别）

        Args:
            audio_data: 音频数据（PCM/WAV格式）

        Returns:
            str: 识别的文本，失败返回 None
        """
        try:
            if not self.voice_recognizer:
                logger.error("语音识别器未初始化")
                return None

            # 调用语音识别（自动选择：百度->Google->Sphinx）
            text = self.voice_recognizer.recognize_from_audio_data(
                audio_data,
                method='auto'  # 自动fallback：百度失败后尝试Google
            )

            if text:
                logger.info(f"语音识别成功: {text}")
                return text
            else:
                logger.warning("语音识别失败：未返回文本")
                return None

        except Exception as e:
            logger.error(f"音频识别失败: {e}")
            return None

    def stream_chat_with_voice(self, user_query: str, conversation_history: list = None):
        """
        流式对话生成器（边流式输出边语音播报）

        实现思路：
        1. 流式接收 AI 回复
        2. 按句子分割（。！？\n等标点）
        3. 每完成一句立即语音播报
        4. 同时 yield 给前端显示

        Args:
            user_query: 用户查询文本
            conversation_history: 对话历史记录

        Yields:
            dict: {'type': 'text', 'content': str} 或 {'type': 'error', 'content': str}
        """
        try:
            if not self.llm_chat:
                yield {'type': 'error', 'content': '对话功能暂不可用，请检查 DeepSeek API 配置。'}
                return

            # 获取传感器上下文数据
            health_context = None
            if self.sensor_manager:
                data = self.sensor_manager.read_all_sensors()
                health_context = {
                    'temperature': data.get('temperature'),
                    'humidity': data.get('humidity'),
                    'body_temp': data.get('body_temp'),
                    'emotion': data.get('emotion'),
                    'skin_score': data.get('skin_score')
                }

            # 缓冲区：收集流式文本
            text_buffer = ""
            # 句子分隔符（只匹配真正的句子结束符，排除序号中的点号）
            # 只匹配：中文句号、感叹号、问号、换行，不匹配英文点号和冒号
            sentence_endings = re.compile(r'([。！？\n]+)')

            logger.info(f"开始流式对话+语音播报: {user_query[:50]}...")

            # 调用 LLM 的流式对话
            for chunk in self.llm_chat.stream_chat(
                user_query,
                health_context=health_context,
                conversation_history=conversation_history
            ):
                # 1. 将文本片段发送给前端显示
                yield {'type': 'text', 'content': chunk}

                # 2. 添加到缓冲区
                text_buffer += chunk

                # 3. 检查是否有完整的句子
                sentences = sentence_endings.split(text_buffer)

                # 处理完整句子（除了最后一个不完整的部分）
                for i in range(0, len(sentences) - 1, 2):
                    if i + 1 < len(sentences):
                        # 句子 + 标点符号
                        sentence = sentences[i] + sentences[i + 1]
                        sentence = sentence.strip()

                        if sentence and len(sentence) > 3:  # 过滤太短的片段（如单独的"1"或"2"）
                            # 加入播报队列（不阻塞流式输出）
                            self._speak_async(sentence)

                # 保留最后一个不完整的部分
                if len(sentences) > 0:
                    text_buffer = sentences[-1]

            # 处理剩余的文本（最后不完整的句子）
            if text_buffer.strip():
                self._speak_async(text_buffer.strip())

            logger.info("流式对话+语音播报完成")

        except Exception as e:
            logger.error(f"流式对话+语音播报失败: {e}")
            yield {'type': 'error', 'content': f'对话出现错误: {str(e)}'}

    def _start_speech_worker(self):
        """启动语音播报工作线程"""
        if self.speech_thread is None or not self.speech_thread.is_alive():
            self.speech_thread = threading.Thread(target=self._speech_worker, daemon=True)
            self.speech_thread.start()
            logger.info("语音播报工作线程已启动")

    def _speech_worker(self):
        """语音播报工作线程（从队列中取文本并播报）"""
        while True:
            try:
                # 阻塞等待队列中的文本
                text = self.speech_queue.get()

                if text is None:  # 结束信号
                    break

                # 播报文本
                if self.speaker and self.speaker.is_available():
                    self.speaker.speak(text, block=True)
                    logger.debug(f"语音播报完成: {text[:30]}...")
                else:
                    logger.warning(f"扬声器不可用，跳过播报: {text[:30]}...")

                self.speech_queue.task_done()

            except Exception as e:
                logger.error(f"语音播报工作线程异常: {e}")

    def _speak_async(self, text: str):
        """
        异步语音播报（将文本加入队列）

        Args:
            text: 要播报的文本
        """
        try:
            # 去掉星号
            cleaned_text = text.replace('*', '')

            # 去掉emoji表情
            emoji_pattern = re.compile(
                "["
                u"\U0001F600-\U0001F64F"  # 表情符号
                u"\U0001F300-\U0001F5FF"  # 符号和象形文字
                u"\U0001F680-\U0001F6FF"  # 交通和地图符号
                u"\U0001F900-\U0001F9FF"  # 补充符号和象形文字
                u"\U00002702-\U000027B0"  # 杂项符号
                "]+", flags=re.UNICODE
            )
            cleaned_text = emoji_pattern.sub('', cleaned_text)

            # 将清理后的文本加入播报队列
            if cleaned_text.strip():
                self.speech_queue.put(cleaned_text)
                logger.debug(f"已加入播报队列: {cleaned_text[:30]}...")
        except Exception as e:
            logger.error(f"加入播报队列失败: {e}")