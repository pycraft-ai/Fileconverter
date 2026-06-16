import os
import shutil
import threading
import signal
from datetime import datetime

import pandas as pd
import pytesseract
from PIL import Image
from pdf2docx import Converter
from pdf2image import convert_from_path
from pdfminer.high_level import extract_text
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches
from PyPDF2 import PdfMerger


class TimeoutError(Exception):
    """OCR处理超时异常"""
    pass


def _timeout_handler(signum, frame):
    raise TimeoutError("OCR处理超时")


class Function:
    """文件转换引擎（从原 File_converter.py 提取）"""

    # Word COM 组件锁（COM 不是线程安全的，需要互斥访问）
    _word_lock = threading.Lock()

    @staticmethod
    def word_to_pdf(wordPath, pdfPath):
        """
        Word 转 PDF
        注意: 需要本机安装 Microsoft Word，仅 Windows 可用
        """
        import pythoncom
        with Function._word_lock:
            try:
                # 初始化 COM 组件（线程级别）
                pythoncom.CoInitialize()

                # 清除 gen_py 缓存，解决 'CLSIDToClassMap' 错误
                gen_py_path = os.path.join(
                    os.environ.get('TEMP', os.environ.get('TMP', '')),
                    'gen_py'
                )
                if os.path.exists(gen_py_path):
                    shutil.rmtree(gen_py_path, ignore_errors=True)

                # 使用 Dispatch 替代 EnsureDispatch，绕过缓存问题
                from win32com.client import Dispatch
                word = Dispatch('Word.Application')
                word.DisplayAlerts = 0  # 不显示警告对话框
                word.Visible = False    # 不显示 Word 窗口

                # 转换为绝对路径并确保使用长路径格式
                absWordPath = os.path.abspath(wordPath)
                absPdfPath = os.path.abspath(pdfPath)

                # 使用数值常量替代 constants.*，避免 Dispatch 模式下类型库加载失败
                doc = word.Documents.Open(absWordPath, ReadOnly=1)
                doc.ExportAsFixedFormat(
                    absPdfPath,
                    17,      # wdExportFormatPDF
                    Item=0,  # wdExportDocumentWithMarkup
                    CreateBookmarks=1  # wdExportCreateHeadingBookmarks
                )
                doc.Close(False)
                word.Quit(0)  # wdDoNotSaveChanges

                # 清理 COM
                pythoncom.CoUninitialize()
                return True
            except Exception as e:
                print(f"Word转PDF失败: {e}")
                try:
                    pythoncom.CoUninitialize()
                except:
                    pass
                return False

    @staticmethod
    def pdf_to_word(pdfPath, wordPath):
        """PDF 转 Word"""
        try:
            cv = Converter(pdfPath)
            cv.convert(wordPath, start=0, end=None)
            cv.close()
            return True
        except Exception as e:
            print(f"PDF转Word失败: {e}")
            return False

    @staticmethod
    def image_to_pdf(imagePath, pdfPath):
        """图片 转 PDF（逐张处理，避免内存OOM）"""
        try:
            import re
            image_files = []
            for file in os.listdir(imagePath):
                if file.lower().endswith(('.jpg', '.jpeg', '.png')):
                    image_files.append(os.path.join(imagePath, file))
            if not image_files:
                return False
            
            # 使用自然排序
            def natural_sort_key(s):
                return [int(text) if text.isdigit() else text.lower()
                        for text in re.split(r'(\d+)', os.path.basename(s))]
            image_files.sort(key=natural_sort_key)
            
            # 逐张处理，不一次加载所有图片到内存
            first_img = Image.open(image_files[0]).convert('RGB')
            if len(image_files) == 1:
                first_img.save(pdfPath, format='PDF', dpi=(150, 150))
                first_img.close()
            else:
                # 逐张打开、添加、关闭
                rest_images = []
                for img_path in image_files[1:]:
                    img = Image.open(img_path).convert('RGB')
                    rest_images.append(img)
                first_img.save(
                    pdfPath, format='PDF', dpi=(150, 150),
                    save_all=True, append_images=rest_images
                )
                first_img.close()
                for img in rest_images:
                    img.close()
            return True
        except Exception as e:
            print(f"图片转PDF失败: {e}")
            return False

    @staticmethod
    def pdf_to_image(pdfPath, imageDir):
        """PDF 转 图片"""
        try:
            pages = convert_from_path(pdfPath, 150)
            for index, img in enumerate(pages):
                img.save(
                    os.path.join(imageDir, 'page_%s.jpg' % (index + 1)), 'JPEG'
                )
            return True
        except Exception as e:
            print(f"PDF转图片失败: {e}")
            return False

    @staticmethod
    def csv_to_excel(csvPath, excelPath):
        """CSV 转 Excel"""
        try:
            # 不强制设置 index_col，保留原始数据结构
            data = pd.read_csv(csvPath)
            data.to_excel(excelPath, index=False)
            return True
        except Exception as e:
            print(f"CSV转Excel失败: {e}")
            return False

    @staticmethod
    def excel_to_csv(excelPath, csvPath):
        """Excel 转 CSV"""
        try:
            # 不强制设置 index_col，保留原始数据结构
            data = pd.read_excel(excelPath)
            data.to_csv(csvPath, encoding='utf-8', index=False)
            return True
        except Exception as e:
            print(f"Excel转CSV失败: {e}")
            return False

    @staticmethod
    def pdf_ocr(pdfPath, outputPath):
        """PDF OCR 文字识别（带超时控制，仅Linux/macOS有效）"""
        try:
            # 设置超时时间（60秒），仅非 Windows 可用
            if os.name != 'nt':
                signal.signal(signal.SIGALRM, _timeout_handler)
                signal.alarm(60)

            text = extract_text(pdfPath)
            if len(text.strip()) < 10:
                pages = convert_from_path(pdfPath, 300)
                text = ""
                for page in pages:
                    text += pytesseract.image_to_string(
                        page, lang='chi_sim+eng'
                    ) + "\n"
            with open(outputPath, 'w', encoding='utf-8') as f:
                f.write(text)

            if os.name != 'nt':
                signal.alarm(0)
            return True
        except TimeoutError:
            print("PDF OCR超时")
            return False
        except Exception as e:
            if os.name != 'nt':
                signal.alarm(0)
            print(f"PDF OCR失败: {e}")
            return False

    @staticmethod
    def image_ocr(imagePath, outputPath):
        """图片 OCR 文字识别（带超时控制，仅Linux/macOS有效）"""
        try:
            # 设置超时时间（60秒）
            if os.name != 'nt':
                signal.signal(signal.SIGALRM, _timeout_handler)
                signal.alarm(60)

            if os.path.isfile(imagePath):
                text = pytesseract.image_to_string(
                    Image.open(imagePath), lang='chi_sim+eng'
                )
                with open(outputPath, 'w', encoding='utf-8') as f:
                    f.write(text)
                if os.name != 'nt':
                    signal.alarm(0)
                return True
            elif os.path.isdir(imagePath):
                all_text = ""
                for file in os.listdir(imagePath):
                    if file.lower().endswith(('.jpg', '.jpeg', '.png')):
                        img_path = os.path.join(imagePath, file)
                        text = pytesseract.image_to_string(
                            Image.open(img_path), lang='chi_sim+eng'
                        )
                        all_text += f"=== {file} ===\n{text}\n\n"
                if all_text:
                    with open(outputPath, 'w', encoding='utf-8') as f:
                        f.write(all_text)
                    if os.name != 'nt':
                        signal.alarm(0)
                    return True
                if os.name != 'nt':
                    signal.alarm(0)
                return False
            if os.name != 'nt':
                signal.alarm(0)
            return False
        except TimeoutError:
            print("图片 OCR超时")
            return False
        except Exception as e:
            if os.name != 'nt':
                signal.alarm(0)
            print(f"图片OCR失败: {e}")
            return False

    @staticmethod
    def img_to_ppt(imageDir, pptPath):
        """图片 转 PPT"""
        try:
            supported_formats = ('.png', '.jpg', '.jpeg', '.bmp', '.gif', '.tiff')
            image_files = []
            for file in os.listdir(imageDir):
                if file.lower().endswith(supported_formats):
                    image_files.append(os.path.join(imageDir, file))
            
            if not image_files:
                return False
            
            # 使用自然排序
            import re
            def natural_sort_key(s):
                return [int(text) if text.isdigit() else text.lower()
                        for text in re.split(r'(\d+)', os.path.basename(s))]
            image_files.sort(key=natural_sort_key)

            prs = Presentation()
            prs.slide_width = Inches(16)
            prs.slide_height = Inches(9)

            # 第一张作为封面
            first_image = image_files[0]
            title_slide_layout = prs.slide_layouts[0]
            slide = prs.slides.add_slide(title_slide_layout)
            for shape in slide.placeholders:
                element = shape.element
                parent = element.getparent()
                parent.remove(element)
            background = slide.shapes.add_shape(
                MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height
            )
            background.fill.background()
            pic = slide.shapes.add_picture(
                first_image, 0, 0,
                width=prs.slide_width, height=prs.slide_height
            )

            # 剩余图片
            for image_file in image_files[1:]:
                slide = prs.slides.add_slide(prs.slide_layouts[5])
                for shape in slide.placeholders:
                    element = shape.element
                    parent = element.getparent()
                    parent.remove(element)
                background = slide.shapes.add_shape(
                    MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height
                )
                background.fill.background()
                slide.shapes.add_picture(
                    image_file, 0, 0,
                    width=prs.slide_width, height=prs.slide_height
                )

            prs.save(pptPath)
            return True
        except Exception as e:
            print(f"图片转PPT失败: {e}")
            return False

    @staticmethod
    def merge_pdf(pdf_list, output_path):
        """合并 PDF"""
        try:
            merger = PdfMerger()
            for pdf in pdf_list:
                merger.append(pdf)
            merger.write(output_path)
            merger.close()
            return True
        except Exception as e:
            print(f"合并PDF失败: {e}")
            return False
