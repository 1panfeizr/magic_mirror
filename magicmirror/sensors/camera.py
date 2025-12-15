"""
摄像头传感器驱动
使用OpenCV采集摄像头视频流
"""
import cv2
import numpy as np
import logging
from typing import Optional, Tuple

logger = logging.getLogger('mirror.sensors.camera')


class Camera:
    """摄像头传感器类"""

    def __init__(self, device_id: int = 0, width: int = 640, height: int = 480, fps: int = 30):
        """
        初始化摄像头

        Args:
            device_id: 摄像头设备ID (默认0表示/dev/video0)
            width: 视频宽度
            height: 视频高度
            fps: 帧率
        """
        self.device_id = device_id
        self.width = width
        self.height = height
        self.fps = fps
        self.cap: Optional[cv2.VideoCapture] = None
        self.is_opened = False

        logger.info(f"初始化摄像头: device={device_id}, resolution={width}x{height}, fps={fps}")

    def open(self) -> bool:
        """
        打开摄像头

        Returns:
            bool: 是否成功打开
        """
        try:
            self.cap = cv2.VideoCapture(self.device_id)

            if not self.cap.isOpened():
                logger.error(f"无法打开摄像头设备 {self.device_id}")
                return False

            # 设置摄像头参数
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
            self.cap.set(cv2.CAP_PROP_FPS, self.fps)

            # 预热摄像头（读取并丢弃前几帧）
            for _ in range(5):
                self.cap.read()

            self.is_opened = True
            logger.info("摄像头打开成功")
            return True

        except Exception as e:
            logger.error(f"打开摄像头失败: {e}")
            return False

    def read(self) -> Tuple[bool, Optional[np.ndarray]]:
        """
        读取一帧图像

        Returns:
            tuple: (是否成功, 图像数据ndarray)
        """
        if not self.is_opened or self.cap is None:
            logger.warning("摄像头未打开")
            return False, None

        try:
            ret, frame = self.cap.read()
            if not ret:
                logger.warning("读取摄像头帧失败")
                return False, None

            return True, frame

        except Exception as e:
            logger.error(f"读取摄像头数据异常: {e}")
            return False, None

    def release(self):
        """释放摄像头资源"""
        if self.cap is not None:
            self.cap.release()
            self.is_opened = False
            logger.info("摄像头已释放")

    def get_properties(self) -> dict:
        """
        获取摄像头属性

        Returns:
            dict: 摄像头当前属性
        """
        if not self.is_opened or self.cap is None:
            return {}

        try:
            return {
                'width': int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                'height': int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
                'fps': int(self.cap.get(cv2.CAP_PROP_FPS)),
                'brightness': int(self.cap.get(cv2.CAP_PROP_BRIGHTNESS)),
                'contrast': int(self.cap.get(cv2.CAP_PROP_CONTRAST)),
                'saturation': int(self.cap.get(cv2.CAP_PROP_SATURATION)),
            }
        except Exception as e:
            logger.error(f"获取摄像头属性失败: {e}")
            return {}

    def capture_photo(self, save_path: str) -> bool:
        """
        拍照并保存

        Args:
            save_path: 保存路径

        Returns:
            bool: 是否保存成功
        """
        ret, frame = self.read()
        if not ret or frame is None:
            logger.error("拍照失败: 无法读取图像")
            return False

        try:
            cv2.imwrite(save_path, frame)
            logger.info(f"照片已保存到: {save_path}")
            return True
        except Exception as e:
            logger.error(f"保存照片失败: {e}")
            return False

    def __del__(self):
        """析构函数"""
        self.release()
