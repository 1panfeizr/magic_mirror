"""
语音识别模块
集成多种语音识别API和本地SpeechRecognition库
支持：百度语音识别（首选）、Google语音识别（备选）、Sphinx离线识别
"""
import logging
import json
import base64
from typing import Optional
import requests

logger = logging.getLogger('mirror.ai.voice')

# 尝试导入SpeechRecognition
try:
    import speech_recognition as sr
    SR_AVAILABLE = True
except ImportError:
    SR_AVAILABLE = False
    logger.warning("SpeechRecognition库未安装，语音识别功能受限")


class VoiceRecognizer:
    """语音识别器"""

    def __init__(self, voice_config: dict = None):
        """
        初始化语音识别器

        Args:
            voice_config: 语音API配置（支持火山引擎）
        """
        self.voice_config = voice_config or {}
        self.recognizer = None

        logger.info("初始化语音识别器...")

        if SR_AVAILABLE:
            self.recognizer = sr.Recognizer()
            # 调整识别灵敏度
            self.recognizer.energy_threshold = 300
            self.recognizer.dynamic_energy_threshold = True
            logger.info("SpeechRecognition初始化成功")

    def recognize_from_audio_data(self, audio_data: bytes, method: str = 'auto') -> Optional[str]:
        """
        从音频数据识别语音

        Args:
            audio_data: 音频数据 (WAV格式)
            method: 识别方法
                - 'auto': 自动选择（百度->Google->Sphinx）
                - 'baidu': 百度语音识别
                - 'google': Google语音识别
                - 'volcengine': 火山引擎
                - 'sphinx': 本地离线识别

        Returns:
            str: 识别的文本，失败返回None
        """
        if not SR_AVAILABLE:
            logger.error("SpeechRecognition不可用")
            return None

        try:
            # 将bytes转换为AudioData对象
            import io
            import wave

            # 读取WAV数据
            audio_io = io.BytesIO(audio_data)
            with wave.open(audio_io, 'rb') as wav_file:
                sample_rate = wav_file.getframerate()
                sample_width = wav_file.getsampwidth()
                audio_bytes = wav_file.readframes(wav_file.getnframes())

            audio = sr.AudioData(audio_bytes, sample_rate, sample_width)

            # 根据方法选择识别引擎
            if method == 'auto':
                # 自动选择：优先百度 -> Google -> Sphinx
                result = self._recognize_baidu_api(audio)
                if result:
                    logger.info("使用百度语音识别成功")
                    return result

                logger.warning("百度语音识别失败，尝试Google...")
                result = self._recognize_google(audio)
                if result:
                    logger.info("使用Google语音识别成功")
                    return result

                logger.warning("Google语音识别失败，尝试Sphinx...")
                return self._recognize_sphinx(audio)

            elif method in ('baidu', 'volcengine'):
                return self._recognize_baidu_api(audio)
            elif method == 'google':
                return self._recognize_google(audio)
            elif method == 'sphinx':
                return self._recognize_sphinx(audio)
            else:
                logger.error(f"未知的识别方法: {method}")
                return None

        except Exception as e:
            logger.error(f"语音识别失败: {e}")
            return None

    def _recognize_baidu_api(self, audio: 'sr.AudioData') -> Optional[str]:
        """
        使用百度语音识别API（免费5万次/天）

        Args:
            audio: 音频数据

        Returns:
            str: 识别结果
        """
        try:
            # 检查配置
            app_id = self.voice_config.get('BAIDU_APP_ID')
            api_key = self.voice_config.get('BAIDU_API_KEY')
            secret_key = self.voice_config.get('BAIDU_SECRET_KEY')

            if not all([app_id, api_key, secret_key]):
                logger.debug("百度语音API未配置，跳过")
                return None

            # 获取access_token
            token_url = "https://aip.baidubce.com/oauth/2.0/token"
            token_params = {
                'grant_type': 'client_credentials',
                'client_id': api_key,
                'client_secret': secret_key
            }

            token_response = requests.post(token_url, params=token_params, timeout=5)
            token_result = token_response.json()

            if 'access_token' not in token_result:
                logger.error("获取百度access_token失败")
                return None

            access_token = token_result['access_token']

            # 调用语音识别API
            asr_url = "https://vop.baidu.com/server_api"

            # 百度API只支持8000/16000Hz，需要重采样
            target_rate = 16000
            if audio.sample_rate != target_rate:
                logger.info(f"重采样音频: {audio.sample_rate}Hz -> {target_rate}Hz")
                # 使用AudioData的原始数据重采样
                import audioop
                import io
                import wave

                # 获取原始PCM数据
                raw_data = audio.get_raw_data()
                sample_width = audio.sample_width

                # 重采样
                resampled_data, _ = audioop.ratecv(
                    raw_data,
                    sample_width,
                    1,  # 单声道
                    audio.sample_rate,
                    target_rate,
                    None
                )

                # 创建新的WAV数据
                wav_buffer = io.BytesIO()
                with wave.open(wav_buffer, 'wb') as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(sample_width)
                    wf.setframerate(target_rate)
                    wf.writeframes(resampled_data)

                audio_data = wav_buffer.getvalue()
                actual_rate = target_rate
            else:
                audio_data = audio.get_wav_data()
                actual_rate = audio.sample_rate

            headers = {
                'Content-Type': 'application/json'
            }

            payload = {
                'format': 'wav',
                'rate': actual_rate,
                'channel': 1,
                'cuid': 'smart_mirror',
                'token': access_token,
                'speech': base64.b64encode(audio_data).decode('utf-8'),
                'len': len(audio_data)
            }

            response = requests.post(asr_url, json=payload, headers=headers, timeout=10)
            result = response.json()

            # 打印完整响应用于调试
            logger.debug(f"百度API响应: {result}")
            logger.info(f"音频数据大小: {len(audio_data)} bytes, 采样率: {actual_rate}Hz")

            # 解析百度返回结果
            if result.get('err_no') == 0 and 'result' in result:
                if result['result'] and len(result['result']) > 0:
                    text = result['result'][0]
                    logger.info(f"百度语音识别结果: {text}")
                    return text
                else:
                    logger.warning("百度未识别到文本")
                    return None
            else:
                err_no = result.get('err_no', 'unknown')
                error_msg = result.get('err_msg', '未知错误')
                logger.error(f"百度语音识别失败 [错误码:{err_no}]: {error_msg}")
                logger.error(f"完整响应: {result}")
                return None

        except Exception as e:
            logger.error(f"百度语音识别异常: {e}")
            return None

    def _recognize_google(self, audio: 'sr.AudioData') -> Optional[str]:
        """
        使用Google语音识别（免费）

        Args:
            audio: 音频数据

        Returns:
            str: 识别结果
        """
        try:
            # 使用中文识别
            text = self.recognizer.recognize_google(audio, language='zh-CN')
            logger.info(f"Google语音识别结果: {text}")
            return text

        except sr.UnknownValueError:
            logger.warning("Google语音识别无法理解音频")
            return None
        except sr.RequestError as e:
            logger.error(f"Google语音识别请求失败: {e}")
            return None
        except Exception as e:
            logger.error(f"Google语音识别异常: {e}")
            return None

    def _recognize_sphinx(self, audio: 'sr.AudioData') -> Optional[str]:
        """
        使用Sphinx离线识别（需要安装pocketsphinx）

        Args:
            audio: 音频数据

        Returns:
            str: 识别结果
        """
        try:
            text = self.recognizer.recognize_sphinx(audio)
            logger.info(f"Sphinx语音识别结果: {text}")
            return text

        except sr.UnknownValueError:
            logger.warning("Sphinx无法理解音频")
            return None
        except sr.RequestError as e:
            logger.error(f"Sphinx识别失败: {e}")
            return None
        except Exception as e:
            logger.error(f"Sphinx识别异常: {e}")
            return None

    def listen_and_recognize(self, microphone, duration: int = 5, method: str = 'volcengine') -> Optional[str]:
        """
        从麦克风监听并识别语音

        Args:
            microphone: 麦克风对象（需要有录音功能）
            duration: 录音时长(秒)
            method: 识别方法

        Returns:
            str: 识别的文本
        """
        if not SR_AVAILABLE:
            logger.error("SpeechRecognition不可用")
            return None

        try:
            logger.info(f"开始录音 {duration} 秒...")

            # 录音
            audio_data = microphone.record(duration)

            if audio_data is None:
                logger.error("录音失败")
                return None

            # 识别
            return self.recognize_from_audio_data(audio_data, method)

        except Exception as e:
            logger.error(f"监听识别失败: {e}")
            return None

    def detect_wake_word(self, text: str, wake_words: list = None) -> bool:
        """
        检测唤醒词

        Args:
            text: 识别的文本
            wake_words: 唤醒词列表

        Returns:
            bool: 是否检测到唤醒词
        """
        if not text:
            return False

        default_wake_words = ['魔镜', '小镜', '镜子', 'mirror']
        wake_words = wake_words or default_wake_words

        text_lower = text.lower()

        for wake_word in wake_words:
            if wake_word.lower() in text_lower:
                logger.info(f"检测到唤醒词: {wake_word}")
                return True

        return False

    def extract_command(self, text: str) -> Optional[str]:
        """
        从识别文本中提取命令

        Args:
            text: 识别的文本

        Returns:
            str: 命令类型 ('photo', 'temperature', 'suggestion', 'chat')
        """
        if not text:
            return None

        text_lower = text.lower()

        # 命令关键词映射
        commands = {
            'photo': ['拍照', '照相', '自拍', 'photo', 'selfie'],
            'temperature': ['体温', '温度', 'temperature'],
            'suggestion': ['建议', '健康', 'advice', 'suggestion'],
            'time': ['时间', '几点', 'time'],
            'weather': ['天气', 'weather'],
        }

        for cmd_type, keywords in commands.items():
            for keyword in keywords:
                if keyword in text_lower:
                    logger.info(f"识别到命令: {cmd_type} (关键词: {keyword})")
                    return cmd_type

        # 默认返回chat（对话）
        return 'chat'

    def get_status(self) -> dict:
        """
        获取语音识别器状态

        Returns:
            dict: 状态信息
        """
        return {
            'available': SR_AVAILABLE,
            'volcengine_configured': all([
                self.voice_config.get('VOLCENGINE_APP_ID'),
                self.voice_config.get('VOLCENGINE_ACCESS_TOKEN')
            ]),
            'recognizer': self.recognizer is not None
        }
