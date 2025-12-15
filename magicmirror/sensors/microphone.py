"""
麦克风驱动
使用pyaudio进行音频采集，用于语音识别
"""
import logging
import wave
import numpy as np
from typing import Optional
from pathlib import Path

logger = logging.getLogger('mirror.sensors.microphone')

# 尝试导入pyaudio
try:
    import pyaudio
    PYAUDIO_AVAILABLE = True
except ImportError:
    PYAUDIO_AVAILABLE = False
    logger.warning("pyaudio库未安装，麦克风将不可用")


class Microphone:
    """麦克风类"""

    def __init__(
        self,
        device_index: Optional[int] = None,
        sample_rate: int = 16000,
        channels: int = 1,
        chunk_size: int = 1024,
        format_type: int = None
    ):
        """
        初始化麦克风

        Args:
            device_index: 麦克风设备索引 (None表示使用默认设备)
            sample_rate: 采样率 (Hz)
            channels: 声道数 (1=单声道, 2=立体声)
            chunk_size: 每次读取的帧数
            format_type: 音频格式 (默认为pyaudio.paInt16)
        """
        self.device_index = device_index
        self.sample_rate = sample_rate
        self.channels = channels
        self.chunk_size = chunk_size

        if PYAUDIO_AVAILABLE:
            self.format_type = format_type or pyaudio.paInt16
            self.audio: Optional[pyaudio.PyAudio] = None
            self.stream: Optional[pyaudio.Stream] = None
            logger.info(f"初始化麦克风: sample_rate={sample_rate}, channels={channels}")
        else:
            self.format_type = None
            self.audio = None
            self.stream = None
            logger.warning("pyaudio不可用，麦克风功能将被禁用")

    def open(self) -> bool:
        """
        打开麦克风

        Returns:
            bool: 是否成功打开
        """
        if not PYAUDIO_AVAILABLE:
            logger.error("pyaudio不可用，无法打开麦克风")
            return False

        try:
            self.audio = pyaudio.PyAudio()

            # 打开音频流
            self.stream = self.audio.open(
                format=self.format_type,
                channels=self.channels,
                rate=self.sample_rate,
                input=True,
                input_device_index=self.device_index,
                frames_per_buffer=self.chunk_size
            )

            logger.info("麦克风打开成功")
            return True

        except Exception as e:
            logger.error(f"打开麦克风失败: {e}")
            return False

    def read(self, num_frames: Optional[int] = None) -> Optional[bytes]:
        """
        读取音频数据

        Args:
            num_frames: 读取的帧数 (None表示使用chunk_size)

        Returns:
            bytes: 音频数据 或 None
        """
        if self.stream is None:
            logger.warning("麦克风未打开")
            return None

        try:
            frames = num_frames or self.chunk_size
            data = self.stream.read(frames, exception_on_overflow=False)
            return data

        except Exception as e:
            logger.error(f"读取麦克风数据失败: {e}")
            return None

    def record(self, duration: float, save_path: Optional[str] = None) -> Optional[bytes]:
        """
        录制指定时长的音频

        Args:
            duration: 录制时长(秒)
            save_path: 保存路径 (可选，如果提供则保存为WAV文件)

        Returns:
            bytes: 音频数据 或 None
        """
        if self.stream is None:
            logger.warning("麦克风未打开")
            return None

        try:
            # 计算需要录制的帧数
            num_frames = int(self.sample_rate / self.chunk_size * duration)

            logger.info(f"开始录音 {duration}秒...")
            frames = []

            for _ in range(num_frames):
                data = self.read()
                if data:
                    frames.append(data)

            audio_data = b''.join(frames)
            logger.info(f"录音完成，共 {len(audio_data)} 字节")

            # 如果提供了保存路径，保存为WAV文件
            if save_path:
                self.save_wav(audio_data, save_path)

            return audio_data

        except Exception as e:
            logger.error(f"录音失败: {e}")
            return None

    def save_wav(self, audio_data: bytes, file_path: str):
        """
        保存音频数据为WAV文件

        Args:
            audio_data: 音频数据
            file_path: 文件路径
        """
        try:
            # 确保目录存在
            Path(file_path).parent.mkdir(parents=True, exist_ok=True)

            with wave.open(file_path, 'wb') as wf:
                wf.setnchannels(self.channels)
                wf.setsampwidth(self.audio.get_sample_size(self.format_type))
                wf.setframerate(self.sample_rate)
                wf.writeframes(audio_data)

            logger.info(f"音频已保存到: {file_path}")

        except Exception as e:
            logger.error(f"保存音频文件失败: {e}")

    def get_audio_level(self) -> float:
        """
        获取当前音频音量级别

        Returns:
            float: 音量级别 (0-1)
        """
        if self.stream is None:
            return 0.0

        try:
            data = self.read()
            if data is None:
                return 0.0

            # 转换为numpy数组并计算RMS
            audio_array = np.frombuffer(data, dtype=np.int16)
            rms = np.sqrt(np.mean(audio_array.astype(float) ** 2))

            # 归一化到0-1范围
            normalized = min(rms / 32768.0, 1.0)
            return normalized

        except Exception as e:
            logger.error(f"获取音频级别失败: {e}")
            return 0.0

    def detect_speech(self, threshold: float = 0.02, duration: float = 1.0) -> bool:
        """
        检测是否有语音活动

        Args:
            threshold: 音量阈值
            duration: 检测时长(秒)

        Returns:
            bool: 是否检测到语音
        """
        if self.stream is None:
            return False

        try:
            num_samples = int(duration / (self.chunk_size / self.sample_rate))

            for _ in range(num_samples):
                level = self.get_audio_level()
                if level > threshold:
                    logger.debug(f"检测到语音活动: 音量={level:.3f}")
                    return True

            return False

        except Exception as e:
            logger.error(f"语音检测失败: {e}")
            return False

    def get_device_info(self) -> dict:
        """
        获取音频设备信息

        Returns:
            dict: 设备信息
        """
        if not PYAUDIO_AVAILABLE or self.audio is None:
            return {}

        try:
            if self.device_index is not None:
                info = self.audio.get_device_info_by_index(self.device_index)
            else:
                info = self.audio.get_default_input_device_info()

            return {
                'name': info.get('name', 'Unknown'),
                'index': info.get('index', -1),
                'max_channels': info.get('maxInputChannels', 0),
                'default_sample_rate': info.get('defaultSampleRate', 0),
            }

        except Exception as e:
            logger.error(f"获取设备信息失败: {e}")
            return {}

    def list_devices(self) -> list:
        """
        列出所有可用的音频输入设备

        Returns:
            list: 设备列表
        """
        if not PYAUDIO_AVAILABLE:
            return []

        try:
            audio = pyaudio.PyAudio()
            devices = []

            for i in range(audio.get_device_count()):
                info = audio.get_device_info_by_index(i)
                if info.get('maxInputChannels', 0) > 0:
                    devices.append({
                        'index': i,
                        'name': info.get('name', 'Unknown'),
                        'channels': info.get('maxInputChannels', 0),
                        'sample_rate': info.get('defaultSampleRate', 0),
                    })

            audio.terminate()
            return devices

        except Exception as e:
            logger.error(f"列出设备失败: {e}")
            return []

    def get_status(self) -> dict:
        """
        获取麦克风状态

        Returns:
            dict: 状态信息
        """
        return {
            'available': PYAUDIO_AVAILABLE,
            'is_open': self.stream is not None and self.stream.is_active(),
            'sample_rate': self.sample_rate,
            'channels': self.channels,
            'device_info': self.get_device_info(),
        }

    def is_available(self) -> bool:
        """
        检查麦克风是否可用

        Returns:
            bool: 是否可用
        """
        return PYAUDIO_AVAILABLE

    def close(self):
        """关闭麦克风"""
        if self.stream is not None:
            try:
                self.stream.stop_stream()
                self.stream.close()
                logger.info("麦克风流已关闭")
            except Exception as e:
                logger.error(f"关闭麦克风流失败: {e}")

        if self.audio is not None:
            try:
                self.audio.terminate()
                logger.info("PyAudio已终止")
            except Exception as e:
                logger.error(f"终止PyAudio失败: {e}")

    def __enter__(self):
        """上下文管理器入口"""
        self.open()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器退出"""
        self.close()

    def __del__(self):
        """析构函数"""
        self.close()
