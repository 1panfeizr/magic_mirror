"""API 蓝图"""
import json
import logging
import socket
from datetime import datetime
from pathlib import Path

import psutil
from flask import Blueprint, jsonify, request, send_from_directory, Response, stream_with_context, session
from werkzeug.security import generate_password_hash, check_password_hash

SYSTEM_START_TIME = datetime.now()
BASE_DIR = Path(__file__).parent.parent.absolute()
PHOTO_DIR = BASE_DIR / 'data' / 'photos'

logger = logging.getLogger('mirror.web.api')


def _prefer_ip() -> str:
    """选一个更靠谱的本机 IP"""
    ip = '127.0.0.1'
    net_interfaces = psutil.net_if_addrs()
    priority_keywords = ['WLAN', 'Wi-Fi', '无线', 'Ethernet', 'eth0', 'en0']
    exclude_keywords = ['VMware', 'VirtualBox', 'Hyper-V', 'vEthernet', 'Meta', 'Loopback', '本地']

    candidates = []
    for name, addresses in net_interfaces.items():
        if any(k in name for k in exclude_keywords):
            continue
        for addr in addresses:
            if addr.family == socket.AF_INET:
                candidate_ip = addr.address
                if candidate_ip.startswith(('127.', '169.254.')):
                    continue
                is_priority = any(k in name for k in priority_keywords)
                candidates.append((name, candidate_ip, is_priority))

    candidates.sort(key=lambda x: (not x[2], x[0]))
    if candidates:
        ip = candidates[0][1]
    return ip


def create_api_blueprint(
    sensor_manager=None,
    health_analyzer=None,
    voice_assistant=None,
    photo_manager=None,
    smart_control=None,
    oss_manager=None,
    weather_service=None
) -> Blueprint:
    """创建 API 蓝图"""
    bp = Blueprint('api', __name__)

    # ------------- 认证 -------------
    @bp.route('/auth/register', methods=['POST'])
    def register():
        data = request.get_json() or {}
        name = (data.get('name') or '').strip()
        email = (data.get('email') or '').strip().lower()
        password = (data.get('password') or '').strip()

        if not all([name, email, password]):
            return jsonify({'error': '请填写姓名、邮箱和密码'}), 400

        # 1. 检查邮箱是否已注册（使用OSS）
        existing_user = None
        if oss_manager:
            try:
                existing_user = oss_manager.get_user_by_email(email)
            except Exception as e:
                logger.warning(f"检查OSS用户失败: {e}")

        if existing_user:
            return jsonify({'error': '邮箱已注册'}), 400

        # 2. 创建密码哈希
        pwd_hash = generate_password_hash(password)

        # 3. 生成用户ID（使用时间戳 + 随机数）
        import time
        import random
        user_id = int(time.time() * 1000) + random.randint(1000, 9999)

        # 4. 创建用户数据并写入OSS
        user_data = {
            'id': user_id,
            'name': name,
            'email': email,
            'password_hash': pwd_hash,
            'created_at': datetime.now().isoformat()
        }

        # 写入OSS（云端）- 获取所有用户，添加新用户，重新上传
        if oss_manager:
            try:
                all_users = oss_manager.get_user_data()
                all_users.append(user_data)
                oss_manager.upload_user_data(all_users)
                logger.info(f"用户注册成功（OSS）: {email}")
            except Exception as e:
                logger.error(f"OSS写入失败: {e}")

        # 设置会话
        session['user_id'] = user_id
        session['user_email'] = email
        session['user_name'] = name

        return jsonify({'success': True, 'user': {'id': user_id, 'name': name, 'email': email}})

    @bp.route('/auth/login', methods=['POST'])
    def login():
        data = request.get_json() or {}
        email = (data.get('email') or '').strip().lower()
        password = (data.get('password') or '').strip()

        if not all([email, password]):
            return jsonify({'error': '请填写邮箱和密码'}), 400

        user = None

        # 从OSS读取用户数据
        if oss_manager:
            try:
                user = oss_manager.get_user_by_email(email)
                if user:
                    logger.info(f"从OSS读取用户数据: {email}")
            except Exception as e:
                logger.warning(f"从OSS读取用户失败: {e}")

        # 如果OSS读取失败
        if not user:
            return jsonify({'error': '后端数据源不可用或用户不存在'}), 500

        # 验证密码
        if not user.get('password_hash') or not check_password_hash(user['password_hash'], password):
            return jsonify({'error': '邮箱或密码错误'}), 401

        session['user_id'] = user['id']
        session['user_email'] = email
        session['user_name'] = user.get('name')

        return jsonify({'success': True, 'user': {'id': user['id'], 'name': user.get('name'), 'email': email}})

    @bp.route('/auth/logout', methods=['POST'])
    def logout():
        session.clear()
        return jsonify({'success': True})

    @bp.route('/auth/me', methods=['GET'])
    def me():
        if 'user_id' not in session:
            return jsonify({'authenticated': False})
        return jsonify({
            'authenticated': True,
            'user': {
                'id': session.get('user_id'),
                'name': session.get('user_name'),
                'email': session.get('user_email')
            }
        })

    # ------------- 系统信息 -------------
    @bp.route('/system/info', methods=['GET'])
    def get_system_hardware_info():
        try:
            ip = _prefer_ip()
            uptime = datetime.now() - SYSTEM_START_TIME
            days = uptime.days
            hours, remainder = divmod(uptime.seconds, 3600)
            minutes, seconds = divmod(remainder, 60)
            uptime_str = f"{days}天 {hours}小时 {minutes}分 {seconds}秒"

            disk = psutil.disk_usage('/')
            free_gb = round(disk.free / (1024 ** 3), 1)

            return jsonify({
                'ip': ip,
                'uptime': uptime_str,
                'disk_free': f"{free_gb} GB",
                'version': 'v1.0.0'
            })
        except Exception as exc:
            logger.error(f"获取硬件信息失败: {exc}")
            return jsonify({
                'ip': '127.0.0.1',
                'uptime': '0天 0小时',
                'disk_free': '-- GB',
                'version': 'v1.0.0 (Error)'
            }), 500

    @bp.route('/system/status', methods=['GET'])
    def get_system_status():
        """返回传感器 / AI 模块状态概览"""
        try:
            sm = sensor_manager
            ha = health_analyzer
            va = voice_assistant
            pm = photo_manager

            sensor_details = []
            if sm:
                raw_status = sm.get_sensor_status()
                sensor_map = {
                    'camera': '摄像头',
                    'dht11': '温湿度(DHT11)',
                    'mlx90614': '体温(MLX)',
                    'pir': '人体(PIR)',
                    'bh1750': '光照(BH)',
                    'microphone': '麦克风',
                    'speaker': '扬声器'
                }
                for key, name in sensor_map.items():
                    info = raw_status.get(key, {})
                    is_online = info.get('available', False)
                    if not info and key in ['microphone', 'speaker']:
                        is_online = False
                    sensor_details.append({
                        'name': name,
                        'status': 'online' if is_online else 'error'
                    })
            else:
                sensor_details = [{'name': '传感器管理器', 'status': 'error'}]

            ai_details = []
            has_emotion = pm and getattr(pm, 'emotion_recognizer', None) is not None
            ai_details.append({'name': '情绪识别 (OpenCV)', 'status': 'online' if has_emotion else 'error'})

            has_skin = ha is not None
            ai_details.append({'name': '肤质分析 (HSV)', 'status': 'online' if has_skin else 'error'})

            has_voice = va and getattr(va, 'voice_recognizer', None) is not None
            ai_details.append({'name': '语音识别', 'status': 'online' if has_voice else 'error'})

            has_llm = va and getattr(va, 'llm_chat', None) is not None
            if has_llm:
                llm_status = va.llm_chat.get_status()
                if not llm_status.get('api_configured'):
                    has_llm = False
            ai_details.append({'name': '大模型 (DeepSeek)', 'status': 'online' if has_llm else 'error'})

            return jsonify({
                'sensors': sensor_details,
                'ai': ai_details
            })

        except Exception as exc:
            logger.error(f"获取系统状态失败: {exc}")
            return jsonify({'error': str(exc)}), 500

    # ------------- 传感器 -------------
    @bp.route('/sensors/current', methods=['GET'])
    def get_current_sensor_data():
        try:
            # 1. 优先从OSS读取（前端可从任何地方访问）
            if oss_manager:
                try:
                    oss_data = oss_manager.get_latest_sensor_data()
                    if oss_data:
                        logger.debug("从OSS读取传感器数据")
                        response_data = {
                            'temperature': oss_data.get('temperature'),
                            'humidity': oss_data.get('humidity'),
                            'body_temp': oss_data.get('body_temperature'),
                            'light_level': oss_data.get('light'),
                            'motion_detected': oss_data.get('motion_detected'),
                            'timestamp': oss_data.get('timestamp')
                        }
                        return jsonify(response_data)
                except Exception as e:
                    logger.warning(f"从OSS读取传感器数据失败: {e}")

            # 2. 回退到本地传感器
            if not sensor_manager:
                return jsonify({'error': '传感器数据不可用'}), 500

            data = sensor_manager.read_all_sensors()
            response_data = {
                'temperature': data.get('temperature'),
                'humidity': data.get('humidity'),
                'body_temp': data.get('body_temp'),
                'light_level': data.get('light_level'),
                'motion_detected': data.get('motion_detected'),
                'emotion': data.get('emotion'),
                'skin_score': data.get('skin_score'),
                'timestamp': data.get('timestamp').isoformat() if data.get('timestamp') else None
            }
            return jsonify(response_data)
        except Exception as exc:
            logger.error(f"获取传感器数据失败: {exc}")
            return jsonify({'error': str(exc)}), 500

    # ------------- 健康分析 -------------
    @bp.route('/health/analyze', methods=['POST'])
    def analyze_health():
        if not health_analyzer or not sensor_manager:
            return jsonify({'error': '服务未初始化'}), 500
        try:
            sensor_data = sensor_manager.read_all_sensors()
            result = health_analyzer.analyze_health_status(sensor_data)
            result['timestamp'] = result['timestamp'].isoformat()

            # 从OSS获取最新照片的emotion和skin_score
            user_id = session.get('user_id')
            emotion = None
            skin_score = None
            if oss_manager and user_id:
                try:
                    photos_metadata = oss_manager.get_photos_metadata()
                    # 找到该用户最新的照片
                    user_photos = [p for p in photos_metadata if p.get('user_id') == user_id]
                    if user_photos:
                        # 按timestamp降序排序，取最新的
                        user_photos.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
                        latest_photo = user_photos[0]
                        emotion = latest_photo.get('emotion')
                        skin_score = latest_photo.get('skin_score')
                        logger.debug(f"从OSS获取最新照片数据: emotion={emotion}, skin_score={skin_score}")
                except Exception as e:
                    logger.warning(f"从OSS获取照片数据失败: {e}")

            # 准备健康记录数据
            health_record = {
                'user_id': user_id,
                'temperature': sensor_data.get('temperature'),
                'humidity': sensor_data.get('humidity'),
                'body_temp': sensor_data.get('body_temp'),
                'emotion': emotion,  # 从OSS获取
                'skin_score': skin_score,  # 从OSS获取
                'suggestion': '; '.join(result.get('suggestions', [])) if result.get('suggestions') else None,
                'status': result.get('status')
            }

            # 上传到OSS（云端）
            if oss_manager:
                try:
                    oss_manager.upload_health_record(health_record.copy())
                    logger.debug("健康记录已上传到OSS")
                except Exception as exc_inner:
                    logger.warning(f"上传健康记录到OSS失败: {exc_inner}")

            return jsonify(result)
        except Exception as exc:
            logger.error(f"健康分析失败: {exc}")
            return jsonify({'error': str(exc)}), 500

    @bp.route('/health/suggestion', methods=['GET'])
    def get_health_suggestion():
        if not health_analyzer or not sensor_manager:
            return jsonify({'error': '服务未初始化'}), 500
        try:
            sensor_data = sensor_manager.read_all_sensors()
            suggestion = health_analyzer.generate_personalized_suggestion(sensor_data)
            return jsonify({'suggestion': suggestion})
        except Exception as exc:
            logger.error(f"生成健康建议失败: {exc}")
            return jsonify({'error': str(exc)}), 500

    # ------------- 历史数据 -------------
    @bp.route('/history/health', methods=['GET'])
    def get_health_history():
        days = request.args.get('days', 7, type=int)
        if not oss_manager:
            return jsonify({'dates': [], 'temps': [], 'skins': []})
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'error': '未登录', 'dates': [], 'temps': [], 'skins': []}), 401
        try:
            from datetime import datetime, timedelta

            # 从OSS photos/metadata.json 获取照片数据（包含skin_score）
            photos_metadata = oss_manager.get_photos_metadata()

            # 过滤当前用户的照片
            user_photos = [p for p in photos_metadata if p.get('user_id') == user_id]

            # 过滤最近N天的照片
            cutoff_date = datetime.now() - timedelta(days=days)
            recent_photos = []
            for photo in user_photos:
                ts_str = photo.get('timestamp')
                if ts_str:
                    try:
                        # timestamp 可能是 ISO 格式字符串
                        if isinstance(ts_str, str):
                            ts = datetime.fromisoformat(ts_str)
                        else:
                            ts = ts_str
                        if ts >= cutoff_date:
                            recent_photos.append(photo)
                    except:
                        pass

            # 按时间排序
            recent_photos.sort(key=lambda x: x.get('timestamp', ''))

            # 同时获取传感器数据（体温）
            sensor_records = []
            for i in range(days):
                date = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
                day_records = oss_manager.get_sensor_history(date)
                sensor_records.extend(day_records)

            # 构建返回数据
            dates, temps, skins = [], [], []

            # 合并照片和传感器数据（按时间匹配）
            for photo in recent_photos:
                ts_str = photo.get('timestamp')
                if ts_str:
                    try:
                        ts = datetime.fromisoformat(ts_str) if isinstance(ts_str, str) else ts_str
                        dates.append(ts.strftime('%m/%d %H:%M'))

                        # 找最接近的传感器数据获取体温
                        body_temp = None
                        for sensor in sensor_records:
                            sensor_ts_str = sensor.get('timestamp')
                            if sensor_ts_str:
                                sensor_ts = datetime.fromisoformat(sensor_ts_str) if isinstance(sensor_ts_str, str) else sensor_ts_str
                                # 如果传感器数据在照片前后5分钟内，就使用
                                if abs((sensor_ts - ts).total_seconds()) < 300:
                                    body_temp = sensor.get('body_temperature')
                                    break

                        temps.append(float(body_temp) if body_temp is not None else None)
                        skins.append(int(photo.get('skin_score')) if photo.get('skin_score') is not None else None)
                    except:
                        pass

            return jsonify({'dates': dates, 'temps': temps, 'skins': skins})
        except Exception as exc:
            logger.error(f"获取健康历史失败: {exc}")
            return jsonify({'error': str(exc), 'dates': [], 'temps': [], 'skins': []}), 500

    # ------------- 照片 -------------
    @bp.route('/photos/capture', methods=['POST'])
    def capture_photo():
        if not photo_manager:
            return jsonify({'error': '照片管理器未初始化'}), 500
        try:
            user_id = None
            if request.is_json and request.json:
                user_id = request.json.get('user_id')
            if not user_id:
                user_id = session.get('user_id')

            logger.info("开始拍照...")
            photo_info = photo_manager.capture_photo(user_id=user_id, analyze_emotion=True)

            if photo_info:
                photo_info['timestamp'] = photo_info['timestamp'].isoformat()
                return jsonify({
                    'success': True,
                    'photo_id': photo_info['photo_id'],
                    'filename': photo_info['filename'],
                    'emotion': photo_info['emotion'],
                    'emotion_text': photo_info['emotion_text'],
                    'skin_score': photo_info.get('skin_score', 0),
                    'timestamp': photo_info['timestamp'],
                    'message': f"拍照成功，检测到情绪: {photo_info['emotion_text']}"
                })
            return jsonify({'success': False, 'error': '拍照失败，检查摄像头'}), 500
        except Exception as exc:
            logger.error(f"拍照失败: {exc}", exc_info=True)
            return jsonify({'success': False, 'error': f'拍照异常: {exc}'}), 500

    @bp.route('/photos/recent', methods=['GET'])
    def get_recent_photos():
        try:
            limit = request.args.get('limit', 10, type=int)

            # 1. 优先从OSS读取（永久URL，全球可访问）
            if oss_manager:
                try:
                    photos_metadata = oss_manager.get_photos_metadata()
                    if photos_metadata:
                        logger.debug("从OSS读取照片列表")
                        # 获取最近的N张照片
                        photos_metadata = photos_metadata[-limit:]
                        # 照片URL已在元数据中保存为永久公共URL，直接返回即可
                        return jsonify({'photos': photos_metadata, 'count': len(photos_metadata)})
                except Exception as e:
                    logger.warning(f"从OSS读取照片列表失败: {e}")

            # 2. 回退到本地PhotoManager
            if not photo_manager:
                return jsonify({'error': '照片数据不可用'}), 500

            photos = photo_manager.get_recent_photos(user_id=session.get('user_id'), limit=limit)
            for photo in photos:
                photo['timestamp'] = photo['timestamp'].isoformat()
            return jsonify({'photos': photos, 'count': len(photos)})
        except Exception as exc:
            logger.error(f"获取照片列表失败: {exc}")
            return jsonify({'error': str(exc)}), 500

    @bp.route('/photos/<photo_id>', methods=['DELETE'])
    def delete_photo(photo_id):
        if not photo_manager:
            return jsonify({'error': '照片管理器未初始化'}), 500
        try:
            success = photo_manager.delete_photo(photo_id)
            if success:
                return jsonify({'success': True, 'message': '照片已删除'})
            return jsonify({'error': '照片不存在'}), 404
        except Exception as exc:
            logger.error(f"删除照片失败: {exc}")
            return jsonify({'error': str(exc)}), 500

    @bp.route('/photos/statistics', methods=['GET'])
    def get_photo_statistics():
        try:
            # 1. 优先从OSS读取照片元数据并统计情绪分布
            if oss_manager:
                try:
                    photos_metadata = oss_manager.get_photos_metadata()
                    if photos_metadata:
                        logger.debug("从OSS读取照片元数据并统计情绪")
                        # 统计情绪分布
                        emotion_counts = {}
                        for photo in photos_metadata:
                            emotion = photo.get('emotion_text', '未知')
                            emotion_counts[emotion] = emotion_counts.get(emotion, 0) + 1

                        return jsonify({
                            'total_photos': len(photos_metadata),
                            'emotion_distribution': emotion_counts
                        })
                except Exception as e:
                    logger.warning(f"从OSS统计照片情绪失败: {e}")

            # 2. 回退到本地PhotoManager
            if not photo_manager:
                return jsonify({
                    'total_photos': 0,
                    'emotion_distribution': {}
                }), 200

            stats = photo_manager.get_photo_statistics(user_id=session.get('user_id'))
            return jsonify(stats)
        except Exception as exc:
            logger.error(f"获取照片统计失败: {exc}")
            return jsonify({'error': str(exc)}), 500

    @bp.route('/photos/file/<path:filename>')
    def get_photo_file(filename):
        return send_from_directory(str(PHOTO_DIR), filename)

    @bp.route('/camera/stream')
    def camera_stream():
        """摄像头视频流（MJPEG格式）- 前端可直接用<img>标签显示"""
        if not sensor_manager or not sensor_manager.camera:
            return jsonify({'error': '摄像头未初始化'}), 500

        def generate_frames():
            """生成MJPEG帧"""
            import cv2
            import time

            camera = sensor_manager.camera

            # 确保摄像头已打开
            if not camera.is_opened:
                camera.open()

            if not camera.is_opened:
                logger.error("无法打开摄像头进行流式传输")
                return

            try:
                while True:
                    success, frame = camera.read()

                    if not success:
                        logger.warning("读取摄像头帧失败，等待重试...")
                        time.sleep(0.1)
                        continue

                    # 将帧编码为JPEG
                    ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])

                    if not ret:
                        continue

                    # 生成multipart格式的帧
                    frame_bytes = buffer.tobytes()
                    yield (b'--frame\r\n'
                           b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

                    # 控制帧率（30fps = 33ms间隔）
                    time.sleep(0.033)

            except Exception as e:
                logger.error(f"摄像头流式传输异常: {e}")
            finally:
                # 不关闭摄像头，保持可用状态
                pass

        return Response(
            generate_frames(),
            mimetype='multipart/x-mixed-replace; boundary=frame'
        )

    # ------------- 智能控制 -------------
    @bp.route('/control/screen', methods=['POST'])
    def control_screen():
        if not smart_control:
            return jsonify({'error': '智能控制未初始化'}), 500
        try:
            action = request.json.get('action')
            if action == 'on':
                smart_control.turn_on_screen()
            elif action == 'off':
                smart_control.turn_off_screen()
            else:
                return jsonify({'error': '无效的操作'}), 400
            return jsonify({'success': True, 'screen_on': smart_control.screen_on})
        except Exception as exc:
            logger.error(f"控制屏幕失败: {exc}")
            return jsonify({'error': str(exc)}), 500

    @bp.route('/control/brightness', methods=['POST'])
    def set_brightness():
        if not smart_control:
            return jsonify({'error': '智能控制未初始化'}), 500
        try:
            brightness = request.json.get('brightness')
            if brightness is None or not (0 <= brightness <= 100):
                return jsonify({'error': '亮度应在0-100之间'}), 400
            smart_control.set_brightness(brightness)
            return jsonify({'success': True, 'brightness': smart_control.current_brightness})
        except Exception as exc:
            logger.error(f"调整亮度失败: {exc}")
            return jsonify({'error': str(exc)}), 500

    @bp.route('/control/status', methods=['GET'])
    def get_control_status():
        if not smart_control:
            return jsonify({'error': '智能控制未初始化'}), 500
        try:
            status = smart_control.get_status()
            return jsonify(status)
        except Exception as exc:
            logger.error(f"获取控制状态失败: {exc}")
            return jsonify({'error': str(exc)}), 500

    @bp.route('/control/auto', methods=['POST'])
    def set_auto_control():
        if not smart_control:
            return jsonify({'error': '智能控制未初始化'}), 500
        try:
            auto_screen = request.json.get('auto_screen')
            auto_brightness = request.json.get('auto_brightness')
            if auto_screen is not None:
                smart_control.enable_auto_screen(auto_screen)
            if auto_brightness is not None:
                smart_control.enable_auto_brightness(auto_brightness)
            return jsonify({
                'success': True,
                'auto_screen': smart_control.auto_screen,
                'auto_brightness': smart_control.auto_brightness
            })
        except Exception as exc:
            logger.error(f"设置自动控制失败: {exc}")
            return jsonify({'error': str(exc)}), 500

    @bp.route('/control/settings', methods=['GET'])
    def get_control_settings():
        if not smart_control:
            return jsonify({'error': '智能控制未初始化'}), 500
        try:
            settings = smart_control.get_settings()
            return jsonify(settings)
        except Exception as exc:
            logger.error(f"获取控制设置失败: {exc}")
            return jsonify({'error': str(exc)}), 500

    @bp.route('/control/settings', methods=['POST'])
    def update_control_settings():
        if not smart_control:
            return jsonify({'error': '智能控制未初始化'}), 500
        try:
            settings = request.json
            if not settings:
                return jsonify({'error': '缺少配置参数'}), 400
            smart_control.update_settings(settings)
            updated_settings = smart_control.get_settings()
            return jsonify({
                'success': True,
                'message': '配置已更新',
                'settings': updated_settings
            })
        except Exception as exc:
            logger.error(f"更新控制设置失败: {exc}")
            return jsonify({'error': str(exc)}), 500

    # ------------- 语音 -------------
    @bp.route('/voice/command', methods=['POST'])
    def process_voice_command():
        if not voice_assistant:
            return jsonify({'error': '语音助手未初始化'}), 500
        try:
            text = request.json.get('text')
            if not text:
                return jsonify({'error': '缺少文本'}), 400
            response = voice_assistant.process_voice_command(text)
            return jsonify({'response': response})
        except Exception as exc:
            logger.error(f"处理语音命令失败: {exc}")
            return jsonify({'error': str(exc)}), 500

    @bp.route('/voice/status', methods=['GET'])
    def get_voice_status():
        if not voice_assistant:
            return jsonify({'error': '语音助手未初始化'}), 500
        try:
            status = voice_assistant.get_status()
            return jsonify(status)
        except Exception as exc:
            logger.error(f"获取语音状态失败: {exc}")
            return jsonify({'error': str(exc)}), 500

    @bp.route('/voice/chat_stream', methods=['POST'])
    def voice_chat_stream():
        if not voice_assistant:
            return jsonify({'error': '语音助手未初始化'}), 500
        try:
            data = request.json
            user_query = data.get('query', '')
            if not user_query:
                return jsonify({'response': '请说点什么吧。'})

            conversation_history = data.get('history', [])

            def generate():
                try:
                    for response in voice_assistant.stream_chat_with_voice(user_query, conversation_history):
                        if response['type'] == 'text':
                            # 流式文本输出
                            yield f"data: {json.dumps({'content': response['content'], 'type': 'token'}, ensure_ascii=False)}\n\n"
                        elif response['type'] == 'error':
                            # 错误信息
                            yield f"data: {json.dumps({'type': 'error', 'message': response['content']}, ensure_ascii=False)}\n\n"
                            return
                    yield f"data: {json.dumps({'type': 'done'}, ensure_ascii=False)}\n\n"
                except Exception as exc_inner:
                    logger.error(f"流式对话错误: {exc_inner}")
                    yield f"data: {json.dumps({'type': 'error', 'message': str(exc_inner)}, ensure_ascii=False)}\n\n"

            return Response(
                stream_with_context(generate()),
                mimetype='text/event-stream',
                headers={
                    'Cache-Control': 'no-cache',
                    'X-Accel-Buffering': 'no',
                    'Connection': 'keep-alive'
                }
            )

        except Exception as exc:
            logger.error(f"处理对话流失败: {exc}")
            return jsonify({'error': str(exc)}), 500

    @bp.route('/voice/recognize_audio', methods=['POST'])
    def recognize_audio():
        if not voice_assistant:
            return jsonify({'error': '语音助手未初始化'}), 500
        try:
            if 'audio' not in request.files:
                return jsonify({'error': '缺少音频文件'}), 400

            audio_file = request.files['audio']
            if audio_file.filename == '':
                return jsonify({'error': '文件名为空'}), 400

            audio_data = audio_file.read()
            text = voice_assistant.recognize_audio(audio_data)

            if text:
                return jsonify({
                    'success': True,
                    'text': text,
                    'message': '识别成功'
                })
            else:
                return jsonify({
                    'success': False,
                    'error': '语音识别失败，请重试'
                }), 500
        except Exception as exc:
            logger.error(f"语音识别失败: {exc}")
            return jsonify({'error': str(exc)}), 500

    @bp.route('/voice/record_and_recognize', methods=['POST'])
    def record_and_recognize():
        """后端录音并识别（绕过浏览器HTTPS限制）"""
        if not sensor_manager or not sensor_manager.microphone:
            return jsonify({'error': '麦克风未初始化'}), 500
        if not voice_assistant:
            return jsonify({'error': '语音助手未初始化'}), 500

        try:
            # 获取录音时长（默认5秒）
            duration = request.json.get('duration', 5) if request.is_json else 5
            duration = max(1, min(duration, 30))  # 限制在1-30秒之间

            logger.info(f"开始后端录音，时长: {duration}秒")

            # 使用传感器管理器的麦克风录音
            audio_data = sensor_manager.record_audio(duration=duration, save_path=None)

            if not audio_data:
                return jsonify({
                    'success': False,
                    'error': '录音失败，请检查麦克风'
                }), 500

            logger.info(f"录音完成，数据大小: {len(audio_data)} bytes")

            # 使用语音助手识别
            text = voice_assistant.recognize_audio(audio_data)

            if text:
                logger.info(f"识别成功: {text}")
                return jsonify({
                    'success': True,
                    'text': text,
                    'message': '识别成功'
                })
            else:
                return jsonify({
                    'success': False,
                    'error': '无法识别语音内容，请重试'
                }), 500

        except Exception as exc:
            logger.error(f"后端录音识别失败: {exc}", exc_info=True)
            return jsonify({'error': str(exc)}), 500

    # ------------- 天气 -------------
    @bp.route('/weather/current', methods=['GET'])
    def get_current_weather():
        """获取当前天气"""
        if not weather_service:
            return jsonify({'error': '天气服务未初始化'}), 500
        try:
            weather_data = weather_service.get_weather()
            if weather_data:
                return jsonify(weather_data)
            else:
                return jsonify({'error': '获取天气数据失败'}), 500
        except Exception as exc:
            logger.error(f"获取天气失败: {exc}")
            return jsonify({'error': str(exc)}), 500

    @bp.route('/weather/summary', methods=['GET'])
    def get_weather_summary():
        """获取天气摘要"""
        if not weather_service:
            return jsonify({'error': '天气服务未初始化'}), 500
        try:
            summary = weather_service.get_weather_summary()
            return jsonify({'summary': summary})
        except Exception as exc:
            logger.error(f"获取天气摘要失败: {exc}")
            return jsonify({'error': str(exc)}), 500

    @bp.route('/weather/city', methods=['POST'])
    def set_weather_city():
        """设置天气城市"""
        if not weather_service:
            return jsonify({'error': '天气服务未初始化'}), 500
        try:
            city = request.json.get('city')
            if not city:
                return jsonify({'error': '缺少城市参数'}), 400
            weather_service.set_city(city)
            return jsonify({'success': True, 'city': city})
        except Exception as exc:
            logger.error(f"设置城市失败: {exc}")
            return jsonify({'error': str(exc)}), 500

    # ------------- 通用错误 -------------
    @bp.app_errorhandler(404)
    def not_found(error):
        return jsonify({'error': '资源不存在'}), 404

    @bp.app_errorhandler(500)
    def internal_error(error):
        return jsonify({'error': '服务器内部错误'}), 500

    return bp
