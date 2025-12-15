"""
人脸情绪识别模块
使用 MediaPipe 进行人脸检测 (备选: Haar Cascade) + 简化的规则引擎进行情绪分类
支持轻量级 HSV 皮肤质量分析 (树莓派优化)
"""
import cv2
import numpy as np
import logging
from typing import Optional, Tuple, List, Dict
from pathlib import Path

logger = logging.getLogger('mirror.ai.emotion')


class EmotionRecognizer:
    """人脸情绪识别器 + 皮肤分析"""

    # 情绪类别
    EMOTIONS = ['neutral', 'happy', 'sad', 'angry', 'surprised']

    def __init__(self, cascade_path: Optional[str] = None, use_mediapipe: bool = True):
        """
        初始化情绪识别器

        Args:
            cascade_path: Haar Cascade模型路径
            use_mediapipe: 是否优先使用 MediaPipe (推荐)
        """
        self.cascade_path = cascade_path
        self.use_mediapipe = use_mediapipe
        self.face_cascade = None
        self.eye_cascade = None
        self.smile_cascade = None
        self.mp_face_detection = None
        self.mp_face_detector = None

        logger.info("初始化情绪识别器...")

        # 优先尝试加载 MediaPipe
        if use_mediapipe:
            self._load_mediapipe()

        # 加载 Haar Cascade 作为备选
        self._load_cascades()

    def _load_mediapipe(self):
        """加载 MediaPipe 人脸检测模型"""
        try:
            import mediapipe as mp
            self.mp_face_detection = mp.solutions.face_detection
            # model_selection: 0 表示短距离模型(2米内), 1 表示长距离模型(5米内)
            # min_detection_confidence: 最小检测置信度(0-1), 越高越准确但可能漏检
            self.mp_face_detector = self.mp_face_detection.FaceDetection(
                model_selection=0,
                min_detection_confidence=0.5  # 降低阈值提高检测率
            )
            logger.info("✓ MediaPipe 人脸检测模型加载成功 (推荐)")
        except Exception as e:
            logger.warning(f"MediaPipe 加载失败，将使用 Haar Cascade: {e}")
            self.use_mediapipe = False
            self.mp_face_detector = None

    def _load_cascades(self):
        """加载Haar Cascade模型"""
        try:
            # 如果提供了自定义路径，使用自定义路径
            if self.cascade_path and Path(self.cascade_path).exists():
                self.face_cascade = cv2.CascadeClassifier(self.cascade_path)
                logger.info(f"加载自定义人脸模型: {self.cascade_path}")
            else:
                # 使用OpenCV内置模型
                self.face_cascade = cv2.CascadeClassifier(
                    cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
                )
                logger.info("使用OpenCV内置人脸模型")

            # 加载眼睛检测模型（用于辅助情绪判断）
            self.eye_cascade = cv2.CascadeClassifier(
                cv2.data.haarcascades + 'haarcascade_eye.xml'
            )

            # 加载微笑检测模型
            self.smile_cascade = cv2.CascadeClassifier(
                cv2.data.haarcascades + 'haarcascade_smile.xml'
            )

            if self.face_cascade.empty():
                logger.error("人脸检测模型加载失败")
            else:
                logger.info("情绪识别模型加载成功")

        except Exception as e:
            logger.error(f"加载Haar Cascade模型失败: {e}")

    def detect_faces(self, frame: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """
        检测图像中的人脸 (优先使用 MediaPipe，备选 Haar Cascade)

        Args:
            frame: 输入图像 (BGR格式)

        Returns:
            list: 人脸位置列表 [(x, y, w, h), ...]
        """
        if frame is None:
            return []

        # 优先使用 MediaPipe
        if self.use_mediapipe and self.mp_face_detector is not None:
            try:
                return self._detect_faces_mediapipe(frame)
            except Exception as e:
                logger.warning(f"MediaPipe 检测失败，切换到 Haar Cascade: {e}")
                # 失败后永久切换到 Haar Cascade
                self.use_mediapipe = False

        # 使用 Haar Cascade 备选方案
        return self._detect_faces_haar(frame)

    def _detect_faces_mediapipe(self, frame: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """使用 MediaPipe 检测人脸"""
        # MediaPipe 需要 RGB 格式
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # 检测人脸
        results = self.mp_face_detector.process(frame_rgb)

        faces = []
        if results.detections:
            h, w, _ = frame.shape
            for detection in results.detections:
                # 获取边界框
                bboxC = detection.location_data.relative_bounding_box
                # 转换为绝对坐标
                x = int(bboxC.xmin * w)
                y = int(bboxC.ymin * h)
                width = int(bboxC.width * w)
                height = int(bboxC.height * h)

                # 确保坐标在图像范围内
                x = max(0, x)
                y = max(0, y)
                width = min(width, w - x)
                height = min(height, h - y)

                faces.append((x, y, width, height))

        logger.info(f"MediaPipe 检测到 {len(faces)} 个人脸")
        return faces

    def _detect_faces_haar(self, frame: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """使用 Haar Cascade 检测人脸"""
        if self.face_cascade is None:
            logger.warning("Haar Cascade 模型未加载")
            return []

        try:
            # 转换为灰度图
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

            # 直方图均衡化，提高对比度
            gray = cv2.equalizeHist(gray)

            # 检测人脸（降低 minNeighbors 提高检测灵敏度）
            faces = self.face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.05,  # 降低比例因子，提高检测精度
                minNeighbors=3,    # 降低邻居数，提高检测灵敏度
                minSize=(20, 20),  # 降低最小尺寸
                flags=cv2.CASCADE_SCALE_IMAGE
            )

            logger.info(f"Haar Cascade 检测到 {len(faces)} 个人脸")
            return faces.tolist() if len(faces) > 0 else []

        except Exception as e:
            logger.error(f"Haar Cascade 检测失败: {e}")
            return []

    def recognize_emotion(self, frame: np.ndarray, face_rect: Tuple[int, int, int, int]) -> str:
        """
        识别单个人脸的情绪

        Args:
            frame: 输入图像
            face_rect: 人脸位置 (x, y, w, h)

        Returns:
            str: 情绪类别
        """
        try:
            x, y, w, h = face_rect

            # 提取人脸ROI
            face_roi = frame[y:y+h, x:x+w]
            gray_face = cv2.cvtColor(face_roi, cv2.COLOR_BGR2GRAY)

            # 基于规则引擎的简化情绪识别
            emotion = self._simple_emotion_detection(gray_face, face_roi)

            logger.debug(f"识别情绪: {emotion}")
            return emotion

        except Exception as e:
            logger.error(f"情绪识别失败: {e}")
            return 'neutral'

    def _simple_emotion_detection(self, gray_face: np.ndarray, color_face: np.ndarray) -> str:
        """
        简化的基于规则的情绪检测

        Args:
            gray_face: 灰度人脸图像
            color_face: 彩色人脸图像

        Returns:
            str: 情绪类别
        """
        try:
            # 1. 检测微笑
            if self.smile_cascade is not None:
                smiles = self.smile_cascade.detectMultiScale(
                    gray_face,
                    scaleFactor=1.8,
                    minNeighbors=20,
                    minSize=(25, 25)
                )
                if len(smiles) > 0:
                    return 'happy'

            # 2. 检测眼睛（眼睛数量和位置可以辅助判断）
            if self.eye_cascade is not None:
                eyes = self.eye_cascade.detectMultiScale(
                    gray_face,
                    scaleFactor=1.1,
                    minNeighbors=5,
                    minSize=(20, 20)
                )

                # 如果检测到的眼睛数量异常，可能是惊讶或愤怒
                if len(eyes) > 2:
                    return 'surprised'

            # 3. 基于图像特征的简单判断
            # 计算人脸区域的平均亮度和对比度
            brightness = np.mean(gray_face)
            std_dev = np.std(gray_face)

            # 简化规则：
            # - 低对比度 + 低亮度 → 悲伤
            # - 高对比度 → 愤怒或惊讶
            # - 正常 → 中性
            if brightness < 100 and std_dev < 30:
                return 'sad'
            elif std_dev > 50:
                return 'angry'
            else:
                return 'neutral'

        except Exception as e:
            logger.error(f"简化情绪检测失败: {e}")
            return 'neutral'

    def analyze_frame(self, frame: np.ndarray) -> List[dict]:
        """
        分析图像中所有人脸的情绪

        Args:
            frame: 输入图像

        Returns:
            list: 分析结果列表 [{'face': (x,y,w,h), 'emotion': 'happy'}, ...]
        """
        results = []

        # 检测人脸
        faces = self.detect_faces(frame)

        # 识别每个人脸的情绪
        for face in faces:
            emotion = self.recognize_emotion(frame, tuple(face))
            results.append({
                'face': tuple(face),
                'emotion': emotion
            })

        return results

    def draw_results(self, frame: np.ndarray, results: List[dict]) -> np.ndarray:
        """
        在图像上绘制人脸框和情绪标签

        Args:
            frame: 输入图像
            results: 分析结果列表

        Returns:
            np.ndarray: 绘制后的图像
        """
        output = frame.copy()

        for result in results:
            x, y, w, h = result['face']
            emotion = result['emotion']

            # 根据情绪选择颜色
            colors = {
                'happy': (0, 255, 0),      # 绿色
                'sad': (255, 0, 0),        # 蓝色
                'angry': (0, 0, 255),      # 红色
                'neutral': (255, 255, 0),  # 青色
                'surprised': (255, 0, 255) # 紫色
            }
            color = colors.get(emotion, (255, 255, 255))

            # 绘制人脸框
            cv2.rectangle(output, (x, y), (x+w, y+h), color, 2)

            # 绘制情绪标签
            emotion_text = emotion.capitalize()
            font = cv2.FONT_HERSHEY_SIMPLEX
            font_scale = 0.7
            thickness = 2

            # 计算文字大小
            (text_width, text_height), _ = cv2.getTextSize(
                emotion_text, font, font_scale, thickness
            )

            # 绘制背景矩形
            cv2.rectangle(
                output,
                (x, y - text_height - 10),
                (x + text_width, y),
                color,
                -1
            )

            # 绘制文字
            cv2.putText(
                output,
                emotion_text,
                (x, y - 5),
                font,
                font_scale,
                (0, 0, 0),
                thickness
            )

        return output

    def get_dominant_emotion(self, results: List[dict]) -> Optional[str]:
        """
        获取主导情绪（出现最多的情绪）

        Args:
            results: 分析结果列表

        Returns:
            str: 主导情绪，如果没有检测到人脸则返回None
        """
        if not results:
            return None

        # 统计每种情绪的数量
        emotion_counts = {}
        for result in results:
            emotion = result['emotion']
            emotion_counts[emotion] = emotion_counts.get(emotion, 0) + 1

        # 返回出现次数最多的情绪
        return max(emotion_counts, key=emotion_counts.get)

    def analyze_skin_quality(self, face_image: np.ndarray) -> Dict[str, float]:
        """
        分析皮肤质量 (轻量级 HSV 色彩空间分析,树莓派优化)

        Args:
            face_image: 人脸图像 (BGR格式)

        Returns:
            dict: 皮肤质量分析结果
                {
                    'score': 0-100,           # 综合评分
                    'brightness': 0-255,      # 亮度
                    'redness': 0-100,         # 红润度
                    'smoothness': 0-100,      # 光滑度
                }
        """
        try:
            if face_image is None or face_image.size == 0:
                logger.warning("无效的人脸图像")
                return self._default_skin_analysis()

            # 1. HSV 色彩分析
            hsv = cv2.cvtColor(face_image, cv2.COLOR_BGR2HSV)

            # 提取皮肤区域 (根据肤色范围)
            lower_skin = np.array([0, 20, 70], dtype=np.uint8)
            upper_skin = np.array([20, 255, 255], dtype=np.uint8)
            skin_mask = cv2.inRange(hsv, lower_skin, upper_skin)

            # 计算皮肤区域的平均 HSV 值
            skin_pixels = hsv[skin_mask > 0]

            if len(skin_pixels) == 0:
                logger.warning("未检测到皮肤区域")
                return self._default_skin_analysis()

            # 亮度 (V通道平均值)
            brightness = float(np.mean(skin_pixels[:, 2]))

            # 红润度 (基于饱和度和色相)
            saturation = float(np.mean(skin_pixels[:, 1]))
            hue = float(np.mean(skin_pixels[:, 0]))
            redness = min(100, (saturation * 0.4 + (20 - abs(hue - 10)) * 3))

            # 2. 纹理分析 - 光滑度
            gray = cv2.cvtColor(face_image, cv2.COLOR_BGR2GRAY)
            # 使用 Laplacian 算子计算图像清晰度
            laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
            # 标准差越小越光滑
            smoothness = max(0, min(100, 100 - (laplacian_var / 10)))

            # 3. 综合评分 (三项指标)
            # 提高亮度和红润度的权重,因为这两项更重要
            score = (
                brightness * 0.35 +      # 亮度权重 35%
                redness * 0.40 +         # 红润度权重 40%
                smoothness * 0.25        # 光滑度权重 25%
            ) / 2.55  # 归一化到 0-100

            result = {
                'score': round(score, 1),
                'brightness': round(brightness, 1),
                'redness': round(redness, 1),
                'smoothness': round(smoothness, 1)
            }

            logger.debug(f"皮肤分析结果: {result}")
            return result

        except Exception as e:
            logger.error(f"皮肤质量分析失败: {e}")
            return self._default_skin_analysis()

    def _default_skin_analysis(self) -> Dict[str, float]:
        """返回默认的皮肤分析结果"""
        return {
            'score': 0.0,
            'brightness': 0.0,
            'redness': 0.0,
            'smoothness': 0.0
        }

    def process_video_frame(self, frame: np.ndarray, draw: bool = True) -> Tuple[np.ndarray, List[dict]]:
        """
        处理视频帧（一站式接口）

        Args:
            frame: 输入图像
            draw: 是否在图像上绘制结果

        Returns:
            tuple: (处理后的图像, 分析结果列表)
        """
        # 分析情绪
        results = self.analyze_frame(frame)

        # 绘制结果
        if draw and results:
            frame = self.draw_results(frame, results)

        return frame, results

    def cleanup(self):
        """清理资源"""
        if self.mp_face_detector is not None:
            self.mp_face_detector.close()
            logger.info("MediaPipe 资源已释放")

    def __del__(self):
        """析构函数"""
        self.cleanup()
