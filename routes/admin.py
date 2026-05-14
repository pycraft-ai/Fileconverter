from flask import Blueprint, render_template, request, jsonify, session, redirect, \
    url_for, flash
from database.db_manager import DatabaseManager

admin_bp = Blueprint('admin', __name__)


def admin_required():
    """检查是否为管理员"""
    if 'username' not in session or not session.get('is_admin'):
        flash('管理员权限不足', 'error')
        return redirect(url_for('converter.index'))


@admin_bp.route('/admin')
def admin_panel():
    if 'username' not in session or not session.get('is_admin'):
        flash('管理员权限不足', 'error')
        return redirect(url_for('converter.index'))

    success, users = DatabaseManager.get_all_users()
    if success:
        # 处理 datetime 对象为字符串
        for user in users:
            if user.get('expiration_date'):
                user['expiration_date'] = str(user['expiration_date'])
        return render_template('admin.html', users=users)
    else:
        flash('获取用户列表失败', 'error')
        return render_template('admin.html', users=[])


@admin_bp.route('/admin/block', methods=['POST'])
def block_user():
    if 'username' not in session or not session.get('is_admin'):
        return jsonify({'success': False, 'message': '权限不足'})

    username = request.form.get('username', '').strip()
    if not username:
        return jsonify({'success': False, 'message': '请输入用户名'})
    if username == 'admin':
        return jsonify({'success': False, 'message': '管理员账号无法被封禁'})

    success, msg = DatabaseManager.block_user(username)
    return jsonify({'success': success, 'message': msg})


@admin_bp.route('/admin/renew', methods=['POST'])
def renew_user():
    if 'username' not in session or not session.get('is_admin'):
        return jsonify({'success': False, 'message': '权限不足'})

    username = request.form.get('username', '').strip()
    try:
        days = int(request.form.get('days', 30))
        if days <= 0:
            return jsonify({'success': False, 'message': '天数必须大于0'})
    except ValueError:
        return jsonify({'success': False, 'message': '请输入有效的天数'})

    if not username:
        return jsonify({'success': False, 'message': '请输入用户名'})

    success, msg = DatabaseManager.update_user_expiration(username, days)
    return jsonify({'success': success, 'message': msg})


@admin_bp.route('/admin/increase_times', methods=['POST'])
def increase_times():
    if 'username' not in session or not session.get('is_admin'):
        return jsonify({'success': False, 'message': '权限不足'})

    username = request.form.get('username', '').strip()
    try:
        times = int(request.form.get('times', 10))
        if times <= 0:
            return jsonify({'success': False, 'message': '次数必须大于0'})
    except ValueError:
        return jsonify({'success': False, 'message': '请输入有效的次数'})

    if not username:
        return jsonify({'success': False, 'message': '请输入用户名'})

    success, msg = DatabaseManager.increase_user_times(username, times)
    return jsonify({'success': success, 'message': msg})
