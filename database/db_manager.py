import hashlib
import os
import re
import threading
import queue
import uuid
import subprocess
from datetime import datetime, timedelta

import mysql.connector
from mysql.connector import Error

# 导入配置
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import Config


class DatabaseManager:
    """数据库管理器（从原 File_converter.py 提取）"""

    # 连接池
    connection_pool = queue.Queue(maxsize=10)
    pool_lock = threading.Lock()

    @classmethod
    def check_mysql_service(cls):
        """检查 MySQL 服务是否运行"""
        try:
            if os.name == 'nt':
                result = subprocess.run(
                    ['sc', 'query', 'mysql'], capture_output=True, text=True
                )
                if result.returncode == 0 and 'RUNNING' in result.stdout:
                    return True
                return False
        except Exception as e:
            print(f"检查MySQL服务状态错误: {e}")
            return False

    @classmethod
    def get_connection(cls):
        """从连接池获取可用连接"""
        try:
            with cls.pool_lock:
                if not cls.connection_pool.empty():
                    conn = cls.connection_pool.get()
                    try:
                        # 检查连接是否还活着，如果断了自动重连
                        conn.ping(reconnect=True, attempts=3)
                        return conn
                    except Exception:
                        # 连接已失效，放弃它，新建一个
                        try:
                            conn.close()
                        except Exception:
                            pass
                        return cls.create_connection()
                else:
                    return cls.create_connection()
        except Exception as e:
            print(f"获取数据库连接错误: {e}")
            return None

    @classmethod
    def return_connection(cls, conn):
        """将连接返回到连接池（只放回有效的连接）"""
        try:
            with cls.pool_lock:
                if conn and not cls.connection_pool.full():
                    try:
                        conn.ping(reconnect=True, attempts=1)
                        cls.connection_pool.put(conn)
                    except Exception:
                        # 连接已失效，关闭它，不放回池子
                        try:
                            conn.close()
                        except Exception:
                            pass
                elif conn:
                    try:
                        conn.close()
                    except Exception:
                        pass
        except Exception as e:
            print(f"返回数据库连接错误: {e}")

    @staticmethod
    def create_connection():
        """创建数据库连接"""
        try:
            conn = mysql.connector.connect(**Config.DB_CONFIG)
            return conn
        except Error as e:
            print(f"数据库连接错误: {e}")
            return None

    @staticmethod
    def initialize_database():
        """初始化数据库和表"""
        # 先清空旧的连接池（防止上次残留的失效连接）
        DatabaseManager._clear_connection_pool()

        try:
            conn = DatabaseManager.create_connection()
            if conn:
                cursor = conn.cursor()

                cursor.execute("SHOW DATABASES LIKE 'spider'")
                database_exists = cursor.fetchone()

                if not database_exists:
                    cursor.execute("CREATE DATABASE spider")

                cursor.execute("USE spider")

                cursor.execute("SHOW TABLES LIKE 'file_conversion_users'")
                table_exists = cursor.fetchone()

                if not table_exists:
                    cursor.execute("""
                        CREATE TABLE file_conversion_users (
                            id              INT AUTO_INCREMENT PRIMARY KEY,
                            username        VARCHAR(50) UNIQUE NOT NULL,
                            email           VARCHAR(255) UNIQUE NOT NULL,
                            password        VARCHAR(255) NOT NULL,
                            salt            VARCHAR(255) NOT NULL,
                            is_admin        BOOLEAN DEFAULT FALSE,
                            is_block        BOOLEAN DEFAULT FALSE,
                            expiration_date DATETIME,
                            remaining_times INT DEFAULT 20,
                            created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
                            updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                        )
                    """)
                else:
                    cursor.execute(
                        "SHOW COLUMNS FROM file_conversion_users LIKE 'remaining_times'"
                    )
                    column_exists = cursor.fetchone()
                    if not column_exists:
                        cursor.execute(
                            "ALTER TABLE file_conversion_users ADD COLUMN remaining_times INT DEFAULT 20"
                        )

                cursor.execute(
                    "SELECT * FROM file_conversion_users WHERE username = 'admin'"
                )
                admin_exists = cursor.fetchone()

                if not admin_exists:
                    salt = uuid.uuid4().hex
                    password = hashlib.sha256(
                        ('admin_password_placeholder' + salt).encode()
                    ).hexdigest()
                    cursor.execute(
                        """INSERT INTO file_conversion_users
                        (username, email, password, salt, is_admin, is_block, expiration_date, remaining_times)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
                        ('admin', '1822778449@qq.com', password, salt,
                         True, False, '2099-12-31 23:59:59', 9999)
                    )

                conn.commit()
                cursor.close()
                conn.close()

                # 初始化连接池
                for _ in range(3):
                    conn = DatabaseManager.create_connection()
                    if conn:
                        DatabaseManager.connection_pool.put(conn)

        except Error as e:
            print(f"数据库初始化错误: {e}")

    @classmethod
    def _clear_connection_pool(cls):
        """清空连接池"""
        with cls.pool_lock:
            while not cls.connection_pool.empty():
                try:
                    conn = cls.connection_pool.get_nowait()
                    conn.close()
                except Exception:
                    pass

    @staticmethod
    def register_user(username, email, password, is_admin=False,
                      is_block=False, expiration_days=30):
        """注册新用户"""
        conn = None
        try:
            conn = DatabaseManager.get_connection()
            if conn:
                cursor = conn.cursor()

                cursor.execute(
                    "SELECT * FROM file_conversion_users WHERE username = %s",
                    (username,)
                )
                if cursor.fetchone():
                    return False, "用户名已存在"

                if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
                    return False, "邮箱格式不正确"

                cursor.execute(
                    "SELECT * FROM file_conversion_users WHERE email = %s",
                    (email,)
                )
                if cursor.fetchone():
                    return False, "邮箱已存在"

                salt = uuid.uuid4().hex
                password_hash = hashlib.sha256(
                    (password + salt).encode()
                ).hexdigest()
                expiration_date = datetime.now() + timedelta(days=expiration_days)

                cursor.execute(
                    """INSERT INTO file_conversion_users
                    (username, email, password, salt, is_admin, is_block,
                     expiration_date, remaining_times)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
                    (username, email, password_hash, salt, is_admin,
                     is_block, expiration_date, 20)
                )

                conn.commit()
                cursor.close()
                return True, "注册成功"
        except Error as e:
            if conn:
                conn.rollback()  # 事务回滚
            return False, f"注册失败: {e}"
        finally:
            if conn:
                DatabaseManager.return_connection(conn)
        return False, "注册失败"

    @staticmethod
    def authenticate_user(username_or_email, password, login_type='times'):
        """验证用户登录"""
        conn = None
        try:
            conn = DatabaseManager.get_connection()
            if conn:
                cursor = conn.cursor(dictionary=True)

                cursor.execute(
                    """SELECT id, username, email, password, salt, is_admin,
                             is_block, expiration_date, remaining_times
                    FROM file_conversion_users
                    WHERE username = %s OR email = %s""",
                    (username_or_email, username_or_email)
                )
                user = cursor.fetchone()

                if not user:
                    return False, None, "用户名或邮箱不存在"

                input_hash = hashlib.sha256(
                    (password + user['salt']).encode()
                ).hexdigest()
                if input_hash != user['password']:
                    return False, None, "密码错误"

                if user['is_block']:
                    return False, None, "账户被封禁，请联系管理员"

                if login_type == 'time':
                    if datetime.now() > user['expiration_date']:
                        return False, None, "账户已过期，请联系管理员续期"
                elif login_type == 'times':
                    if user['remaining_times'] <= 0:
                        return False, None, "剩余次数不足，请联系管理员充值"

                cursor.close()
                return True, user, "登录成功"
        except Error as e:
            return False, None, f"登录失败: {e}"
        finally:
            if conn:
                DatabaseManager.return_connection(conn)
        return False, None, "登录失败"

    @staticmethod
    def get_user_by_username(username):
        conn = None
        try:
            conn = DatabaseManager.get_connection()
            if conn:
                cursor = conn.cursor(dictionary=True)
                cursor.execute(
                    """SELECT id, username, email, is_admin, is_block,
                             expiration_date, remaining_times
                    FROM file_conversion_users WHERE username = %s""",
                    (username,)
                )
                user = cursor.fetchone()
                cursor.close()
                return user
        except Error as e:
            print(f"获取用户信息错误: {e}")
        finally:
            if conn:
                DatabaseManager.return_connection(conn)
        return None

    @staticmethod
    def update_user_expiration(username, days_to_add):
        """更新用户过期时间"""
        conn = None
        try:
            conn = DatabaseManager.get_connection()
            if conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT expiration_date FROM file_conversion_users WHERE username = %s",
                    (username,)
                )
                result = cursor.fetchone()
                if not result:
                    return False, "用户不存在"
                current_expiration = result[0] or datetime.now()
                new_expiration = current_expiration + timedelta(days=days_to_add)
                cursor.execute(
                    "UPDATE file_conversion_users SET expiration_date = %s WHERE username = %s",
                    (new_expiration, username)
                )
                conn.commit()
                cursor.close()
                return True, f"成功更新用户 {username} 的过期时间至 {new_expiration}"
        except Error as e:
            if conn:
                conn.rollback()  # 事务回滚
            return False, f"更新失败: {e}"
        finally:
            if conn:
                DatabaseManager.return_connection(conn)
        return False, "更新失败"

    @staticmethod
    def block_user(username):
        conn = None
        try:
            conn = DatabaseManager.get_connection()
            if conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT is_block FROM file_conversion_users WHERE username = %s",
                    (username,)
                )
                result = cursor.fetchone()
                if not result:
                    return False, "用户不存在"
                new_state = 1 if result[0] == 0 else 0
                cursor.execute(
                    "UPDATE file_conversion_users SET is_block = %s WHERE username = %s",
                    (new_state, username)
                )
                conn.commit()
                cursor.close()
                status = '锁定' if new_state == 1 else '解锁'
                return True, f"成功{status}用户 {username}"
        except Error as e:
            if conn:
                conn.rollback()  # 事务回滚
            return False, f"更新失败: {e}"
        finally:
            if conn:
                DatabaseManager.return_connection(conn)
        return False, "更新失败"

    @staticmethod
    def get_all_users():
        conn = None
        try:
            conn = DatabaseManager.get_connection()
            if conn:
                cursor = conn.cursor(dictionary=True)
                cursor.execute(
                    """SELECT id, email, username, is_admin, is_block,
                             expiration_date, remaining_times
                    FROM file_conversion_users ORDER BY is_admin DESC, username"""
                )
                users = cursor.fetchall()
                cursor.close()
                return True, users
        except Error as e:
            return False, f"获取失败: {e}"
        finally:
            if conn:
                DatabaseManager.return_connection(conn)
        return False, "获取失败"

    @staticmethod
    def increase_user_times(username, times_to_add):
        conn = None
        try:
            conn = DatabaseManager.get_connection()
            if conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT remaining_times FROM file_conversion_users WHERE username = %s",
                    (username,)
                )
                result = cursor.fetchone()
                if not result:
                    return False, "用户不存在"
                current_times = result[0] or 0
                new_times = current_times + times_to_add
                cursor.execute(
                    "UPDATE file_conversion_users SET remaining_times = %s WHERE username = %s",
                    (new_times, username)
                )
                conn.commit()
                cursor.close()
                return True, f"成功为用户 {username} 增加 {times_to_add} 次，当前剩余 {new_times} 次"
        except Error as e:
            if conn:
                conn.rollback()  # 事务回滚
            return False, f"增加次数失败: {e}"
        finally:
            if conn:
                DatabaseManager.return_connection(conn)
        return False, "增加次数失败"

    @staticmethod
    def decrease_user_times(username, times_to_decrease=1):
        conn = None
        try:
            conn = DatabaseManager.get_connection()
            if conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT remaining_times FROM file_conversion_users WHERE username = %s",
                    (username,)
                )
                result = cursor.fetchone()
                if not result:
                    return False, "用户不存在"
                current_times = result[0] or 0
                new_times = max(0, current_times - times_to_decrease)
                cursor.execute(
                    "UPDATE file_conversion_users SET remaining_times = %s WHERE username = %s",
                    (new_times, username)
                )
                conn.commit()
                cursor.close()
                return True, f"成功减少用户 {username} {times_to_decrease} 次，当前剩余 {new_times} 次"
        except Error as e:
            if conn:
                conn.rollback()  # 事务回滚
            print(f"减少次数数据库错误: {e}")
            return False, f"减少次数失败: {e}"
        finally:
            if conn:
                DatabaseManager.return_connection(conn)
        return False, "减少次数失败"
