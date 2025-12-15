"""
扬声器驱动
使用 Edge TTS（微软Azure TTS）进行文本转语音播报
完全免费，无配额限制，音质优秀
"""
import logging
import tempfile
import os
import asyncio
import threading
from queue import Queue, Empty

logger = logging.getLogger('mirror.sensors.speaker')

# 尝试导入 edge-tts
try:
    import edge_tts
    EDGE_TTS_AVAILABLE = True
except ImportError:
    EDGE_TTS_AVAILABLE = False
    logger.warning("Edge TTS未安装，请运行: pip install edge-tts")

# 尝试导入pygame用于音频播放
try:
    import pygame
    PYGAME_AVAILABLE = True
except ImportError:
    PYGAME_AVAILABLE = False
    logger.warning("pygame未安装，请运行: pip install pygame")


class Speaker:
    """扬声器类（Edge TTS）"""

    def __init__(
        self,
        voice: str = "zh-CN-XiaoxiaoNeural",  # 默认中文女声（晓晓）
        rate: str = "+0%",      # 语速：-50% 到 +100%
        volume: str = "+0%",    # 音量：-50% 到 +50%
        pitch: str = "+0Hz"     # 音调：-50Hz 到 +50Hz
    ):
        """
        初始化扬声器（Edge TTS）

        Args:
            voice: 语音名称
                - zh-CN-XiaoxiaoNeural: 晓晓（女声，温柔）
                - zh-CN-YunxiNeural: 云希（男声，温暖）
                - zh-CN-YunjianNeural: 云健（男声，成熟）
                - zh-CN-XiaoyiNeural: 晓伊（女声，可爱）
                - zh-CN-YunyangNeural: 云扬（男声，新闻播音）
            rate: 语速调整（如 "+10%" 或 "-20%"）
            volume: 音量调整（如 "+10%" 或 "-20%"）
            pitch: 音调调整（如 "+10Hz" 或 "-10Hz"）
        """
        self.voice = voice
        self.rate = rate
        self.volume = volume
        self.pitch = pitch

        # 播放队列和工作线程
        self.play_queue = Queue()
        self.worker_thread = None
        self.should_stop = False

        logger.info(f"初始化Edge TTS扬声器: voice={voice}, rate={rate}, volume={volume}, pitch={pitch}")

        if not EDGE_TTS_AVAILABLE:
            logger.warning("Edge TTS不可用，TTS功能将被禁用")
        elif not PYGAME_AVAILABLE:
            logger.warning("pygame不可用，TTS功能将被禁用")
        else:
            logger.info("Edge TTS客户端初始化成功（完全免费，无配额限制）")
            # 启动播放工作线程
            self._start_worker()

    def _start_worker(self):
        """启动播放工作线程"""
        if self.worker_thread is None or not self.worker_thread.is_alive():
            self.should_stop = False
            self.worker_thread = threading.Thread(target=self._play_worker, daemon=True)
            self.worker_thread.start()
            logger.info("TTS播放工作线程已启动")

    def _play_worker(self):
        """播放工作线程：从队列中取出文本并播放"""
        while not self.should_stop:
            try:
                # 从队列获取文本（超时1秒）
                text, block_event = self.play_queue.get(timeout=1)

                # 异步合成并播放
                self._sync_speak(text)

                # 如果是阻塞模式，设置事件通知完成
                if block_event:
                    block_event.set()

            except Empty:
                continue
            except Exception as e:
                logger.error(f"播放工作线程错误: {e}")

    def _sync_speak(self, text: str) -> bool:
        """
        同步方式调用异步的 edge-tts（内部使用）

        Args:
            text: 要朗读的文本

        Returns:
            bool: 是否成功播放
        """
        try:
            # 创建新的事件循环
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

            # 运行异步TTS
            result = loop.run_until_complete(self._async_speak(text))

            loop.close()
            return result

        except Exception as e:
            logger.error(f"Edge TTS播报失败: {e}")
            return False

    async def _async_speak(self, text: str) -> bool:
        """
        异步调用 Edge TTS 并播放（内部使用）

        Args:
            text: 要朗读的文本

        Returns:
            bool: 是否成功播放
        """
        try:
            logger.info(f"Edge TTS播报: {text[:50]}{'...' if len(text) > 50 else ''}")

            # 创建临时文件
            with tempfile.NamedTemporaryFile(delete=False, suffix='.mp3') as temp_file:
                temp_path = temp_file.name

            # 创建 TTS 通信对象
            communicate = edge_tts.Communicate(
                text,
                voice=self.voice,
                rate=self.rate,
                volume=self.volume,
                pitch=self.pitch
            )

            # 保存音频文件
            await communicate.save(temp_path)

            # 使用 pygame 播放
            if PYGAME_AVAILABLE:
                # 初始化 pygame mixer（如果尚未初始化）
                if not pygame.mixer.get_init():
                    pygame.mixer.init()

                pygame.mixer.music.load(temp_path)
                pygame.mixer.music.play()

                # 等待播放完成
                while pygame.mixer.music.get_busy():
                    await asyncio.sleep(0.1)

                logger.debug(f"播报完成: {text[:30]}...")
            else:
                logger.error("pygame不可用，无法播放音频")
                os.unlink(temp_path)
                return False

            # 删除临时文件
            try:
                os.unlink(temp_path)
            except:
                pass

            return True

        except Exception as e:
            logger.error(f"Edge TTS异步播报失败: {e}")
            return False

    def speak(self, text: str, block: bool = True) -> bool:
        """
        朗读文本（使用 Edge TTS）

        Args:
            text: 要朗读的文本
            block: 是否阻塞等待播放完成

        Returns:
            bool: 是否成功加入播放队列
        """
        if not self.is_available():
            logger.warning(f"TTS不可用，无法播放: {text[:50]}...")
            return False

        try:
            # 创建阻塞事件（如果需要阻塞）
            block_event = threading.Event() if block else None

            # 加入播放队列
            self.play_queue.put((text, block_event))

            # 如果是阻塞模式，等待播放完成
            if block and block_event:
                block_event.wait(timeout=30)  # 最多等待30秒

            return True

        except Exception as e:
            logger.error(f"Edge TTS播报失败: {e}")
            return False

    def get_status(self) -> dict:
        """
        获取扬声器状态

        Returns:
            dict: 状态信息
        """
        return {
            'available': self.is_available(),
            'engine': 'edge_tts',
            'voice': self.voice,
            'rate': self.rate,
            'volume': self.volume,
            'pitch': self.pitch,
            'queue_size': self.play_queue.qsize()
        }

    def is_available(self) -> bool:
        """
        检查扬声器是否可用

        Returns:
            bool: 是否可用
        """
        return EDGE_TTS_AVAILABLE and PYGAME_AVAILABLE