import os
import uuid
from flask import Blueprint, render_template, request, jsonify, session, redirect, \
    url_for, flash, send_file
from werkzeug.utils import secure_filename

from config import Config
from converter.converter_engine import Function
from database.db_manager import DatabaseManager

converter_bp = Blueprint('converter', __name__)

# 模式配置
MODE_LIST = [
    'word转pdf', 'pdf转word', '图片转pdf', 'pdf转图片',
    'csv转excel', 'excel转csv', 'PDF OCR识别', '图片OCR识别',
    '图片转ppt', 'pdf合并'
]

# 每种模式需要的输入类型
MODE_INPUT_TYPE = {
    'word转pdf': 'file',
    'pdf转word': 'file',
    '图片转pdf': 'directory',
    'pdf转图片': 'file',
    'csv转excel': 'file',
    'excel转csv': 'file',
    'PDF OCR识别': 'file',
    '图片OCR识别': 'file',
    '图片转ppt': 'directory',
    'pdf合并': 'files',
}

# 输入文件扩展名映射
MODE_EXTENSIONS = {
    'word转pdf': '.docx',
    'pdf转word': '.pdf',
    '图片转pdf': None,
    'pdf转图片': '.pdf',
    'csv转excel': '.csv',
    'excel转csv': '.xlsx,.xls',
    'PDF OCR识别': '.pdf',
    '图片OCR识别': '.jpg,.jpeg,.png',
    '图片转ppt': None,
    'pdf合并': '.pdf',
}

# 输出文件扩展名映射
MODE_OUTPUT_EXT = {
    'word转pdf': '.pdf',
    'pdf转word': '.docx',
    '图片转pdf': '.pdf',
    'pdf转图片': None,
    'csv转excel': '.xlsx',
    'excel转csv': '.csv',
    'PDF OCR识别': '.txt',
    '图片OCR识别': '.txt',
    '图片转ppt': '.pptx',
    'pdf合并': '.pdf',
}


# 模式名到函数名的映射
MODE_TO_FUNCTION = {
    'word转pdf': 'word_to_pdf',
    'pdf转word': 'pdf_to_word',
    '图片转pdf': 'image_to_pdf',
    'pdf转图片': 'pdf_to_image',
    'csv转excel': 'csv_to_excel',
    'excel转csv': 'excel_to_csv',
    'PDF OCR识别': 'pdf_ocr',
    '图片OCR识别': 'image_ocr',
    '图片转ppt': 'img_to_ppt',
    'pdf合并': 'merge_pdf',
}


def login_required():
    """检查用户是否登录"""
    if 'username' not in session:
        flash('请先登录', 'error')
        return redirect(url_for('auth.login'))


@converter_bp.route('/')
def index():
    if 'username' not in session:
        return redirect(url_for('auth.login'))

    user = DatabaseManager.get_user_by_username(session['username'])
    if not user:
        session.clear()
        return redirect(url_for('auth.login'))

    # 检查是否被封禁，封禁则踢出登录
    if user.get('is_block'):
        session.clear()
        flash('您的账户已被封禁', 'error')
        return redirect(url_for('auth.login'))

    return render_template(
        'index.html',
        modes=MODE_LIST,
        user=user,
        login_type=session.get('login_type', 'times')
    )


@converter_bp.route('/convert', methods=['POST'])
def convert():
    if 'username' not in session:
        return jsonify({'success': False, 'message': '请先登录'})

    mode = request.form.get('mode', '')
    if mode not in MODE_LIST:
        return jsonify({'success': False, 'message': '无效的转换模式'})

    # 验证用户权限
    user = DatabaseManager.get_user_by_username(session['username'])
    if not user:
        return jsonify({'success': False, 'message': '用户不存在'})
    if user['is_block']:
        return jsonify({'success': False, 'message': '账户已被封禁'})

    login_type = session.get('login_type', 'times')
    if login_type == 'time':
        from datetime import datetime
        if datetime.now() > user['expiration_date']:
            return jsonify({'success': False, 'message': '账户已过期'})
    elif login_type == 'times':
        if user['remaining_times'] <= 0:
            return jsonify({'success': False, 'message': '剩余次数不足'})

    # 生成唯一的任务ID
    task_id = uuid.uuid4().hex
    input_type = MODE_INPUT_TYPE.get(mode, 'file')

    try:
        # 处理文件上传
        input_paths = []
        if input_type == 'file':
            file = request.files.get('file')
            if not file or file.filename == '':
                return jsonify({'success': False, 'message': '请选择文件'})
            filename = secure_filename(file.filename)
            save_path = os.path.join(Config.UPLOAD_FOLDER, f'{task_id}_{filename}')
            file.save(save_path)
            input_paths = [save_path]

        elif input_type == 'files':
            files = request.files.getlist('files')
            if not files or len(files) == 0:
                return jsonify({'success': False, 'message': '请选择文件'})
            for file in files:
                if file and file.filename != '':
                    filename = secure_filename(file.filename)
                    save_path = os.path.join(
                        Config.UPLOAD_FOLDER, f'{task_id}_{filename}'
                    )
                    file.save(save_path)
                    input_paths.append(save_path)

        elif input_type == 'directory':
            files = request.files.getlist('files')
            if not files or len(files) == 0:
                return jsonify({'success': False, 'message': '请选择文件'})
            dir_path = os.path.join(Config.UPLOAD_FOLDER, task_id)
            os.makedirs(dir_path, exist_ok=True)
            for file in files:
                if file and file.filename != '':
                    filename = secure_filename(file.filename)
                    file.save(os.path.join(dir_path, filename))
            input_paths = [dir_path]

        # 确定输出路径
        if mode == 'pdf合并':
            output_path = os.path.join(
                Config.OUTPUT_FOLDER, f'{task_id}_merged.pdf'
            )
            result = Function.merge_pdf(input_paths, output_path)
        elif input_type == 'directory':
            output_path = os.path.join(
                Config.OUTPUT_FOLDER,
                f'{task_id}{MODE_OUTPUT_EXT.get(mode, ".pdf")}'
            )
            result = getattr(Function, MODE_TO_FUNCTION[mode])(
                input_paths[0], output_path
            )
        else:
            output_path = os.path.join(
                Config.OUTPUT_FOLDER,
                f'{task_id}_{os.path.basename(input_paths[0])}'
            )
            # 替换扩展名
            ext = MODE_OUTPUT_EXT.get(mode, '')
            if ext:
                base, _ = os.path.splitext(output_path)
                output_path = base + ext

            func_name = MODE_TO_FUNCTION.get(mode)
            if not func_name:
                return jsonify({'success': False, 'message': '无效的转换模式'})

            result = getattr(Function, func_name)(input_paths[0], output_path)

        if result:
            # 扣除使用次数（并检查返回值）
            if login_type == 'times':
                success, msg = DatabaseManager.decrease_user_times(
                    session['username'], 1
                )
                if not success:
                    print(f"扣减次数失败: {msg}")
                else:
                    print(f"扣减次数成功: {msg}")

                # 重新从数据库获取最新用户信息，刷新 session
                updated_user = DatabaseManager.get_user_by_username(
                    session['username']
                )
                if updated_user:
                    session['remaining_times'] = updated_user.get(
                        'remaining_times', 0
                    )

            return jsonify({
                'success': True,
                'message': '转换成功',
                'download_url': url_for(
                    'converter.download', filename=os.path.basename(output_path)
                )
            })
        else:
            return jsonify({'success': False, 'message': '转换失败，请检查文件格式或联系管理员'})

    except Exception as e:
        return jsonify({'success': False, 'message': f'转换出错: {str(e)}'})


@converter_bp.route('/download/<filename>')
def download(filename):
    """下载转换后的文件"""
    if 'username' not in session:
        return redirect(url_for('auth.login'))

    # 安全检查：防止路径穿越
    safe_path = os.path.normpath(
        os.path.join(Config.OUTPUT_FOLDER, filename)
    )
    if not safe_path.startswith(os.path.normpath(Config.OUTPUT_FOLDER)):
        return jsonify({'success': False, 'message': '无效的文件路径'})

    if not os.path.exists(safe_path):
        return jsonify({'success': False, 'message': '文件不存在或已过期'})

    return send_file(safe_path, as_attachment=True)
