
# -*- coding: utf-8 -*-
"""
PPT 生成器 - 将教案内容转换为 PowerPoint 演示文稿
"""
import os
import sys

from utils import get_output_dir, get_scripts_dir

# 输出目录：项目根目录/教案
OUTPUT_DIR = get_output_dir()

# 导入数学符号规范化工具
try:
    sys.path.insert(0, get_scripts_dir())
    from math_normalizer import latex_to_unicode
except ImportError:
    def latex_to_unicode(text): return text

# 尝试导入 python-pptx
try:
    from pptx import Presentation
    from pptx.util import Inches, Pt, Cm
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
    from pptx.enum.shapes import MSO_SHAPE
except ImportError:
    raise ImportError("请安装 python-pptx: pip install python-pptx")

# 颜色常量
COLOR_TITLE = RGBColor(0, 51, 102)      # 深蓝色标题
COLOR_ACCENT = RGBColor(0, 112, 192)    # 蓝色强调
COLOR_BG_HEADER = RGBColor(217, 217, 217)  # 浅灰背景
COLOR_TEXT = RGBColor(0, 0, 0)          # 黑色文字
COLOR_LIGHT_BG = RGBColor(242, 242, 242)  # 浅灰背景


def _get_slide_width(prs):
    return prs.slide_width


def _get_slide_height(prs):
    return prs.slide_height


def _add_title_shape(slide, text, left, top, width, height, font_size=32, bold=True,
                     color=COLOR_TITLE, align=PP_ALIGN.CENTER):
    """添加标题文本框"""
    shape = slide.shapes.add_textbox(left, top, width, height)
    tf = shape.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(font_size)
    p.font.bold = bold
    p.font.color.rgb = color
    p.alignment = align
    return shape


def _add_content_box(slide, left, top, width, height, font_size=18, color=COLOR_TEXT):
    """添加内容文本框"""
    shape = slide.shapes.add_textbox(left, top, width, height)
    tf = shape.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.font.size = Pt(font_size)
    p.font.color.rgb = color
    return shape


def _add_bullet_text(slide, items, left, top, width, height, font_size=16,
                     color=COLOR_TEXT, bullet=True):
    """添加项目符列表"""
    shape = slide.shapes.add_textbox(left, top, width, height)
    tf = shape.text_frame
    tf.word_wrap = True

    for i, item in enumerate(items):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.text = f"• {item}" if bullet else item
        p.font.size = Pt(font_size)
        p.font.color.rgb = color
        p.space_after = Pt(8)
    return shape


def _add_image(slide, image_path, left, top, width, height):
    """添加图片"""
    if os.path.exists(image_path):
        slide.shapes.add_picture(image_path, left, top, width, height)
        return True
    return False


def _create_title_slide(prs, student_info):
    """创建封面页"""
    slide_layout = prs.slide_layouts[6]  # 空白布局
    slide = prs.slides.add_slide(slide_layout)

    slide_width = _get_slide_width(prs)
    slide_height = _get_slide_height(prs)

    # 背景色块
    shape = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, 0, 0, slide_width, slide_height
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = RGBColor(240, 248, 255)
    shape.line.fill.background()

    # 主标题
    title = f"{student_info['topic']} 家教备课教案"
    _add_title_shape(
        slide, title,
        Inches(0.5), Inches(2), Inches(9), Inches(1.5),
        font_size=44, bold=True, color=COLOR_TITLE
    )

    # 学生信息
    info_items = [
        f"学生姓名：{student_info['name']}",
        f"科    目：{student_info['subject']}",
        f"年    级：{student_info['grade']}",
        f"日    期：{student_info['date']}",
        f"教材版本：{student_info['textbook']}",
        f"课    时：{student_info['duration']} 分钟",
    ]

    info_text = "\n".join(info_items)
    shape = slide.shapes.add_textbox(
        Inches(1), Inches(4), Inches(8), Inches(3)
    )
    tf = shape.text_frame
    tf.word_wrap = True
    for i, item in enumerate(info_items):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.text = item
        p.font.size = Pt(20)
        p.font.color.rgb = COLOR_TEXT
        p.space_after = Pt(6)
        p.alignment = PP_ALIGN.CENTER

    return slide


def _create_toc_slide(prs, plan_content):
    """创建目录页"""
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)

    _add_title_shape(
        slide, "目 录",
        Inches(0.5), Inches(0.5), Inches(9), Inches(1),
        font_size=36, bold=True, color=COLOR_TITLE
    )

    toc_items = [
        "一、教学目标与重难点",
        "二、教学流程与时间分配",
        "三、知识讲解要点",
        "四、例题精讲",
        "五、随堂练习",
        "六、课后作业",
        "七、备忘卡片",
    ]

    _add_bullet_text(
        slide, toc_items,
        Inches(1.5), Inches(1.8), Inches(7), Inches(5),
        font_size=24, color=COLOR_TEXT
    )

    return slide


def _create_objectives_slide(prs, plan_content):
    """创建教学目标页"""
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)

    _add_title_shape(
        slide, "一、教学目标与重难点",
        Inches(0.3), Inches(0.3), Inches(9.4), Inches(0.8),
        font_size=28, bold=True, color=COLOR_TITLE
    )

    objectives = plan_content.get('teaching_objectives', {})
    knowledge = objectives.get('knowledge', [])
    method = objectives.get('method', '')

    y_pos = 1.2

    # 知识与技能目标
    _add_title_shape(
        slide, "知识与技能目标",
        Inches(0.5), Inches(y_pos), Inches(9), Inches(0.5),
        font_size=20, bold=True, color=COLOR_ACCENT
    )
    y_pos += 0.5
    _add_bullet_text(
        slide, knowledge,
        Inches(0.7), Inches(y_pos), Inches(8.5), Inches(1.2),
        font_size=16
    )
    y_pos += 1.2

    # 过程与方法目标
    _add_title_shape(
        slide, "过程与方法目标",
        Inches(0.5), Inches(y_pos), Inches(9), Inches(0.5),
        font_size=20, bold=True, color=COLOR_ACCENT
    )
    y_pos += 0.5
    shape = slide.shapes.add_textbox(Inches(0.7), Inches(y_pos), Inches(8.5), Inches(0.6))
    tf = shape.text_frame
    p = tf.paragraphs[0]
    p.text = method
    p.font.size = Pt(16)
    p.font.color.rgb = COLOR_TEXT
    y_pos += 0.7

    # 重点难点
    key_pts = plan_content.get('key_points', '')
    diff_pts = plan_content.get('difficult_points', '')
    common_mistakes = plan_content.get('common_mistakes', '')

    items = [
        f"教学重点：{key_pts}",
        f"教学难点：{diff_pts}",
        f"常见误区预警：{common_mistakes}",
    ]

    _add_title_shape(
        slide, "重难点与常见误区",
        Inches(0.5), Inches(y_pos), Inches(9), Inches(0.5),
        font_size=20, bold=True, color=COLOR_ACCENT
    )
    y_pos += 0.5
    _add_bullet_text(
        slide, items,
        Inches(0.7), Inches(y_pos), Inches(8.5), Inches(1.5),
        font_size=16, bullet=False
    )

    return slide


def _create_timeline_slide(prs, plan_content):
    """创建教学流程页"""
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)

    _add_title_shape(
        slide, "二、教学流程与时间分配",
        Inches(0.3), Inches(0.3), Inches(9.4), Inches(0.8),
        font_size=28, bold=True, color=COLOR_TITLE
    )

    # 添加表格
    rows = len(plan_content.get('time_allocation', [])) + 1
    cols = 3

    left = Inches(0.8)
    top = Inches(1.3)
    width = Inches(8.4)
    height = Inches(0.5) * rows

    table = slide.shapes.add_table(rows, cols, left, top, width, height).table

    # 设置列宽
    table.columns[0].width = Inches(2)
    table.columns[1].width = Inches(1.5)
    table.columns[2].width = Inches(4.9)

    # 表头
    headers = ['环节', '时长(分钟)', '内容要点']
    for i, header in enumerate(headers):
        cell = table.cell(0, i)
        cell.text = header
        cell.fill.solid()
        cell.fill.fore_color.rgb = COLOR_BG_HEADER
        p = cell.text_frame.paragraphs[0]
        p.font.size = Pt(16)
        p.font.bold = True
        p.font.color.rgb = COLOR_TEXT
        p.alignment = PP_ALIGN.CENTER

    # 数据行
    time_alloc = plan_content.get('time_allocation', [])
    for row_idx, item in enumerate(time_alloc):
        row = row_idx + 1
        table.cell(row, 0).text = item.get('环节', '')
        table.cell(row, 1).text = str(item.get('时长', ''))
        table.cell(row, 2).text = item.get('要点', '')

        for col_idx in range(3):
            cell = table.cell(row, col_idx)
            p = cell.text_frame.paragraphs[0]
            p.font.size = Pt(14)
            p.font.color.rgb = COLOR_TEXT
            p.alignment = PP_ALIGN.CENTER if col_idx < 2 else PP_ALIGN.LEFT

    return slide


def _create_knowledge_slide(prs, knowledge_point, index, image_path=None):
    """创建知识讲解页"""
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)

    # 标题（数学符号书面化）
    kp_name = latex_to_unicode(knowledge_point.get('名称', ''))
    title = f"三、知识讲解 {index}. {kp_name}"
    _add_title_shape(
        slide, title,
        Inches(0.3), Inches(0.3), Inches(9.4), Inches(0.8),
        font_size=28, bold=True, color=COLOR_TITLE
    )

    y_pos = 1.2

    # 如果有图片，添加到左侧
    if image_path and os.path.exists(image_path):
        slide.shapes.add_picture(
            image_path,
            Inches(0.5), Inches(1.3),
            Inches(4), Inches(4)
        )
        content_left = Inches(4.8)
        content_width = Inches(5)
    else:
        content_left = Inches(0.5)
        content_width = Inches(9)

    # 定义（数学符号书面化）
    _add_title_shape(
        slide, "定义/概念",
        content_left, Inches(y_pos), content_width, Inches(0.4),
        font_size=18, bold=True, color=COLOR_ACCENT
    )
    y_pos += 0.4
    shape = slide.shapes.add_textbox(
        content_left, Inches(y_pos), content_width, Inches(0.6)
    )
    tf = shape.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = latex_to_unicode(knowledge_point.get('定义', ''))
    p.font.size = Pt(14)
    p.font.color.rgb = COLOR_TEXT
    y_pos += 0.6

    # 通俗化解释（数学符号书面化）
    _add_title_shape(
        slide, "通俗化解释",
        content_left, Inches(y_pos), content_width, Inches(0.4),
        font_size=18, bold=True, color=COLOR_ACCENT
    )
    y_pos += 0.4
    shape = slide.shapes.add_textbox(
        content_left, Inches(y_pos), content_width, Inches(0.6)
    )
    tf = shape.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = latex_to_unicode(knowledge_point.get('解释', ''))
    p.font.size = Pt(14)
    p.font.color.rgb = COLOR_TEXT
    y_pos += 0.6

    # 常见考法（数学符号书面化）
    _add_title_shape(
        slide, "常见考法",
        content_left, Inches(y_pos), content_width, Inches(0.4),
        font_size=18, bold=True, color=COLOR_ACCENT
    )
    y_pos += 0.4
    shape = slide.shapes.add_textbox(
        content_left, Inches(y_pos), content_width, Inches(0.5)
    )
    tf = shape.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = latex_to_unicode(knowledge_point.get('考法', ''))
    p.font.size = Pt(14)
    p.font.color.rgb = COLOR_TEXT
    y_pos += 0.5

    # 易错提示（数学符号书面化）
    _add_title_shape(
        slide, "易错提示",
        content_left, Inches(y_pos), content_width, Inches(0.4),
        font_size=18, bold=True, color=RGBColor(192, 0, 0)
    )
    y_pos += 0.4
    shape = slide.shapes.add_textbox(
        content_left, Inches(y_pos), content_width, Inches(0.5)
    )
    tf = shape.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = latex_to_unicode(knowledge_point.get('易错', ''))
    p.font.size = Pt(14)
    p.font.color.rgb = RGBColor(192, 0, 0)

    return slide


def _create_example_slide(prs, example, index, image_path=None):
    """创建例题精讲页"""
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)

    # 标题
    title = f"四、例题精讲 例{index}"
    _add_title_shape(
        slide, title,
        Inches(0.3), Inches(0.3), Inches(9.4), Inches(0.8),
        font_size=28, bold=True, color=COLOR_TITLE
    )

    y_pos = 1.2

    # 如果有例题配图，左侧放图，右侧放内容
    has_image = image_path and os.path.exists(image_path)
    if has_image:
        slide.shapes.add_picture(
            image_path,
            Inches(0.3), Inches(1.3),
            Inches(4.5), Inches(4.5)
        )
        content_left = Inches(5.0)
        content_width = Inches(4.8)
    else:
        content_left = Inches(0.5)
        content_width = Inches(9)

    # 题目（用浅灰背景框，数学符号书面化）
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        content_left, Inches(y_pos), content_width, Inches(0.8)
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = COLOR_LIGHT_BG
    shape.line.fill.background()
    tf = shape.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = f"题目：{latex_to_unicode(example.get('题', ''))}"
    p.font.size = Pt(18)
    p.font.bold = True
    p.font.color.rgb = COLOR_TEXT
    p.alignment = PP_ALIGN.CENTER
    y_pos += 1.0

    # 考点分析（数学符号书面化）
    _add_title_shape(
        slide, "考点分析",
        content_left, Inches(y_pos), content_width, Inches(0.4),
        font_size=18, bold=True, color=COLOR_ACCENT
    )
    y_pos += 0.4
    shape = slide.shapes.add_textbox(
        content_left + Inches(0.2), Inches(y_pos), content_width - Inches(0.2), Inches(0.5)
    )
    tf = shape.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = latex_to_unicode(example.get('考点', ''))
    p.font.size = Pt(14)
    p.font.color.rgb = COLOR_TEXT
    y_pos += 0.6

    # 完整解析（数学符号书面化）
    _add_title_shape(
        slide, "完整解析",
        content_left, Inches(y_pos), content_width, Inches(0.4),
        font_size=18, bold=True, color=COLOR_ACCENT
    )
    y_pos += 0.4
    shape = slide.shapes.add_textbox(
        content_left + Inches(0.2), Inches(y_pos), content_width - Inches(0.2), Inches(1.0)
    )
    tf = shape.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = latex_to_unicode(example.get('解析', ''))
    p.font.size = Pt(14)
    p.font.color.rgb = COLOR_TEXT
    y_pos += 1.0

    # 点拨语（数学符号书面化）
    _add_title_shape(
        slide, "点拨语",
        content_left, Inches(y_pos), content_width, Inches(0.4),
        font_size=18, bold=True, color=COLOR_ACCENT
    )
    y_pos += 0.4
    shape = slide.shapes.add_textbox(
        content_left + Inches(0.2), Inches(y_pos), content_width - Inches(0.2), Inches(0.5)
    )
    tf = shape.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = latex_to_unicode(example.get('点拨', ''))
    p.font.size = Pt(14)
    p.font.color.rgb = COLOR_TEXT
    p.font.italic = True
    y_pos += 0.6

    # 变式拓展（数学符号书面化）
    _add_title_shape(
        slide, "变式拓展",
        content_left, Inches(y_pos), content_width, Inches(0.4),
        font_size=18, bold=True, color=COLOR_ACCENT
    )
    y_pos += 0.4
    shape = slide.shapes.add_textbox(
        content_left + Inches(0.2), Inches(y_pos), content_width - Inches(0.2), Inches(0.5)
    )
    tf = shape.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = latex_to_unicode(example.get('变式', ''))
    p.font.size = Pt(14)
    p.font.color.rgb = COLOR_TEXT

    return slide


def _create_exercises_slide(prs, plan_content):
    """创建随堂练习页"""
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)

    _add_title_shape(
        slide, "五、随堂练习",
        Inches(0.3), Inches(0.3), Inches(9.4), Inches(0.8),
        font_size=28, bold=True, color=COLOR_TITLE
    )

    exercises = plan_content.get('exercises', [])

    y_pos = 1.2
    for i, ex in enumerate(exercises):
        shape = slide.shapes.add_textbox(
            Inches(0.7), Inches(y_pos), Inches(8.6), Inches(0.6)
        )
        tf = shape.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = f"{i+1}. {ex.get('题', '')}"
        p.font.size = Pt(18)
        p.font.color.rgb = COLOR_TEXT
        y_pos += 0.6

    # 答案
    y_pos += 0.3
    _add_title_shape(
        slide, "答案与简析",
        Inches(0.5), Inches(y_pos), Inches(9), Inches(0.4),
        font_size=18, bold=True, color=COLOR_ACCENT
    )
    y_pos += 0.4

    for i, ex in enumerate(exercises):
        shape = slide.shapes.add_textbox(
            Inches(0.7), Inches(y_pos), Inches(8.6), Inches(0.5)
        )
        tf = shape.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = f"{i+1}. {ex.get('答案', '')}（{ex.get('解析', '')}）"
        p.font.size = Pt(14)
        p.font.color.rgb = COLOR_TEXT
        y_pos += 0.5

    return slide


def _create_homework_slide(prs, plan_content):
    """创建课后作业页"""
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)

    _add_title_shape(
        slide, "六、课后作业",
        Inches(0.3), Inches(0.3), Inches(9.4), Inches(0.8),
        font_size=28, bold=True, color=COLOR_TITLE
    )

    y_pos = 1.2

    # 基础巩固
    _add_title_shape(
        slide, "基础巩固",
        Inches(0.5), Inches(y_pos), Inches(9), Inches(0.4),
        font_size=20, bold=True, color=COLOR_ACCENT
    )
    y_pos += 0.5

    basic = plan_content.get('homework_basic', [])
    for i, hw in enumerate(basic):
        shape = slide.shapes.add_textbox(
            Inches(0.7), Inches(y_pos), Inches(8.6), Inches(0.5)
        )
        tf = shape.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = f"{i+1}. {hw.get('题', '')}（预计 {hw.get('用时', 3)} 分钟，批改重点：{hw.get('批改重点', '')}）"
        p.font.size = Pt(14)
        p.font.color.rgb = COLOR_TEXT
        y_pos += 0.5

    y_pos += 0.2

    # 能力提升
    _add_title_shape(
        slide, "能力提升",
        Inches(0.5), Inches(y_pos), Inches(9), Inches(0.4),
        font_size=20, bold=True, color=COLOR_ACCENT
    )
    y_pos += 0.5

    advanced = plan_content.get('homework_advanced', [])
    for i, hw in enumerate(advanced):
        shape = slide.shapes.add_textbox(
            Inches(0.7), Inches(y_pos), Inches(8.6), Inches(0.5)
        )
        tf = shape.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = f"{i+1}. {hw.get('题', '')}（预计 {hw.get('用时', 5)} 分钟，批改重点：{hw.get('批改重点', '')}）"
        p.font.size = Pt(14)
        p.font.color.rgb = COLOR_TEXT
        y_pos += 0.5

    return slide


def _create_summary_slide(prs, plan_content):
    """创建备忘卡片/总结页"""
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)

    _add_title_shape(
        slide, "七、备忘卡片",
        Inches(0.3), Inches(0.3), Inches(9.4), Inches(0.8),
        font_size=28, bold=True, color=COLOR_TITLE
    )

    y_pos = 1.1

    # 知识清单
    _add_title_shape(
        slide, "本节课知识清单",
        Inches(0.5), Inches(y_pos), Inches(4), Inches(0.4),
        font_size=18, bold=True, color=COLOR_ACCENT
    )
    y_pos += 0.4
    summary = plan_content.get('knowledge_summary', [])
    _add_bullet_text(
        slide, summary,
        Inches(0.7), Inches(y_pos), Inches(4), Inches(1.5),
        font_size=14
    )
    y_pos += 1.5

    # 关键问题
    _add_title_shape(
        slide, "必问的3个关键问题",
        Inches(0.5), Inches(y_pos), Inches(4), Inches(0.4),
        font_size=18, bold=True, color=COLOR_ACCENT
    )
    y_pos += 0.4
    questions = plan_content.get('key_questions', [])
    _add_bullet_text(
        slide, questions,
        Inches(0.7), Inches(y_pos), Inches(4), Inches(1.2),
        font_size=14
    )
    y_pos += 1.2

    # 易错点速查
    _add_title_shape(
        slide, "易错点速查",
        Inches(0.5), Inches(y_pos), Inches(4), Inches(0.4),
        font_size=18, bold=True, color=RGBColor(192, 0, 0)
    )
    y_pos += 0.4
    mistakes = plan_content.get('mistake_quick_ref', [])
    _add_bullet_text(
        slide, mistakes,
        Inches(0.7), Inches(y_pos), Inches(4), Inches(1.2),
        font_size=14
    )

    # 右侧：家长沟通要点
    y_pos = 1.1
    _add_title_shape(
        slide, "课后家长沟通要点",
        Inches(5), Inches(y_pos), Inches(4.5), Inches(0.4),
        font_size=18, bold=True, color=COLOR_ACCENT
    )
    y_pos += 0.4
    shape = slide.shapes.add_textbox(
        Inches(5.2), Inches(y_pos), Inches(4.3), Inches(4)
    )
    tf = shape.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = plan_content.get('parent_communication', '')
    p.font.size = Pt(14)
    p.font.color.rgb = COLOR_TEXT

    return slide


def create_teaching_ppt(student_info, plan_content, output_path=None, api_key=None, image_map=None):
    """
    生成教学 PPT

    参数:
        student_info: dict, 学生信息
        plan_content: dict, 教案内容
        output_path: str, 输出路径（可选），默认保存到 教案 文件夹
        api_key: str, Gitee.AI API密钥（可选），用于生成知识配图
        image_map: dict, 配图映射表（可选），key 为 'kp_0', 'ex_0' 等

    返回:
        str: 生成的 PPT 文件路径
    """
    # 创建演示文稿（宽屏 16:9）
    prs = Presentation()
    prs.slide_width = Inches(10)
    prs.slide_height = Inches(7.5)

    # 1. 封面
    _create_title_slide(prs, student_info)

    # 2. 目录
    _create_toc_slide(prs, plan_content)

    # 3. 教学目标
    _create_objectives_slide(prs, plan_content)

    # 4. 教学流程
    _create_timeline_slide(prs, plan_content)

    # 5. 知识讲解（每知识点一页）
    knowledge_points = plan_content.get('knowledge_points', [])
    image_paths = {}

    # 优先使用 image_map 中的 GeoGebra 配图
    if image_map:
        for i in range(len(knowledge_points)):
            if f'kp_{i}' in image_map:
                image_paths[i] = image_map[f'kp_{i}']

    # 如果没有 image_map 配图但提供了 api_key，尝试 AI 生成配图（降级）
    if not image_paths and api_key and knowledge_points:
        try:
            sys.path.insert(0, get_scripts_dir())
            from model_service import GiteeAIModelService

            service = GiteeAIModelService(api_key=api_key)
            # 使用预先计算好的 OUTPUT_DIR（项目根目录/教案）
            images_dir = OUTPUT_DIR
            os.makedirs(images_dir, exist_ok=True)

            for i, kp in enumerate(knowledge_points):
                if i in image_paths:
                    continue  # 已有 GeoGebra 配图
                prompt = f"教育插图：解释{student_info['subject']}概念'{kp.get('名称', '')}'，"
                prompt += f"定义：{kp.get('定义', '')}，"
                prompt += f"通俗解释：{kp.get('解释', '')}，"
                prompt += f"风格：简洁清晰的教学插图，适合家教备课"

                result = service.generate_image(prompt=prompt, size="1024x1024", n=1)
                if result.get("success"):
                    images = result.get("images", [])
                    if images:
                        img_data = images[0]
                        img_path = os.path.join(
                            images_dir,
                            f"{student_info['name']}_{student_info['topic']}_配图_{i+1}.png"
                        )
                        if img_data.startswith('http'):
                            import requests as req
                            img_response = req.get(img_data)
                            if img_response.status_code == 200:
                                with open(img_path, 'wb') as f:
                                    f.write(img_response.content)
                                image_paths[i] = img_path
                        else:
                            import base64
                            img_bytes = base64.b64decode(img_data)
                            with open(img_path, 'wb') as f:
                                f.write(img_bytes)
                            image_paths[i] = img_path
        except Exception as e:
            print(f"AI配图生成失败: {e}")

    for i, kp in enumerate(knowledge_points):
        _create_knowledge_slide(prs, kp, i + 1, image_path=image_paths.get(i))

    # 6. 例题精讲（含 image_map 配图）
    examples = plan_content.get('examples', [])
    for i, ex in enumerate(examples):
        ex_image = None
        if image_map and f'ex_{i}' in image_map:
            ex_image = image_map[f'ex_{i}']
        _create_example_slide(prs, ex, i + 1, image_path=ex_image)

    # 7. 随堂练习
    _create_exercises_slide(prs, plan_content)

    # 8. 课后作业
    _create_homework_slide(prs, plan_content)

    # 9. 备忘卡片
    _create_summary_slide(prs, plan_content)

    # 保存文件
    if output_path is None:
        # 使用预先计算好的 OUTPUT_DIR（项目根目录/教案）
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        output_path = os.path.join(
            OUTPUT_DIR,
            f"{student_info['name']}_{student_info['topic']}_教案.pptx"
        )

    prs.save(output_path)
    return output_path