from flask import Flask
from config import Config
from database.db_manager import DatabaseManager
import os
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
    app.run(host='127.0.0.1', port=5000, debug=True)
