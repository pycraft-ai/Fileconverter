import os

class Config:
    # Flask 密钥，用于 session
    SECRET_KEY = os.environ.get('SECRET_KEY', 'your-secret-key-here')

    # 上传文件配置
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
    OUTPUT_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'outputs')
    MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 最大上传 100MB
    ALLOWED_EXTENSIONS = {
        'docx', 'pdf', 'jpg', 'jpeg', 'png', 'csv', 'xlsx', 'ppt', 'pptx', 'txt'
    }

    # MySQL 数据库配置
    DB_CONFIG = {
        'host': 'localhost',
        'user': 'db_user',
        'password': 'db_password',
        'database': 'db_name'
    }

    # 确保上传和输出目录存在
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
