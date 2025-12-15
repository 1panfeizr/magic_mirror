"""
皮肤状态分析模块
使用HSV色域分析 + 规则引擎评估皮肤健康状态
"""
import cv2
import numpy as np
import logging
from typing import Optional, Tuple, Dict

logger = logging.getLogger('mirror.ai.skin')


class SkinAnalyzer:
    """皮肤状态分析器"""

    def __init__(self):
        """初始化皮肤分析器"""
        logger.info("初始化皮肤分析器...")

        # HSV色域范围（用于检测皮肤区域）
        # 适用于亚洲肤色
        self.skin_lower = np.array([0, 20, 70], dtype=np.uint8)
        self.skin_upper = np.array([20, 255, 255], dtype=np.uint8)

    def extract_skin_region(self, face_roi: np.ndarray) -> Optional[np.ndarray]:
        """
        从人脸ROI中提取皮肤区域

        Args:
            face_roi: 人脸区域图像 (BGR格式)

        Returns:
            np.ndarray: 皮肤区域掩码，失败返回None
        """
        try:
            # 转换到HSV色彩空间
            hsv = cv2.cvtColor(face_roi, cv2.COLOR_BGR2HSV)

            # 创建皮肤颜色掩码
            skin_mask = cv2.inRange(hsv, self.skin_lower, self.skin_upper)

            # 形态学操作去除噪点
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
            skin_mask = cv2.morphologyEx(skin_mask, cv2.MORPH_CLOSE, kernel)
            skin_mask = cv2.morphologyEx(skin_mask, cv2.MORPH_OPEN, kernel)

            return skin_mask

        except Exception as e:
            logger.error(f"提取皮肤区域失败: {e}")
            return None

    def calculate_uniformity(self, face_roi: np.ndarray, skin_mask: np.ndarray) -> float:
        """
        计算肤色均匀度 (0-100)

        Args:
            face_roi: 人脸区域图像
            skin_mask: 皮肤掩码

        Returns:
            float: 均匀度分数
        """
        try:
            # 转换到LAB色彩空间（更适合计算颜色差异）
            lab = cv2.cvtColor(face_roi, cv2.COLOR_BGR2LAB)

            # 提取皮肤区域的像素值
            skin_pixels = lab[skin_mask > 0]

            if len(skin_pixels) == 0:
                return 50.0

            # 计算标准差（越小越均匀）
            std_l = np.std(skin_pixels[:, 0])  # 亮度通道
            std_a = np.std(skin_pixels[:, 1])  # a通道（绿-红）
            std_b = np.std(skin_pixels[:, 2])  # b通道（蓝-黄）

            # 综合标准差
            total_std = (std_l + std_a + std_b) / 3

            # 转换为0-100分数（标准差越小分数越高）
            # 假设最大标准差为50
            uniformity = max(0, 100 - (total_std / 50) * 100)

            return round(uniformity, 2)

        except Exception as e:
            logger.error(f"计算肤色均匀度失败: {e}")
            return 50.0

    def calculate_brightness(self, face_roi: np.ndarray, skin_mask: np.ndarray) -> float:
        """
        计算肤色亮度适中度 (0-100)

        Args:
            face_roi: 人脸区域图像
            skin_mask: 皮肤掩码

        Returns:
            float: 亮度分数
        """
        try:
            # 转换到灰度图
            gray = cv2.cvtColor(face_roi, cv2.COLOR_BGR2GRAY)

            # 提取皮肤区域的亮度值
            skin_brightness = gray[skin_mask > 0]

            if len(skin_brightness) == 0:
                return 50.0

            # 计算平均亮度
            avg_brightness = np.mean(skin_brightness)

            # 理想亮度范围: 100-180
            # 计算与理想范围的距离
            if 100 <= avg_brightness <= 180:
                # 在理想范围内，分数高
                score = 100 - abs(avg_brightness - 140) / 40 * 20
            else:
                # 偏离理想范围，分数降低
                distance = min(abs(avg_brightness - 100), abs(avg_brightness - 180))
                score = max(0, 80 - distance / 2)

            return round(score, 2)

        except Exception as e:
            logger.error(f"计算亮度适中度失败: {e}")
            return 50.0

    def calculate_redness(self, face_roi: np.ndarray, skin_mask: np.ndarray) -> float:
        """
        计算红润度 (0-100)

        Args:
            face_roi: 人脸区域图像
            skin_mask: 皮肤掩码

        Returns:
            float: 红润度分数
        """
        try:
            # 提取红色通道
            b, g, r = cv2.split(face_roi)

            # 提取皮肤区域的颜色值
            skin_r = r[skin_mask > 0]
            skin_g = g[skin_mask > 0]

            if len(skin_r) == 0:
                return 50.0

            # 计算红色-绿色差值（红润度指标）
            avg_r = np.mean(skin_r)
            avg_g = np.mean(skin_g)

            # 红润度 = 红色相对于绿色的优势
            redness_ratio = (avg_r - avg_g) / (avg_r + avg_g + 1e-6)

            # 转换为0-100分数
            # 理想红润度比例: 0.05-0.15
            if 0.05 <= redness_ratio <= 0.15:
                score = 100 - abs(redness_ratio - 0.1) / 0.05 * 20
            else:
                score = max(0, 80 - abs(redness_ratio - 0.1) * 200)

            return round(score, 2)

        except Exception as e:
            logger.error(f"计算红润度失败: {e}")
            return 50.0

    def calculate_smoothness(self, face_roi: np.ndarray, skin_mask: np.ndarray) -> float:
        """
        计算光滑度 (0-100)
        使用边缘检测评估皮肤纹理

        Args:
            face_roi: 人脸区域图像
            skin_mask: 皮肤掩码

        Returns:
            float: 光滑度分数
        """
        try:
            # 转换为灰度图
            gray = cv2.cvtColor(face_roi, cv2.COLOR_BGR2GRAY)

            # Canny边缘检测
            edges = cv2.Canny(gray, 50, 150)

            # 计算皮肤区域的边缘密度
            skin_edges = edges[skin_mask > 0]

            if len(skin_edges) == 0:
                return 50.0

            # 边缘密度（边缘像素占比）
            edge_density = np.sum(skin_edges > 0) / len(skin_edges)

            # 转换为光滑度分数（边缘越少越光滑）
            smoothness = max(0, 100 - edge_density * 200)

            return round(smoothness, 2)

        except Exception as e:
            logger.error(f"计算光滑度失败: {e}")
            return 50.0

    def analyze_skin(self, face_roi: np.ndarray) -> Dict:
        """
        综合分析皮肤状态

        Args:
            face_roi: 人脸区域图像 (BGR格式)

        Returns:
            dict: 分析结果
        """
        try:
            # 提取皮肤区域
            skin_mask = self.extract_skin_region(face_roi)

            if skin_mask is None:
                logger.warning("无法提取皮肤区域")
                return self._default_result()

            # 计算各项指标
            uniformity = self.calculate_uniformity(face_roi, skin_mask)
            brightness = self.calculate_brightness(face_roi, skin_mask)
            redness = self.calculate_redness(face_roi, skin_mask)
            smoothness = self.calculate_smoothness(face_roi, skin_mask)

            # 计算综合评分（加权平均）
            skin_score = int(
                uniformity * 0.3 +    # 肤色均匀度 30%
                brightness * 0.3 +    # 亮度适中度 30%
                redness * 0.2 +       # 红润度 20%
                smoothness * 0.2      # 光滑度 20%
            )

            # 生成建议
            suggestion = self._generate_suggestion(skin_score)

            result = {
                'skin_score': skin_score,
                'uniformity': uniformity,
                'brightness': brightness,
                'redness': redness,
                'smoothness': smoothness,
                'suggestion': suggestion,
                'level': self._get_level(skin_score)
            }

            logger.debug(f"皮肤分析结果: {result}")
            return result

        except Exception as e:
            logger.error(f"皮肤分析失败: {e}")
            return self._default_result()

    def _get_level(self, score: int) -> str:
        """根据分数获取等级"""
        if score >= 90:
            return "极佳"
        elif score >= 70:
            return "良好"
        elif score >= 50:
            return "一般"
        else:
            return "较差"

    def _generate_suggestion(self, score: int) -> str:
        """根据分数生成建议"""
        if score >= 90:
            return "皮肤状态极佳，继续保持良好作息和护肤习惯"
        elif score >= 70:
            return "皮肤状态良好，建议多补水，保持充足睡眠"
        elif score >= 50:
            return "皮肤偏干燥，建议使用保湿产品，多喝水"
        else:
            return "皮肤状态欠佳，建议注意清洁保湿，必要时咨询皮肤科医生"

    def _default_result(self) -> Dict:
        """返回默认结果"""
        return {
            'skin_score': 50,
            'uniformity': 50.0,
            'brightness': 50.0,
            'redness': 50.0,
            'smoothness': 50.0,
            'suggestion': '无法分析皮肤状态',
            'level': '未知'
        }

    def visualize_skin_mask(self, face_roi: np.ndarray) -> Optional[np.ndarray]:
        """
        可视化皮肤区域掩码（调试用）

        Args:
            face_roi: 人脸区域图像

        Returns:
            np.ndarray: 可视化图像
        """
        try:
            skin_mask = self.extract_skin_region(face_roi)
            if skin_mask is None:
                return None

            # 将掩码应用到原图
            result = cv2.bitwise_and(face_roi, face_roi, mask=skin_mask)
            return result

        except Exception as e:
            logger.error(f"可视化皮肤掩码失败: {e}")
            return None
