import os
import shutil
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


class Function:
    """文件转换引擎（从原 File_converter.py 提取）"""

    @staticmethod
    def word_to_pdf(wordPath, pdfPath):
        """
        Word 转 PDF
        注意: 需要本机安装 Microsoft Word，仅 Windows 可用
        """
        try:
            from win32com.client import constants, gencache
            word = gencache.EnsureDispatch('Word.Application')
            doc = word.Documents.Open(wordPath, ReadOnly=1)
            doc.ExportAsFixedFormat(
                pdfPath,
                constants.wdExportFormatPDF,
                Item=constants.wdExportDocumentWithMarkup,
                CreateBookmarks=constants.wdExportCreateHeadingBookmarks
            )
            word.Quit(constants.wdDoNotSaveChanges)
            return True
        except Exception as e:
            print(f"Word转PDF失败: {e}")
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
        """图片 转 PDF"""
        try:
            image_files = []
            for file in os.listdir(imagePath):
                if file.lower().endswith(('.jpg', '.jpeg', '.png')):
                    image_files.append(os.path.join(imagePath, file))
            if not image_files:
                return False
            images = [Image.open(img).convert('RGB') for img in image_files]
            if len(images) == 1:
                images[0].save(pdfPath, format='PDF', dpi=(150, 150))
            else:
                images[0].save(
                    pdfPath, format='PDF', dpi=(150, 150),
                    save_all=True, append_images=images[1:]
                )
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
            data = pd.read_csv(csvPath, index_col=0)
            data.to_excel(excelPath)
            return True
        except Exception as e:
            print(f"CSV转Excel失败: {e}")
            return False

    @staticmethod
    def excel_to_csv(excelPath, csvPath):
        """Excel 转 CSV"""
        try:
            data = pd.read_excel(excelPath, index_col=0)
            data.to_csv(csvPath, encoding='utf-8')
            return True
        except Exception as e:
            print(f"Excel转CSV失败: {e}")
            return False

    @staticmethod
    def pdf_ocr(pdfPath, outputPath):
        """PDF OCR 文字识别"""
        try:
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
            return True
        except Exception as e:
            print(f"PDF OCR失败: {e}")
            return False

    @staticmethod
    def image_ocr(imagePath, outputPath):
        """图片 OCR 文字识别"""
        try:
            if os.path.isfile(imagePath):
                text = pytesseract.image_to_string(
                    Image.open(imagePath), lang='chi_sim+eng'
                )
                with open(outputPath, 'w', encoding='utf-8') as f:
                    f.write(text)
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
                    return True
                return False
            return False
        except Exception as e:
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
            image_files.sort()
            if not image_files:
                return False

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
