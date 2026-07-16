# FileConverter 🪄

**多格式文件在线转换工具** — 支持 Word、Excel、PPT、PDF、图片、Markdown、HTML 等格式互转，带用户管理、管理员面板、IP 分析与封禁功能。

![Python](https://img.shields.io/badge/Python-3.8%2B-blue)
![Flask](https://img.shields.io/badge/Flask-3.0-black)
![License](https://img.shields.io/badge/License-MIT-green)

---

## ✨ 功能特性

### 📐 文件转换
| 模式 | 说明 |
|------|------|
| Word ↔ PDF | .docx ↔ .pdf |
| Excel ↔ CSV / PDF | .xlsx ↔ .csv / .xlsx → .pdf |
| PPT → PDF | .pptx → .pdf |
| 图片 → PDF / PPT | .jpg/.png → .pdf / .pptx |
| PDF → 图片 / Word | .pdf → .jpg / .docx |
| PDF 合并 | 合并多个 PDF 为一个 |
| MD / HTML → PDF | 通过 Word 引擎渲染导出 |
| OCR 识别 | PDF / 图片文字识别 (chi_sim+eng) |

### 👤 用户系统
- 邮箱验证码注册
- 密码找回
- 按次数 / 按时间两种计费模式
- 管理员后台管理用户

### 🛡️ 安全防护
- IP 访问记录与统计分析
- IP 封禁（临时/永久）
- 请求频率与趋势图

---

## 🛠 技术栈

| 层 | 技术 |
|---|------|
| 后端 | Python + Flask |
| 数据库 | MySQL (mysql-connector-python) |
| 转换引擎 | Word/Excel/PPT COM (Windows)、pdf2docx、PyMuPDF、Tesseract OCR |
| 前端 | Bootstrap 5、jQuery、Font Awesome |
| 模板 | Jinja2 |

> **注意**：Word/Excel/PPT 转换依赖 Microsoft Office COM 组件，需在 Windows 环境运行。

---

## 🚀 快速开始

### 1. 克隆并配置环境

```bash
git clone <repo-url>
cd FileConverter
python -m venv .venv
source .venv/Scripts/activate  # Windows
pip install -r requirements
```

### 2. 配置环境变量

复制 `.env.example` 为 `.env`，填入真实配置：

```bash
cp .env.example .env
```

编辑 `.env`：

```ini
SECRET_KEY=你的随机密钥
DB_ACCOUNT=数据库用户名
DB_PASSWORD=数据库密码
DB=数据库名
MAIL_USER=你的QQ邮箱
MAIL_PASSWORD=QQ邮箱SMTP授权码
ADMIN_PASSWORD=管理员密码
```

### 3. 启动

```bash
python app.py
# 或
start.bat
```

访问 `http://localhost:5000`，系统会自动初始化数据库和表。

---

## ⚙️ 配置说明

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `SECRET_KEY` | Flask Session 签名密钥 | **必填** |
| `FLASK_DEBUG` | 调试模式 (1/0) | `0` |
| `PORT` | 服务端口 | `5000` |
| `DB_ACCOUNT` | MySQL 用户名 | **必填** |
| `DB_PASSWORD` | MySQL 密码 | **必填** |
| `DB` | 数据库名 | **必填** |
| `MAIL_HOST` | SMTP 服务器 | `smtp.qq.com` |
| `MAIL_PORT` | SMTP 端口 | `465` |
| `MAIL_USER` | SMTP 邮箱 | **必填** |
| `MAIL_PASSWORD` | SMTP 授权码 | **必填** |
| `ADMIN_PASSWORD` | 管理员密码 | **必填** |

---

## 📁 项目结构

```
FileConverter/
├── app.py                    # Flask 入口
├── config.py                 # 配置加载
├── requirements              # Python 依赖
├── start.bat                 # Windows 启动脚本
├── converter/
│   ├── converter_engine.py   # 文件转换引擎
├── database/
│   └── db_manager.py         # 数据库管理（连接池 + ORM）
├── routes/
│   ├── auth.py               # 登录/注册/密码重置
│   ├── converter.py          # 转换/下载/联系
│   └── admin.py              # 管理面板/IP封禁
├── templates/                # Jinja2 模板
├── static/
│   └── css/style.css         # 全局样式
├── utils/
│   └── mail.py               # 邮件发送
├── uploads/                  # 上传临时文件
└── outputs/                  # 转换结果文件
```

---

## 📄 License

MIT
