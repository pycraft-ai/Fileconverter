from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from database.db_manager import DatabaseManager

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        login_type = request.form.get('login_type', 'times')

        if not username or not password:
            flash('用户名和密码不能为空', 'error')
            return render_template('login.html')

        success, user, msg = DatabaseManager.authenticate_user(
            username, password, login_type
        )
        if success:
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['is_admin'] = user['is_admin']
            session['login_type'] = login_type
            session['remaining_times'] = user.get('remaining_times', 0)
            session['expiration_date'] = str(user['expiration_date'])
            flash(msg, 'success')
            return redirect(url_for('converter.index'))
        else:
            flash(msg, 'error')

    return render_template('login.html')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        if not username or not password:
            flash('用户名和密码不能为空', 'error')
            return render_template('register.html')
        if password != confirm_password:
            flash('两次输入的密码不一致', 'error')
            return render_template('register.html')

        success, msg = DatabaseManager.register_user(username, email, password)
        if success:
            flash('注册成功，请登录', 'success')
            return redirect(url_for('auth.login'))
        else:
            flash(msg, 'error')

    return render_template('register.html')


@auth_bp.route('/logout')
def logout():
    session.clear()
    flash('已退出登录', 'success')
    return redirect(url_for('auth.login'))
