from flask import Flask, request,abort
from config import Config
from database.db_manager import DatabaseManager
import os
import time
from concurrent.futures import ThreadPoolExecutor
# 导入蓝图
from routes.auth import auth_bp
from routes.converter import converter_bp
from routes.admin import admin_bp

app = Flask(__name__)
app.config.from_object(Config)
app.config['SECRET_KEY'] = Config.SECRET_KEY

# 注册蓝图
app.register_blueprint(auth_bp)
app.register_blueprint(converter_bp)
app.register_blueprint(admin_bp)

# 全局线程池，复用线程执行异步日志写入
log_executor = ThreadPoolExecutor(max_workers=2)


@app.before_request
def before_request():
    # if request.path == "/login":
    #     key = request.args.get("key")
    #     if key != "your_password":
    #         abort(403)
    """请求前处理：检查IP黑名单并记录访问日志"""
    # 获取真实IP地址（考虑代理情况）
    # 正确取IP（兼容 Cloudflare 内网穿透）
    if request.headers.get("CF-Connecting-IP"):
        ip_address = request.headers.get("CF-Connecting-IP")
    elif request.headers.getlist("X-Forwarded-For"):
        ip_address = request.headers.getlist("X-Forwarded-For")[0].split(',')[0]
    else:
        ip_address = request.remote_addr
    
    # 检查IP是否在黑名单中
    is_blocked, block_info = DatabaseManager.is_ip_blocked(ip_address)
    if is_blocked:
        reason = block_info.get('reason', '未知原因') if block_info else '未知原因'
        return f'您的IP已被封禁，原因：{reason}', 403
    
    # 记录请求开始时间
    request.start_time = time.time()


@app.after_request
def after_request(response):
    """请求后处理：记录访问日志"""
    try:
        # 获取真实IP地址
        # 正确取IP（兼容 Cloudflare 内网穿透）
        if request.headers.get("CF-Connecting-IP"):
            ip_address = request.headers.get("CF-Connecting-IP")
        elif request.headers.getlist("X-Forwarded-For"):
            ip_address = request.headers.getlist("X-Forwarded-For")[0].split(',')[0]
        else:
            ip_address = request.remote_addr
        
        # 计算响应时间
        response_time = 0
        if hasattr(request, 'start_time'):
            response_time = time.time() - request.start_time
        
        # 在启动线程前先获取所有需要的数据（避免请求上下文问题）
        log_data = {
            'ip_address': ip_address,
            'request_url': request.url,
            'request_method': request.method,
            'user_agent': request.user_agent.string,
            'referer': request.referrer or '',
            'status_code': response.status_code,
            'response_time': response_time
        }
        
        # 使用线程池异步记录日志，避免每次请求都创建新线程
        log_executor.submit(_log_access, log_data)
        
    except Exception as e:
        print(f"记录访问日志错误: {e}")
    
    return response


def _log_access(data):
    """线程池任务：记录IP访问日志"""
    try:
        DatabaseManager.log_ip_access(
            ip_address=data['ip_address'],
            request_url=data['request_url'],
            request_method=data['request_method'],
            user_agent=data['user_agent'],
            referer=data['referer'],
            status_code=data['status_code'],
            response_time=data['response_time']
        )
    except Exception as e:
        print(f"异步记录IP访问日志失败: {e}")


@app.errorhandler(404)
def not_found(e):
    return '页面不存在', 404


@app.errorhandler(500)
def server_error(e):
    return '服务器内部错误', 500


if __name__ == '__main__':
    # 只在 reloader 子进程中执行初始化，避免重复
    if os.environ.get('WERKZEUG_RUN_MAIN') == 'true':
        # 清理 pywin32 gen_py 缓存，避免 Word 转 PDF 时报 CLSIDToClassMap 错误
        import shutil
        gen_py_path = os.path.join(os.environ.get('TEMP', ''), 'gen_py')
        if os.path.exists(gen_py_path):
            shutil.rmtree(gen_py_path, ignore_errors=True)

        print("正在初始化数据库...")
        DatabaseManager.initialize_database()
        print("数据库初始化完成")

    # 启动 Flask 开发服务器
    app.run(host='0.0.0.0', port=5000, debug=False)
