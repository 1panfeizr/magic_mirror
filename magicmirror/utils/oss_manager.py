"""
阿里云OSS对象存储管理器
用于上传照片、传感器数据、用户数据到云端
实现永久URL访问（不使用临时签名URL）
"""
import logging
import json
import oss2
from datetime import datetime
from typing import Optional, Dict, Any, List
from pathlib import Path

logger = logging.getLogger('mirror.utils.oss')


class OSSManager:
    """阿里云OSS管理器"""

    def __init__(self, config: dict):
        """
        初始化OSS管理器

        Args:
            config: OSS配置字典，包含:
                - ACCESS_KEY_ID: 访问密钥ID
                - ACCESS_KEY_SECRET: 访问密钥
                - BUCKET_NAME: 存储桶名称
                - ENDPOINT: OSS端点
                - REGION: 区域
        """
        self.config = config

        # 初始化OSS认证
        auth = oss2.Auth(
            config['ACCESS_KEY_ID'],
            config['ACCESS_KEY_SECRET']
        )

        # 初始化Bucket
        self.bucket = oss2.Bucket(
            auth,
            config['ENDPOINT'],
            config['BUCKET_NAME']
        )

        logger.info(f"OSS管理器初始化成功: bucket={config['BUCKET_NAME']}, endpoint={config['ENDPOINT']}")

    def upload_file(self, local_path: str, oss_path: str, public_read: bool = True) -> str:
        """
        上传文件到OSS

        Args:
            local_path: 本地文件路径
            oss_path: OSS中的路径
            public_read: 是否设置为公共读（默认True，用于永久URL）

        Returns:
            str: 文件的公共访问URL
        """
        try:
            # 上传文件
            with open(local_path, 'rb') as f:
                # 如果需要公共读，设置ACL
                if public_read:
                    headers = {'x-oss-object-acl': 'public-read'}
                    self.bucket.put_object(oss_path, f, headers=headers)
                else:
                    self.bucket.put_object(oss_path, f)

            # 返回永久公共URL
            url = self.get_public_url(oss_path)
            logger.info(f"文件上传成功: {oss_path}")
            return url

        except Exception as e:
            logger.error(f"上传文件失败: {e}")
            raise

    def upload_json(self, data: dict, oss_path: str, public_read: bool = True) -> str:
        """
        上传JSON数据到OSS

        Args:
            data: 要上传的字典数据
            oss_path: OSS中的路径
            public_read: 是否设置为公共读

        Returns:
            str: 文件的公共访问URL
        """
        try:
            json_str = json.dumps(data, ensure_ascii=False, indent=2)

            # 上传JSON
            if public_read:
                headers = {'x-oss-object-acl': 'public-read'}
                self.bucket.put_object(oss_path, json_str.encode('utf-8'), headers=headers)
            else:
                self.bucket.put_object(oss_path, json_str.encode('utf-8'))

            url = self.get_public_url(oss_path)
            logger.debug(f"JSON上传成功: {oss_path}")
            return url

        except Exception as e:
            logger.error(f"上传JSON失败: {e}")
            raise

    def download_json(self, oss_path: str) -> Optional[dict]:
        """
        从OSS下载JSON数据

        Args:
            oss_path: OSS中的路径

        Returns:
            dict: 解析后的JSON数据，失败返回None
        """
        try:
            result = self.bucket.get_object(oss_path)
            json_str = result.read().decode('utf-8')
            data = json.loads(json_str)
            logger.debug(f"JSON下载成功: {oss_path}")
            return data

        except oss2.exceptions.NoSuchKey:
            logger.debug(f"文件不存在: {oss_path}")
            return None
        except Exception as e:
            logger.error(f"下载JSON失败: {e}")
            return None

    def get_public_url(self, oss_path: str) -> str:
        """
        获取文件的永久公共访问URL（适用于公共读文件）

        Args:
            oss_path: OSS中的路径

        Returns:
            str: 永久公共URL
        """
        endpoint = self.config['ENDPOINT']
        bucket_name = self.config['BUCKET_NAME']
        return f"https://{bucket_name}.{endpoint}/{oss_path}"

    def upload_photo(self, local_path: str, photo_metadata: dict) -> str:
        """
        上传照片到OSS并更新照片元数据

        Args:
            local_path: 本地照片路径
            photo_metadata: 照片元数据字典

        Returns:
            str: 照片的永久公共URL
        """
        try:
            # 生成OSS路径
            filename = Path(local_path).name
            oss_path = f"photos/{filename}"

            # 上传照片文件（公共读）
            photo_url = self.upload_file(local_path, oss_path, public_read=True)

            # 更新元数据中的URL
            photo_metadata['url'] = photo_url
            photo_metadata['oss_path'] = oss_path

            # 获取现有的照片元数据列表
            metadata_path = "photos/metadata.json"
            all_photos = self.download_json(metadata_path) or []

            # 添加新照片
            all_photos.append(photo_metadata)

            # 上传更新后的元数据
            self.upload_json(all_photos, metadata_path, public_read=True)

            logger.info(f"照片上传成功: {filename}")
            return photo_url

        except Exception as e:
            logger.error(f"上传照片失败: {e}")
            raise

    def get_photos_metadata(self) -> List[dict]:
        """
        获取所有照片的元数据

        Returns:
            list: 照片元数据列表
        """
        try:
            metadata = self.download_json("photos/metadata.json")
            return metadata or []
        except Exception as e:
            logger.error(f"获取照片元数据失败: {e}")
            return []

    def upload_sensor_data(self, sensor_data: dict) -> None:
        """
        上传传感器数据到OSS（实时上传）

        Args:
            sensor_data: 传感器数据字典
        """
        try:
            # 添加时间戳
            sensor_data['timestamp'] = datetime.now().isoformat()

            # 1. 上传最新数据（覆盖）
            latest_path = "sensors/latest.json"
            self.upload_json(sensor_data, latest_path, public_read=True)

            # 2. 追加到每日历史记录
            today = datetime.now().strftime('%Y-%m-%d')
            history_path = f"sensors/history/{today}.json"

            # 获取今天的历史记录
            history = self.download_json(history_path) or []
            history.append(sensor_data)

            # 上传更新后的历史记录
            self.upload_json(history, history_path, public_read=True)

            logger.debug(f"传感器数据上传成功: {today}")

        except Exception as e:
            logger.error(f"上传传感器数据失败: {e}")
            # 不抛出异常，避免影响主流程

    def get_latest_sensor_data(self) -> Optional[dict]:
        """
        获取最新的传感器数据

        Returns:
            dict: 最新传感器数据，失败返回None
        """
        try:
            return self.download_json("sensors/latest.json")
        except Exception as e:
            logger.error(f"获取最新传感器数据失败: {e}")
            return None

    def get_sensor_history(self, date: str = None) -> List[dict]:
        """
        获取指定日期的传感器历史数据

        Args:
            date: 日期字符串 (YYYY-MM-DD)，默认今天

        Returns:
            list: 传感器数据列表
        """
        try:
            if date is None:
                date = datetime.now().strftime('%Y-%m-%d')

            history_path = f"sensors/history/{date}.json"
            return self.download_json(history_path) or []
        except Exception as e:
            logger.error(f"获取传感器历史数据失败: {e}")
            return []

    def upload_user_data(self, users: List[dict]) -> None:
        """
        上传用户数据到OSS

        Args:
            users: 用户列表
        """
        try:
            self.upload_json(users, "users/users.json", public_read=False)
            logger.info("用户数据上传成功")
        except Exception as e:
            logger.error(f"上传用户数据失败: {e}")
            raise

    def get_user_data(self) -> List[dict]:
        """
        获取所有用户数据

        Returns:
            list: 用户列表
        """
        try:
            return self.download_json("users/users.json") or []
        except Exception as e:
            logger.error(f"获取用户数据失败: {e}")
            return []

    def get_user_by_email(self, email: str) -> Optional[dict]:
        """
        根据邮箱获取用户信息

        Args:
            email: 用户邮箱

        Returns:
            dict: 用户信息，不存在返回None
        """
        try:
            users = self.get_user_data()
            for user in users:
                if user.get('email') == email:
                    return user
            return None
        except Exception as e:
            logger.error(f"查询用户失败: {e}")
            return None

    def file_exists(self, oss_path: str) -> bool:
        """
        检查文件是否存在

        Args:
            oss_path: OSS中的路径

        Returns:
            bool: 是否存在
        """
        try:
            self.bucket.get_object_meta(oss_path)
            return True
        except oss2.exceptions.NoSuchKey:
            return False
        except Exception as e:
            logger.error(f"检查文件存在性失败: {e}")
            return False

    def delete_file(self, oss_path: str) -> bool:
        """
        删除文件

        Args:
            oss_path: OSS中的路径

        Returns:
            bool: 是否成功
        """
        try:
            self.bucket.delete_object(oss_path)
            logger.info(f"文件删除成功: {oss_path}")
            return True
        except Exception as e:
            logger.error(f"删除文件失败: {e}")
            return False

    def upload_health_record(self, health_data: dict) -> None:
        """
        上传健康分析记录到OSS

        Args:
            health_data: 健康分析数据字典
        """
        try:
            # 添加时间戳
            health_data['timestamp'] = datetime.now().isoformat()

            # 追加到每日健康记录
            today = datetime.now().strftime('%Y-%m-%d')
            history_path = f"health/history/{today}.json"

            # 获取今天的健康记录
            history = self.download_json(history_path) or []
            history.append(health_data)

            # 上传更新后的历史记录
            self.upload_json(history, history_path, public_read=True)

            logger.debug(f"健康记录上传成功: {today}")

        except Exception as e:
            logger.error(f"上传健康记录失败: {e}")
            # 不抛出异常，避免影响主流程

    def get_health_history(self, date: str = None) -> List[dict]:
        """
        获取指定日期的健康记录

        Args:
            date: 日期字符串 (YYYY-MM-DD)，默认今天

        Returns:
            list: 健康记录列表
        """
        try:
            if date is None:
                date = datetime.now().strftime('%Y-%m-%d')

            history_path = f"health/history/{date}.json"
            return self.download_json(history_path) or []
        except Exception as e:
            logger.error(f"获取健康记录失败: {e}")
            return []

    def get_health_history_range(self, start_date: str, end_date: str = None, user_id: int = None) -> List[dict]:
        """
        获取指定日期范围的健康记录

        Args:
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)，默认今天
            user_id: 用户ID，如果指定则只返回该用户的记录

        Returns:
            list: 健康记录列表
        """
        try:
            from datetime import datetime, timedelta

            if end_date is None:
                end_date = datetime.now().strftime('%Y-%m-%d')

            start = datetime.strptime(start_date, '%Y-%m-%d')
            end = datetime.strptime(end_date, '%Y-%m-%d')

            all_records = []
            current = start

            while current <= end:
                date_str = current.strftime('%Y-%m-%d')
                day_records = self.get_health_history(date_str)

                # 如果指定了user_id，过滤记录
                if user_id is not None:
                    day_records = [r for r in day_records if r.get('user_id') == user_id]

                all_records.extend(day_records)
                current += timedelta(days=1)

            return all_records
        except Exception as e:
            logger.error(f"获取健康记录范围失败: {e}")
            return []

    def get_user_photos(self, user_id: int, limit: int = None) -> List[dict]:
        """
        获取指定用户的照片

        Args:
            user_id: 用户ID
            limit: 限制返回数量

        Returns:
            list: 照片元数据列表
        """
        try:
            all_photos = self.get_photos_metadata()
            user_photos = [p for p in all_photos if p.get('user_id') == user_id]

            # 按时间戳降序排序
            user_photos.sort(key=lambda x: x.get('timestamp', ''), reverse=True)

            if limit:
                return user_photos[:limit]
            return user_photos
        except Exception as e:
            logger.error(f"获取用户照片失败: {e}")
            return []

    def delete_photo(self, photo_id: str, user_id: int = None) -> bool:
        """
        删除照片（同时删除文件和元数据）

        Args:
            photo_id: 照片ID（通常是时间戳）
            user_id: 用户ID（可选，用于验证权限）

        Returns:
            bool: 是否成功
        """
        try:
            # 获取所有照片元数据
            all_photos = self.get_photos_metadata()

            # 查找要删除的照片
            photo_to_delete = None
            remaining_photos = []

            for photo in all_photos:
                if photo.get('photo_id') == photo_id:
                    # 如果指定了user_id，验证权限
                    if user_id is not None and photo.get('user_id') != user_id:
                        logger.warning(f"用户 {user_id} 无权删除照片 {photo_id}")
                        return False
                    photo_to_delete = photo
                else:
                    remaining_photos.append(photo)

            if not photo_to_delete:
                logger.warning(f"照片不存在: {photo_id}")
                return False

            # 删除OSS上的照片文件
            oss_path = photo_to_delete.get('oss_path')
            if oss_path:
                self.delete_file(oss_path)

            # 更新元数据
            self.upload_json(remaining_photos, "photos/metadata.json", public_read=True)

            logger.info(f"照片删除成功: {photo_id}")
            return True

        except Exception as e:
            logger.error(f"删除照片失败: {e}")
            return False
