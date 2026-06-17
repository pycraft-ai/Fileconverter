import os

class Config:
    # Flask 密钥，用于 session
    SECRET_KEY = os.environ.get('SECRET_KEY', 'your-secret-key-here')

    # 上传文件配置
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
    OUTPUT_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'outputs')
    MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 最大上传 100MB
    ALLOWED_EXTENSIONS = {
        'docx', 'pdf', 'jpg', 'jpeg', 'png', 'csv', 'xlsx', 'ppt', 'pptx', 'txt', 'md', 'html', 'htm'
    }

    # MySQL 数据库配置（添加连接超时和自动重连）
    DB_CONFIG = {
        'host': 'localhost',
        'user': 'db_user',
        'password': 'db_password',
        'database': 'db_name',
        'connection_timeout': 5,
        'autocommit': True,
        'pool_reset_session': False,
        'charset': 'utf8mb4',
        'use_pure': True
    }

    # 连接池配置
    DB_POOL_SIZE = 10

    # 文件清理：超过此时间的文件自动删除（秒），默认7天
    FILE_CLEANUP_TTL = 7 * 24 * 3600

    # ===== 邮箱 SMTP 配置（用于注册验证码） =====
    # 以 QQ 邮箱为例：登录 mail.qq.com → 设置 → 账户 → 开启 SMTP 服务 → 获取授权码
    MAIL_HOST = os.environ.get('MAIL_HOST', 'smtp.qq.com')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', 465))
    MAIL_USER = os.environ.get('MAIL_USER', 'smtp_user@example.com')       # 你的 QQ 邮箱
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD', 'smtp_password_placeholder') # QQ 邮箱授权码（非登录密码）
    MAIL_USE_SSL = True

    # 确保上传和输出目录存在
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
