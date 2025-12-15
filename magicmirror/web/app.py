"""
Flask Web 应用入口
拆分为页面蓝图 + API 蓝图，避免单文件过长
"""
import os
from flask import Flask
from flask_cors import CORS

from .routes import pages_bp
from .api import create_api_blueprint


def create_app(
    sensor_manager=None,
    health_analyzer=None,
    voice_assistant=None,
    photo_manager=None,
    smart_control=None,
    weather_service=None,
    oss_manager=None
):
    app = Flask(__name__)

    app.config['SECRET_KEY'] = os.getenv('FLASK_SECRET_KEY', 'smart-mirror-secret-key-2025')
    app.config['JSON_AS_ASCII'] = False
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

    CORS(app)

    # 注册蓝图
    app.register_blueprint(pages_bp)
    api_bp = create_api_blueprint(
        sensor_manager=sensor_manager,
        health_analyzer=health_analyzer,
        voice_assistant=voice_assistant,
        photo_manager=photo_manager,
        smart_control=smart_control,
        weather_service=weather_service,
        oss_manager=oss_manager
    )
    app.register_blueprint(api_bp, url_prefix='/api')

    return app


if __name__ == '__main__':
    # 单独运行以便开发调试
    app = create_app()
    app.run(host='0.0.0.0', port=5000, debug=True)
