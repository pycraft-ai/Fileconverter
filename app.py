from flask import Flask
from config import Config
from database.db_manager import DatabaseManager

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
    # 初始化数据库（创建表和管理员账户）
    print("正在初始化数据库...")
    DatabaseManager.initialize_database()
    print("数据库初始化完成")

    # 启动 Flask 开发服务器
    app.run(host='0.0.0.0', port=5000, debug=True)
