# -*- coding: utf-8 -*-
"""
家教备课 PPT 生成器
依赖：pip install python-pptx Pillow requests
"""
import os
import base64
import requests
from io import BytesIO
from PIL import Image
from pptx import Presentation
from pptx.util import Cm, Pt, Inches, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import nsmap

# 尝试导入model_service，如果失败则跳过AI功能
try:
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
    from model_service import GiteeAIModelService
    AI_SERVICE_AVAILABLE = True
except ImportError:
    AI_SERVICE_AVAILABLE = False


# 配色方案
COLOR_PRIMARY = RGBColor(30, 58, 95)      # 深蓝色 - 标题栏
COLOR_SECONDARY = RGBColor(245, 245, 245) # 浅灰色 - 背景
COLOR_ACCENT = RGBColor(230, 126, 34)     # 橙色 - 重点标注
COLOR_TEXT = RGBColor(51, 51, 51)         # 深灰色 - 文字
COLOR_WHITE = RGBColor(255, 255, 255)     # 白色
COLOR_HEADER_BG = RGBColor(217, 217, 217) # 表头背景色

# 尺寸常量（16:9 比例）
SLIDE_WIDTH = Cm(33.867)
SLIDE_HEIGHT = Cm(19.05)


def set_text_style(paragraph, font_name='黑体', font_size=18, bold=False, color=COLOR_TEXT, align=PP_ALIGN.LEFT):
    """设置文本样式"""
    paragraph.alignment = align
    for run in paragraph.runs:
        run.font.name = font_name
        run.font.size = Pt(font_size)
        run.font.bold = bold
        run.font.color.rgb = color


def add_title_shape(slide, text, left, top, width, height, font_size=28, bold=True, color=COLOR_WHITE):
    """添加标题文本框"""
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = COLOR_PRIMARY
    shape.line.fill.background()

    tf = shape.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    for run in p.runs:
        run.font.name = '黑体'
        run.font.size = Pt(font_size)
        run.font.bold = bold
        run.font.color.rgb = color
    shape.text_frame.paragraphs[0].text = text
    return shape


def add_content_box(slide, left, top, width, height, fill_color=None):
    """添加内容文本框"""
    shape = slide.shapes.add_textbox(left, top, width, height)
    if fill_color:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill_color
    return shape


def add_slide_title(slide, title_text):
    """添加页面标题栏"""
    add_title_shape(slide, title_text, Cm(0), Cm(0), SLIDE_WIDTH, Cm(1.8), font_size=28)


def add_bullet_text(text_frame, items, font_size=16, bullet=True):
    """添加项目符列表"""
    for i, item in enumerate(items):
        if i == 0:
            p = text_frame.paragraphs[0]
        else:
            p = text_frame.add_paragraph()
        p.text = f"• {item}" if bullet else item
        p.font.size = Pt(font_size)
        p.font.name = '宋体'
        p.font.color.rgb = COLOR_TEXT
        p.space_after = Pt(6)


def _download_image(url: str) -> Image.Image:
    """从URL下载图片并返回PIL Image对象"""
    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        return Image.open(BytesIO(response.content))
    except Exception:
        return None


def _decode_base64_image(b64_data: str) -> Image.Image:
    """从base64数据解码图片并返回PIL Image对象"""
    try:
        image_data = base64.b64decode(b64_data)
        return Image.open(BytesIO(image_data))
    except Exception:
        return None


def _save_temp_image(image: Image.Image, student_name: str, topic: str, index: int) -> str:
    """保存临时图片到教案文件夹"""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    folder_path = os.path.join(script_dir, '..', '..', '..', '..', '..', '教案')
    if not os.path.exists(folder_path):
        os.makedirs(folder_path)

    filename = f"{student_name}_{topic}_配图_{index}.png"
    filepath = os.path.join(folder_path, filename)
    image.save(filepath, 'PNG')
    return filepath


def _generate_ai_image(prompt: str, api_key: str) -> Image.Image:
    """调用AI生成图片"""
    if not AI_SERVICE_AVAILABLE:
        return None

    service = GiteeAIModelService(api_key)
    result = service.generate_image(
        prompt=prompt,
        size="1024x1024",
        n=1
    )

    if result["success"] and result["images"]:
        image_url = result["images"][0]
        if image_url.startswith("data:"):
            # base64格式
            b64_data = image_url.split(",")[1] if "," in image_url else image_url
            return _decode_base64_image(b64_data)
        else:
            # URL格式
            return _download_image(image_url)
    return None


def add_image_to_slide(slide, image_path: str, left: Cm, top: Cm, width: Cm = None, height: Cm = None):
    """向幻灯片添加图片，自动计算尺寸以保持比例"""
    if not os.path.exists(image_path):
        return

    try:
        img = Image.open(image_path)
        img_width, img_height = img.size

        # 如果没有指定尺寸，根据图片比例计算
        if width is None and height is None:
            # 默认最大宽度10cm，保持比例
            max_width = Cm(10)
            ratio = img_width / img_height
            if ratio > 1:
                width = max_width
                height = Cm(max_width / ratio)
            else:
                height = max_width
                width = Cm(max_width * ratio)
        elif width is None:
            ratio = img_width / img_height
            width = Cm(height * ratio)
        elif height is None:
            ratio = img_width / img_height
            height = Cm(width / ratio)

        pic = slide.shapes.add_picture(image_path, left, top, width, height)
        return pic
    except Exception:
        return None


def create_teaching_ppt(student_info, plan_content, output_path=None, api_key=None):
    """
    生成教学 PPT

    参数:
        student_info: dict, 学生信息
            - name: 学生姓名
            - subject: 科目
            - grade: 年级
            - textbook: 教材版本
            - topic: 课题
            - school_type: 学校类型
            - exam_type: 考试类型
            - weak_points: 薄弱点
            - learning_style: 学习风格
            - teaching_style: 教学风格
            - duration: 课时长（分钟）
            - date: 日期

        plan_content: dict, 教案内容
            - teaching_objectives: 教学目标
            - key_points: 重点
            - difficult_points: 难点
            - common_mistakes: 常见误区
            - time_allocation: 时间分配 [{环节, 时长, 要点}]
            - knowledge_points: 知识点 [{名称, 定义, 解释, 考法, 易错}]
            - examples: 例题 [{题, 考点, 解析, 点拨, 变式}]
            - exercises: 随堂练习 [{题, 答案, 解析}]
            - homework_basic: 基础巩固作业 [{题, 用时, 批改重点}]
            - homework_advanced: 能力提升作业 [{题, 用时, 批改重点}]
            - knowledge_summary: 知识清单
            - key_questions: 必问题目
            - mistake_quick_ref: 易错点速查
            - parent_communication: 家长沟通要点

        output_path: str, 输出路径（可选，默认保存到教案文件夹）
        api_key: str, AI图像生成API密钥（可选，不提供则不生成配图）

    返回:
        str, 生成的 PPT 文件路径
    """
    prs = Presentation()
    prs.slide_width = SLIDE_WIDTH
    prs.slide_height = SLIDE_HEIGHT

    # 自动创建教案文件夹
    script_dir = os.path.dirname(os.path.abspath(__file__))
    folder_path = os.path.join(script_dir, '..', '..', '..', '..', '..', '教案')
    if not os.path.exists(folder_path):
        os.makedirs(folder_path)

    # 确定输出路径
    if output_path is None:
        filename = f"{student_info['name']}_{student_info['topic']}_教案.pptx"
        output_path = os.path.join(folder_path, filename)

    # ========== 幻灯片 1: 封面 ==========
    _add_cover_slide(prs, student_info)

    # ========== 幻灯片 2: 目录 ==========
    _add_toc_slide(prs)

    # ========== 幻灯片 3: 教学目标 ==========
    _add_objectives_slide(prs, plan_content)

    # ========== 幻灯片 4: 重难点 ==========
    _add_key_difficult_slide(prs, plan_content)

    # ========== 幻灯片 5: 时间分配 ==========
    _add_time_allocation_slide(prs, plan_content)

    # ========== 幻灯片 6-N: 知识讲解 ==========
    _add_knowledge_slides(prs, plan_content, student_info, api_key)

    # ========== 幻灯片: 例题精讲 ==========
    _add_examples_slides(prs, plan_content)

    # ========== 幻灯片: 随堂练习 ==========
    _add_exercise_slide(prs, plan_content)

    # ========== 幻灯片: 课后作业 ==========
    _add_homework_slide(prs, plan_content)

    # ========== 幻灯片: 总结 ==========
    _add_summary_slide(prs, plan_content)

    prs.save(output_path)
    return output_path


def _add_cover_slide(prs, student_info):
    """添加封面幻灯片"""
    slide_layout = prs.slide_layouts[6]  # 空白布局
    slide = prs.slides.add_slide(slide_layout)

    # 背景
    background = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(0), Cm(0), SLIDE_WIDTH, SLIDE_HEIGHT)
    background.fill.solid()
    background.fill.fore_color.rgb = COLOR_SECONDARY
    background.line.fill.background()

    # 顶部装饰条
    top_bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(0), Cm(0), SLIDE_WIDTH, Cm(3))
    top_bar.fill.solid()
    top_bar.fill.fore_color.rgb = COLOR_PRIMARY
    top_bar.line.fill.background()

    # 主标题
    title_box = slide.shapes.add_textbox(Cm(2), Cm(5), Cm(29.867), Cm(2))
    tf = title_box.text_frame
    p = tf.paragraphs[0]
    p.text = f"{student_info['topic']} 教学课件"
    p.alignment = PP_ALIGN.CENTER
    p.font.name = '黑体'
    p.font.size = Pt(44)
    p.font.bold = True
    p.font.color.rgb = COLOR_PRIMARY

    # 副标题
    sub_box = slide.shapes.add_textbox(Cm(2), Cm(7.5), Cm(29.867), Cm(1))
    tf = sub_box.text_frame
    p = tf.paragraphs[0]
    p.text = f"{student_info['subject']} | {student_info['grade']}"
    p.alignment = PP_ALIGN.CENTER
    p.font.name = '宋体'
    p.font.size = Pt(24)
    p.font.color.rgb = COLOR_TEXT

    # 学生信息
    info_box = slide.shapes.add_textbox(Cm(2), Cm(10), Cm(29.867), Cm(4))
    tf = info_box.text_frame
    tf.word_wrap = True

    info_items = [
        f"学生姓名：{student_info['name']}",
        f"教材版本：{student_info['textbook']}",
        f"课时长：{student_info['duration']} 分钟",
        f"日期：{student_info.get('date', '')}",
    ]

    for i, item in enumerate(info_items):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.text = item
        p.alignment = PP_ALIGN.CENTER
        p.font.name = '宋体'
        p.font.size = Pt(18)
        p.font.color.rgb = COLOR_TEXT
        p.space_after = Pt(8)


def _add_toc_slide(prs):
    """添加目录幻灯片"""
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)
    add_slide_title(slide, "目 录")

    content_box = slide.shapes.add_textbox(Cm(2), Cm(3), Cm(29.867), Cm(14))
    tf = content_box.text_frame
    tf.word_wrap = True

    toc_items = [
        "一、教学目标与重难点",
        "二、教学流程与时间分配",
        "三、知识讲解要点",
        "四、例题精讲",
        "五、随堂练习",
        "六、课后作业",
        "七、备忘总结",
    ]

    for i, item in enumerate(toc_items):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.text = item
        p.font.name = '黑体'
        p.font.size = Pt(24)
        p.font.color.rgb = COLOR_TEXT
        p.space_after = Pt(16)


def _add_objectives_slide(prs, plan_content):
    """添加教学目标幻灯片"""
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)
    add_slide_title(slide, "一、教学目标")

    # 知识与技能目标
    content_box = slide.shapes.add_textbox(Cm(1.5), Cm(2.5), Cm(30), Cm(14))
    tf = content_box.text_frame
    tf.word_wrap = True

    # 知识目标
    p = tf.paragraphs[0]
    p.text = "知识与技能目标："
    p.font.name = '黑体'
    p.font.size = Pt(20)
    p.font.bold = True
    p.font.color.rgb = COLOR_PRIMARY
    p.space_after = Pt(8)

    for obj in plan_content['teaching_objectives']['knowledge']:
        p = tf.add_paragraph()
        p.text = f"• {obj}"
        p.font.name = '宋体'
        p.font.size = Pt(18)
        p.font.color.rgb = COLOR_TEXT
        p.space_after = Pt(6)
        p.level = 1

    # 方法目标
    p = tf.add_paragraph()
    p.text = "过程与方法目标："
    p.font.name = '黑体'
    p.font.size = Pt(20)
    p.font.bold = True
    p.font.color.rgb = COLOR_PRIMARY
    p.space_after = Pt(8)
    p.space_before = Pt(12)

    p = tf.add_paragraph()
    p.text = f"• {plan_content['teaching_objectives']['method']}"
    p.font.name = '宋体'
    p.font.size = Pt(18)
    p.font.color.rgb = COLOR_TEXT


def _add_key_difficult_slide(prs, plan_content):
    """添加重难点幻灯片"""
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)
    add_slide_title(slide, "一、重难点与常见误区")

    content_box = slide.shapes.add_textbox(Cm(1.5), Cm(2.5), Cm(30), Cm(14))
    tf = content_box.text_frame
    tf.word_wrap = True

    items = [
        ("重点", plan_content['key_points']),
        ("难点", plan_content['difficult_points']),
        ("常见误区预警", plan_content['common_mistakes']),
    ]

    for i, (label, content) in enumerate(items):
        if i > 0:
            p = tf.add_paragraph()
            p.space_before = Pt(12)

        p = tf.add_paragraph()
        p.text = f"{label}："
        p.font.name = '黑体'
        p.font.size = Pt(20)
        p.font.bold = True
        p.font.color.rgb = COLOR_PRIMARY
        p.space_after = Pt(6)

        # 确保 content 是字符串
        if isinstance(content, list):
            content = '；'.join(content)
        p = tf.add_paragraph()
        p.text = str(content)
        p.font.name = '宋体'
        p.font.size = Pt(18)
        p.font.color.rgb = COLOR_TEXT


def _add_time_allocation_slide(prs, plan_content):
    """添加时间分配幻灯片"""
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)
    add_slide_title(slide, "二、教学流程与时间分配")

    # 创建表格
    rows = len(plan_content['time_allocation']) + 1
    cols = 3
    table = slide.shapes.add_table(rows, cols, Cm(2), Cm(2.5), Cm(29.867), Cm(3)).table

    # 设置列宽
    table.columns[0].width = Cm(5)
    table.columns[1].width = Cm(4)
    table.columns[2].width = Cm(20.867)

    # 表头
    headers = ['环节', '时长(分钟)', '内容要点']
    for i, header in enumerate(headers):
        cell = table.cell(0, i)
        cell.text = header
        cell.fill.solid()
        cell.fill.fore_color.rgb = COLOR_HEADER_BG
        p = cell.text_frame.paragraphs[0]
        p.font.name = '黑体'
        p.font.size = Pt(16)
        p.font.bold = True
        p.alignment = PP_ALIGN.CENTER

    # 数据行
    for row_idx, item in enumerate(plan_content['time_allocation'], 1):
        cells = table.rows[row_idx].cells
        cells[0].text = item['环节']
        cells[1].text = str(item['时长'])
        cells[2].text = item['要点']

        for cell in cells:
            p = cell.text_frame.paragraphs[0]
            p.font.name = '宋体'
            p.font.size = Pt(14)
            p.alignment = PP_ALIGN.CENTER


def _add_knowledge_slides(prs, plan_content, student_info, api_key=None):
    """添加知识讲解幻灯片（支持AI配图）"""
    for i, kp in enumerate(plan_content['knowledge_points'], 1):
        slide_layout = prs.slide_layouts[6]
        slide = prs.slides.add_slide(slide_layout)
        add_slide_title(slide, f"三、知识讲解 ({i}/{len(plan_content['knowledge_points'])})")

        # 尝试生成AI配图
        image_path = None
        if api_key:
            try:
                # 构建配图提示词
                image_prompt = (
                    f"教育插图：{kp['名称']}，"
                    f"定义：{kp['定义']}，"
                    f"通俗解释：{kp['解释']}，"
                    f"科目：{student_info['subject']}，"
                    f"年级：{student_info['grade']}，"
                    f"风格：简洁清晰的教学示意图，适合家教辅导使用，"
                    f"背景：浅色系，有适当留白"
                )
                generated_image = _generate_ai_image(image_prompt, api_key)
                if generated_image:
                    image_path = _save_temp_image(
                        generated_image,
                        student_info['name'],
                        student_info['topic'],
                        i
                    )
            except Exception:
                pass

        # 如果有配图，放在页面左侧；否则文本居左
        if image_path and os.path.exists(image_path):
            # 左侧放图片
            add_image_to_slide(slide, image_path, Cm(0.5), Cm(2.3), width=Cm(9))
            text_left = Cm(10)
            text_width = Cm(23)
        else:
            text_left = Cm(1.5)
            text_width = Cm(30)

        # 知识点名称
        title_box = slide.shapes.add_textbox(text_left, Cm(2.3), text_width, Cm(1))
        tf = title_box.text_frame
        p = tf.paragraphs[0]
        p.text = kp['名称']
        p.font.name = '黑体'
        p.font.size = Pt(26)
        p.font.bold = True
        p.font.color.rgb = COLOR_ACCENT

        # 内容
        content_box = slide.shapes.add_textbox(text_left, Cm(3.5), text_width, Cm(13))
        tf = content_box.text_frame
        tf.word_wrap = True

        details = [
            ("定义/概念", kp['定义']),
            ("通俗化解释", kp['解释']),
            ("常见考法", kp['考法']),
            ("易错提示", kp['易错']),
        ]

        for label, content in details:
            p = tf.add_paragraph()
            p.text = f"{label}："
            p.font.name = '黑体'
            p.font.size = Pt(18)
            p.font.bold = True
            p.font.color.rgb = COLOR_PRIMARY
            p.space_after = Pt(4)
            p.space_before = Pt(10)

            p = tf.add_paragraph()
            p.text = content
            p.font.name = '宋体'
            p.font.size = Pt(16)
            p.font.color.rgb = COLOR_TEXT


def _add_examples_slides(prs, plan_content):
    """添加例题精讲幻灯片"""
    for i, ex in enumerate(plan_content['examples'], 1):
        slide_layout = prs.slide_layouts[6]
        slide = prs.slides.add_slide(slide_layout)
        add_slide_title(slide, f"四、例题精讲 (例{i})")

        # 题目
        title_box = slide.shapes.add_textbox(Cm(1.5), Cm(2.3), Cm(30), Cm(1))
        tf = title_box.text_frame
        p = tf.paragraphs[0]
        p.text = f"例{i}：{ex['题']}"
        p.font.name = '黑体'
        p.font.size = Pt(22)
        p.font.bold = True
        p.font.color.rgb = COLOR_TEXT

        # 内容
        content_box = slide.shapes.add_textbox(Cm(1.5), Cm(3.5), Cm(30), Cm(13))
        tf = content_box.text_frame
        tf.word_wrap = True

        details = [
            ("考点分析", ex['考点']),
            ("完整解析", ex['解析']),
            ("点拨语", ex['点拨']),
            ("变式拓展", ex['变式']),
        ]

        for label, content in details:
            p = tf.add_paragraph()
            p.text = f"{label}："
            p.font.name = '黑体'
            p.font.size = Pt(18)
            p.font.bold = True
            p.font.color.rgb = COLOR_PRIMARY
            p.space_after = Pt(4)
            p.space_before = Pt(10)

            p = tf.add_paragraph()
            p.text = content
            p.font.name = '宋体'
            p.font.size = Pt(16)
            p.font.color.rgb = COLOR_TEXT


def _add_exercise_slide(prs, plan_content):
    """添加随堂练习幻灯片"""
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)
    add_slide_title(slide, "五、随堂练习")

    content_box = slide.shapes.add_textbox(Cm(1.5), Cm(2.5), Cm(30), Cm(14))
    tf = content_box.text_frame
    tf.word_wrap = True

    for i, ex in enumerate(plan_content['exercises'], 1):
        p = tf.add_paragraph()
        p.text = f"{i}. {ex['题']}"
        p.font.name = '宋体'
        p.font.size = Pt(18)
        p.font.color.rgb = COLOR_TEXT
        p.space_after = Pt(12)

    # 答案区
    p = tf.add_paragraph()
    p.text = "答案与简析："
    p.font.name = '黑体'
    p.font.size = Pt(18)
    p.font.bold = True
    p.font.color.rgb = COLOR_PRIMARY
    p.space_before = Pt(20)
    p.space_after = Pt(8)

    for i, ex in enumerate(plan_content['exercises'], 1):
        p = tf.add_paragraph()
        p.text = f"{i}. {ex['答案']}（{ex['解析']}）"
        p.font.name = '宋体'
        p.font.size = Pt(14)
        p.font.color.rgb = COLOR_TEXT
        p.space_after = Pt(4)


def _add_homework_slide(prs, plan_content):
    """添加课后作业幻灯片"""
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)
    add_slide_title(slide, "六、课后作业")

    content_box = slide.shapes.add_textbox(Cm(1.5), Cm(2.5), Cm(30), Cm(14))
    tf = content_box.text_frame
    tf.word_wrap = True

    # 基础巩固
    p = tf.paragraphs[0]
    p.text = "基础巩固："
    p.font.name = '黑体'
    p.font.size = Pt(20)
    p.font.bold = True
    p.font.color.rgb = COLOR_PRIMARY
    p.space_after = Pt(8)

    for i, hw in enumerate(plan_content['homework_basic'], 1):
        p = tf.add_paragraph()
        p.text = f"{i}. {hw['题']}（预计 {hw['用时']} 分钟，批改重点：{hw['批改重点']}）"
        p.font.name = '宋体'
        p.font.size = Pt(16)
        p.font.color.rgb = COLOR_TEXT
        p.space_after = Pt(6)

    # 能力提升
    p = tf.add_paragraph()
    p.text = "能力提升："
    p.font.name = '黑体'
    p.font.size = Pt(20)
    p.font.bold = True
    p.font.color.rgb = COLOR_PRIMARY
    p.space_before = Pt(16)
    p.space_after = Pt(8)

    for i, hw in enumerate(plan_content['homework_advanced'], 1):
        p = tf.add_paragraph()
        p.text = f"{i}. {hw['题']}（预计 {hw['用时']} 分钟，批改重点：{hw['批改重点']}）"
        p.font.name = '宋体'
        p.font.size = Pt(16)
        p.font.color.rgb = COLOR_TEXT
        p.space_after = Pt(6)


def _add_summary_slide(prs, plan_content):
    """添加总结幻灯片"""
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)
    add_slide_title(slide, "七��备忘总结")

    content_box = slide.shapes.add_textbox(Cm(1.5), Cm(2.5), Cm(14), Cm(14))
    tf = content_box.text_frame
    tf.word_wrap = True

    # 知识清单
    p = tf.paragraphs[0]
    p.text = "本节课知识清单："
    p.font.name = '黑体'
    p.font.size = Pt(18)
    p.font.bold = True
    p.font.color.rgb = COLOR_PRIMARY
    p.space_after = Pt(6)

    for item in plan_content['knowledge_summary']:
        p = tf.add_paragraph()
        p.text = f"• {item}"
        p.font.name = '宋体'
        p.font.size = Pt(14)
        p.font.color.rgb = COLOR_TEXT
        p.space_after = Pt(3)

    # 必问题目
    p = tf.add_paragraph()
    p.text = "必问的 3 个关键问题："
    p.font.name = '黑体'
    p.font.size = Pt(18)
    p.font.bold = True
    p.font.color.rgb = COLOR_PRIMARY
    p.space_before = Pt(14)
    p.space_after = Pt(6)

    for i, q in enumerate(plan_content['key_questions'], 1):
        p = tf.add_paragraph()
        p.text = f"{i}. {q}"
        p.font.name = '宋体'
        p.font.size = Pt(14)
        p.font.color.rgb = COLOR_TEXT
        p.space_after = Pt(3)

    # 易错点
    right_box = slide.shapes.add_textbox(Cm(16.5), Cm(2.5), Cm(14), Cm(14))
    tf = right_box.text_frame
    tf.word_wrap = True

    p = tf.paragraphs[0]
    p.text = "易错点速查："
    p.font.name = '黑体'
    p.font.size = Pt(18)
    p.font.bold = True
    p.font.color.rgb = COLOR_PRIMARY
    p.space_after = Pt(6)

    for i, m in enumerate(plan_content['mistake_quick_ref'], 1):
        p = tf.add_paragraph()
        p.text = f"{i}. {m}"
        p.font.name = '宋体'
        p.font.size = Pt(14)
        p.font.color.rgb = COLOR_TEXT
        p.space_after = Pt(3)

    # 家长沟通
    p = tf.add_paragraph()
    p.text = "课后家长沟通要点："
    p.font.name = '黑体'
    p.font.size = Pt(18)
    p.font.bold = True
    p.font.color.rgb = COLOR_PRIMARY
    p.space_before = Pt(14)
    p.space_after = Pt(6)

    p = tf.add_paragraph()
    p.text = plan_content['parent_communication']
    p.font.name = '宋体'
    p.font.size = Pt(14)
    p.font.color.rgb = COLOR_TEXT


if __name__ == '__main__':
    # 示例调用
    student_info = {
        'name': '小明',
        'subject': '数学',
        'grade': '初一',
        'textbook': '人教版',
        'topic': '一元一次方程',
        'school_type': '普通',
        'exam_type': '单元测',
        'weak_points': '解方程变号问题',
        'learning_style': '视觉型',
        'teaching_style': '幽默型',
        'duration': 60,
        'date': '2026-05-23',
    }

    plan_content = {
        'teaching_objectives': {
            'knowledge': ['理解一元一次方程的概念', '掌握解一元一次方程的步骤'],
            'method': '通过观察、归纳、练习，掌握方程的基本解法'
        },
        'key_points': '一元一次方程的定义与标准形式',
        'difficult_points': '去分母时各项都要乘以最小公倍数，避免漏项',
        'common_mistakes': '去括号时漏乘、移项不变号、去分母漏乘某些项',
        'time_allocation': [
            {'环节': '导入', '时长': 5, '要点': '复习旧知，引出方程概念'},
            {'环节': '新知讲解', '时长': 15, '要点': '一元一次方程定义、解法步骤'},
            {'环节': '例题演示', '时长': 15, '要点': '3道典型例题逐步讲解'},
            {'环节': '互动练习', '时长': 15, '要点': '学生板演+即时点评'},
            {'环节': '总结回顾', '时长': 10, '要点': '知识梳理+作业布置'},
        ],
        'knowledge_points': [
            {'名称': '方程', '定义': '含有未知数的等式', '解释': '像天平两边一样平衡', '考法': '判断是否是方程', '易错': '忘记等号'},
            {'名称': '一元一次方程', '定义': '只含一个未知数，且未知数次数为1', '解释': '一个未知数一次方', '考法': '识别方程类型', '易错': '误认为二元方程是一元'},
        ],
        'examples': [
            {'题': '解方程：2x+3=7', '考点': '移项合并同类项', '解析': '2x=7-3, x=2', '点拨': '移项要变号', '变式': '3x-5=10'},
        ],
        'exercises': [
            {'题': '判断：x+1=2 是方程吗？', '答案': '是', '解析': '含有未知数的等式'},
        ],
        'homework_basic': [
            {'题': '解方程：x+3=5', '用时': 3, '批改重点': '移项是否正确'},
        ],
        'homework_advanced': [
            {'题': '解方程：2(x+1)=6', '用时': 5, '批改重点': '去括号是否正确'},
        ],
        'knowledge_summary': ['方程的定义', '一元一次方程的定义', '移项法则', '去括号法则'],
        'key_questions': ['什么是方程？', '移项要遵循什么原则？', '去括号要注意什么？'],
        'mistake_quick_ref': ['移项不变号', '去括号漏乘', '去分母漏乘'],
        'parent_communication': '本节课学习了方程基础，学生掌握情况良好，建议在家练习解方程。',
    }

    filename = create_teaching_ppt(student_info, plan_content)
    print(f"PPT 已���成：{filename}")