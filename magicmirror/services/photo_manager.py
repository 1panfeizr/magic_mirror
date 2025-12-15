"""
Photo manager service
负责拍照、情绪/肤质分析、文件存储与数据库记录
"""
import logging
import os
import cv2
from datetime import datetime
from typing import Optional, List, Dict, Any
from pathlib import Path

logger = logging.getLogger('mirror.services.photo')


class PhotoManager:
    """照片管理器"""

    def __init__(
        self,
        camera=None,
        emotion_recognizer=None,
        oss_manager=None,
        storage_path: str = 'data/photos'
    ):
        self.camera = camera
        self.emotion_recognizer = emotion_recognizer
        self.oss_manager = oss_manager
        self.storage_path = Path(storage_path)

        # 确保存储目录存在
        self.storage_path.mkdir(parents=True, exist_ok=True)

        # 照片配置
        self.max_photos = 100  # 最大保存张数
        self.photo_quality = 95  # JPEG质量 (0-100)

        logger.info(f"照片管理器初始化完成，存储路径: {self.storage_path}")

    def capture_photo(
        self,
        user_id: Optional[int] = None,
        analyze_emotion: bool = True,
        analyze_skin: bool = True
    ) -> Optional[Dict[str, Any]]:
        """拍照并可选进行情绪/肤质分析"""
        if not self.camera:
            logger.error("摄像头未初始化")
            return None

        camera_was_closed = not getattr(self.camera, 'is_opened', False)

        try:
            if camera_was_closed:
                logger.info("临时打开摄像头用于拍照")
                if not self.camera.open():
                    logger.error("无法打开摄像头")
                    return None
                # 预热几帧
                import time as _time
                _time.sleep(0.5)
                for _ in range(5):
                    self.camera.read()

            ret, frame = self.camera.read()
            if not ret or frame is None:
                logger.error("摄像头取帧失败")
                return None

            emotion = 'neutral'
            emotion_text = '平静'
            skin_score = 0.0
            skin_analysis = {}

            emotion_map = {
                'happy': '开心',
                'sad': '忧郁',
                'angry': '愤怒',
                'neutral': '平静',
                'surprised': '惊讶',
                'fear': '害怕',
                'disgust': '厌恶'
            }

            if analyze_emotion and self.emotion_recognizer:
                faces = self.emotion_recognizer.detect_faces(frame)
                if faces:
                    x, y, w, h = tuple(faces[0])
                    emotion = self.emotion_recognizer.recognize_emotion(frame, (x, y, w, h))
                    emotion_text = emotion_map.get(emotion, '未知')
                    logger.info(f"检测到情绪: {emotion} ({emotion_text})")

                    if analyze_skin:
                        face_image = frame[y:y + h, x:x + w]
                        skin_analysis = self.emotion_recognizer.analyze_skin_quality(face_image)
                        skin_score = skin_analysis.get('score', 0.0)
                        logger.info(f"肤质评分: {skin_score:.1f}")

                    results = [{'face': (x, y, w, h), 'emotion': emotion}]
                    frame = self.emotion_recognizer.draw_results(frame, results)
                else:
                    logger.warning("未检测到人脸")
                    emotion_text = '未检测到人脸'

            timestamp = datetime.now()
            filename = f"{timestamp.strftime('%Y%m%d_%H%M%S')}_{emotion}.jpg"
            file_path = self.storage_path / filename

            cv2.imwrite(
                str(file_path),
                frame,
                [cv2.IMWRITE_JPEG_QUALITY, self.photo_quality]
            )

            logger.info(f"照片已保存: {file_path}")

            photo_info = {
                'photo_id': timestamp.strftime('%Y%m%d%H%M%S'),
                'file_path': str(file_path),
                'filename': filename,
                'emotion': emotion,
                'emotion_text': emotion_text,
                'skin_score': skin_score,
                'skin_analysis': skin_analysis,
                'timestamp': timestamp.isoformat(),
                'user_id': user_id,
                'file_size': os.path.getsize(file_path)
            }

            # 上传到OSS（云端）
            if self.oss_manager:
                try:
                    logger.info(f"上传照片到OSS: {filename}")
                    photo_url = self.oss_manager.upload_photo(
                        local_path=str(file_path),
                        photo_metadata=photo_info.copy()  # 使用副本，避免修改原数据
                    )
                    photo_info['url'] = photo_url
                    logger.info(f"照片已上传到OSS: {photo_url}")
                except Exception as e:
                    logger.error(f"上传照片到OSS失败: {e}")

            self._cleanup_old_photos()

            # 返回时将timestamp转回datetime对象（保持兼容性）
            photo_info['timestamp'] = timestamp
            return photo_info

        except Exception as exc:
            logger.error(f"拍照失败: {exc}")
            return None

        finally:
            if camera_was_closed and getattr(self.camera, 'is_opened', False):
                logger.info("拍照完成，关闭摄像头")
                self.camera.release()

    def _cleanup_old_photos(self):
        """清理旧照片（保留最近的N张）"""
        try:
            photos = list(self.storage_path.glob('*.jpg'))
            photos.sort(key=lambda x: x.stat().st_mtime, reverse=True)

            if len(photos) > self.max_photos:
                for photo in photos[self.max_photos:]:
                    photo.unlink()
                    logger.info(f"删除旧照片: {photo}")

        except Exception as exc:
            logger.error(f"清理旧照片失败: {exc}")

    def get_recent_photos(
        self,
        user_id: Optional[int] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """获取最新的照片列表"""
        try:
            photos = []
            photo_files = list(self.storage_path.glob('*.jpg'))
            photo_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)

            for photo_file in photo_files[:limit]:
                filename = photo_file.stem
                parts = filename.split('_')
                emotion = parts[2] if len(parts) >= 3 else 'unknown'

                photos.append({
                    'file_path': str(photo_file),
                    'filename': photo_file.name,
                    'emotion': emotion,
                    'timestamp': datetime.fromtimestamp(photo_file.stat().st_mtime),
                    'file_size': photo_file.stat().st_size
                })

            return photos

        except Exception as exc:
            logger.error(f"获取照片列表失败: {exc}")
            return []

    def delete_photo(self, photo_id: str) -> bool:
        """按 photo_id 删除照片"""
        try:
            pattern = f"{photo_id}_*.jpg"
            matching_files = list(self.storage_path.glob(pattern))

            if not matching_files:
                logger.warning(f"未找到照片: {photo_id}")
                return False

            for photo_file in matching_files:
                photo_file.unlink()
                logger.info(f"照片已删除: {photo_file}")

            return True

        except Exception as exc:
            logger.error(f"删除照片失败: {exc}")
            return False

    def get_photo_statistics(
        self,
        user_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """获取照片统计信息"""
        try:
            photos = list(self.storage_path.glob('*.jpg'))
            emotion_counts: Dict[str, int] = {}
            total_size = 0

            for photo in photos:
                filename = photo.stem
                parts = filename.split('_')
                if len(parts) >= 3:
                    emotion = parts[2]
                    emotion_counts[emotion] = emotion_counts.get(emotion, 0) + 1
                total_size += photo.stat().st_size

            return {
                'total_photos': len(photos),
                'total_size_mb': total_size / (1024 * 1024),
                'emotion_distribution': emotion_counts,
                'storage_path': str(self.storage_path),
                'max_photos': self.max_photos
            }

        except Exception as exc:
            logger.error(f"获取照片统计失败: {exc}")
            return {}

    def get_status(self) -> Dict[str, Any]:
        """获取照片模块状态"""
        return {
            'camera_available': self.camera is not None,
            'emotion_recognizer_available': self.emotion_recognizer is not None,
            'storage_path': str(self.storage_path),
            'max_photos': self.max_photos,
            'current_photo_count': len(list(self.storage_path.glob('*.jpg')))
        }
