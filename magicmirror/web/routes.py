"""页面路由"""
from flask import Blueprint, render_template, session, redirect, url_for

pages_bp = Blueprint('pages', __name__)


@pages_bp.route('/')
def index():
    """默认到登录页，已登录则跳转仪表盘"""
    if session.get('user_id'):
        return redirect(url_for('pages.dashboard'))
    return render_template('login.html')


@pages_bp.route('/dashboard')
def dashboard():
    """仪表盘"""
    if not session.get('user_id'):
        return redirect(url_for('pages.login'))
    return render_template('dashboard.html')


@pages_bp.route('/history')
def history():
    """历史记录"""
    if not session.get('user_id'):
        return redirect(url_for('pages.login'))
    return render_template('history.html')


@pages_bp.route('/photos')
def photos():
    """照片墙"""
    if not session.get('user_id'):
        return redirect(url_for('pages.login'))
    return render_template('photos.html')


@pages_bp.route('/settings')
def settings():
    """系统设置"""
    if not session.get('user_id'):
        return redirect(url_for('pages.login'))
    return render_template('settings.html')


@pages_bp.route('/login')
def login():
    """登录/注册页"""
    if session.get('user_id'):
        return redirect(url_for('pages.dashboard'))
    return render_template('login.html')
