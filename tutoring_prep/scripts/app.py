# -*- coding: utf-8 -*-
"""
家教备课 Word 教案生成器
严格遵循 templete.txt 排版规范
依赖：pip install python-docx
"""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor, Emu, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

# 导入数学符号规范化工具
try:
    from math_normalizer import latex_to_unicode
except ImportError:
    def latex_to_unicode(text): return text


# ========== 字体常量（按模板） ==========
FONT_SIZE_SONG_WU = 10.5       # 宋体五号（正文）
FONT_SIZE_HEI_XIAOSAN = 15     # 黑体小三（一级标题）
FONT_SIZE_HEI_SI = 14          # 黑体四号（二级标题）
FONT_SIZE_HEI_XIAOSI = 12     # 黑体小四（三级标题）
FONT_SIZE_SONG_XIAOSI = 12    # 宋体小四（四级标题）


def set_run_font(run, font_name='宋体', font_size=FONT_SIZE_SONG_WU, bold=False, italic=False, color=None):
    """设置 Run 的字体属性"""
    run.font.name = font_name
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.italic = italic
    run._element.rPr.rFonts.set(qn('w:eastAsia'), font_name)
    if font_name in ('宋体', '黑体'):
        run._element.rPr.rFonts.set(qn('w:ascii'), 'Times New Roman')
    if color:
        run.font.color.rgb = color


def set_body_para(para, before=0, after=6, line_spacing=20, first_indent=21,
                  alignment=WD_ALIGN_PARAGRAPH.LEFT):
    """设置正文段落格式（默认左对齐，避免短行两端对齐导致间距过大）"""
    para.alignment = alignment
    para.paragraph_format.space_before = Pt(before)
    para.paragraph_format.space_after = Pt(after)
    para.paragraph_format.line_spacing = Pt(line_spacing)
    para.paragraph_format.first_line_indent = Pt(first_indent)


def set_heading_style(doc, level, font_name, font_size, bold=True, alignment=WD_ALIGN_PARAGRAPH.LEFT):
    """设置 Word 内置标题样式"""
    style = doc.styles[f'Heading {level}']
    style.font.name = font_name
    style.font.size = Pt(font_size)
    style.font.bold = bold
    style.font.color.rgb = RGBColor(0, 0, 0)
    style._element.rPr.rFonts.set(qn('w:eastAsia'), font_name)
    if font_name in ('宋体', '黑体'):
        style._element.rPr.rFonts.set(qn('w:ascii'), 'Times New Roman')
    style.paragraph_format.alignment = alignment
    style.paragraph_format.space_before = Pt(12 if level > 1 else 0)
    style.paragraph_format.space_after = Pt(6)
    style.paragraph_format.line_spacing = Pt(20)


def add_shading(cell, fill_color="D9D9D9"):
    """为单元格添加背景色"""
    shading_elm = OxmlElement('w:shd')
    shading_elm.set(qn('w:fill'), fill_color)
    cell._tc.get_or_add_tcPr().append(shading_elm)


def set_cell_border(cell, top="single", bottom="single", left="single", right="single",
                    top_sz="4", bottom_sz="4", left_sz="4", right_sz="4",
                    top_color="000000", bottom_color="000000", left_color="000000", right_color="000000"):
    """设置单元格边框：single=细线(4) / thick=粗线(12)"""
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcBorders = OxmlElement('w:tcBorders')
    for edge, val, sz, color in [
        ('top', top, top_sz, top_color),
        ('bottom', bottom, bottom_sz, bottom_color),
        ('left', left, left_sz, left_color),
        ('right', right, right_sz, right_color),
    ]:
        element = OxmlElement(f'w:{edge}')
        element.set(qn('w:val'), val)
        element.set(qn('w:sz'), sz)
        element.set(qn('w:color'), color)
        element.set(qn('w:space'), '0')
        tcBorders.append(element)
    tcPr.append(tcBorders)


def add_paragraph(doc, text, font_name='宋体', font_size=FONT_SIZE_SONG_WU,
                  bold=False, italic=False, alignment=WD_ALIGN_PARAGRAPH.LEFT,
                  before=0, after=6, first_indent=21, line_spacing=20, color=None):
    """快捷添加一个格式化的段落（默认左对齐，避免短行两端对齐导致间距过大）"""
    p = doc.add_paragraph()
    run = p.add_run(text)
    set_run_font(run, font_name, font_size, bold, italic, color)
    p.alignment = alignment
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = Pt(line_spacing)
    if first_indent is not None:
        p.paragraph_format.first_line_indent = Pt(first_indent)
    return p


def create_teaching_plan(student_info, plan_content, output_dir=None, image_map=None):
    """
    生成 Word 教案文件（严格按 templete.txt 排版规范）

    参数:
        student_info: dict, 学生信息
        plan_content: dict, 教案内容
        output_dir: str, 输出目录，默认为根目录下的 教案 文件夹
    """
    if output_dir is None:
        # 默认输出到项目根目录下的 教案 文件夹
        # app.py 在 tutoring_prep/scripts/ 下，需要向上2层到项目根目录
        output_dir = os.path.abspath(os.path.join(
            os.path.dirname(__file__), '..', '..', '教案'
        ))
    folder_path = output_dir
    if not os.path.exists(folder_path):
        os.makedirs(folder_path)

    doc = Document()

    # ========== 页面设置 A4 ==========
    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(3.18)
    section.right_margin = Cm(3.18)
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)

    # 页脚页码居中
    footer = section.footer
    footer_para = footer.paragraphs[0]
    footer_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer_run = footer_para.add_run()
    fldChar1 = OxmlElement('w:fldChar')
    fldChar1.set(qn('w:fldCharType'), 'begin')
    instrText = OxmlElement('w:instrText')
    instrText.text = "PAGE"
    fldChar2 = OxmlElement('w:fldChar')
    fldChar2.set(qn('w:fldCharType'), 'separate')
    fldChar3 = OxmlElement('w:fldChar')
    fldChar3.set(qn('w:fldCharType'), 'end')
    footer_run._r.append(fldChar1)
    footer_run._r.append(instrText)
    footer_run._r.append(fldChar2)
    footer_run._r.append(fldChar3)

    # 修改默认样式
    style = doc.styles['Normal']
    style.font.name = '宋体'
    style.font.size = Pt(FONT_SIZE_SONG_WU)
    style._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    style._element.rPr.rFonts.set(qn('w:ascii'), 'Times New Roman')
    style.paragraph_format.line_spacing = Pt(20)
    style.paragraph_format.first_line_indent = Pt(21)

    # ========== 设置标题样式 ==========
    set_heading_style(doc, 1, '黑体', FONT_SIZE_HEI_XIAOSAN, True, WD_ALIGN_PARAGRAPH.CENTER)
    set_heading_style(doc, 2, '黑体', FONT_SIZE_HEI_SI, True, WD_ALIGN_PARAGRAPH.LEFT)
    set_heading_style(doc, 3, '黑体', FONT_SIZE_HEI_XIAOSI, True, WD_ALIGN_PARAGRAPH.LEFT)
    set_heading_style(doc, 4, '宋体', FONT_SIZE_SONG_XIAOSI, True, WD_ALIGN_PARAGRAPH.LEFT)

    # ========== 封面区（一级标题：居中，黑体，小三号） ==========
    p_title = doc.add_heading(f"{student_info['topic']} 家教备课教案", level=1)

    # 学生信息
    info_items = [
        f"学生姓名：{student_info['name']}",
        f"科    目：{student_info['subject']}",
        f"年    级：{student_info['grade']}",
        f"日    期：{student_info['date']}",
        f"教材版本：{student_info['textbook']}",
        f"课    时：{student_info['duration']} 分钟",
    ]
    for item in info_items:
        add_paragraph(doc, item, '宋体', FONT_SIZE_SONG_XIAOSI,
                      alignment=WD_ALIGN_PARAGRAPH.CENTER, first_indent=0, before=0, after=6)

    # 封面后空行（无缩进）
    p_blank = doc.add_paragraph()
    p_blank.paragraph_format.first_line_indent = Pt(0)

    # ========== 一、教学目标与重难点（二级标题） ==========
    doc.add_heading("一、教学目标与重难点", level=2)

    # 知识与技能目标（三级标题）
    doc.add_heading("知识与技能目标", level=3)
    for obj in plan_content['teaching_objectives']['knowledge']:
        add_paragraph(doc, f"{obj}")

    # 过程与方法目标（三级标题）
    doc.add_heading("过程与方法目标", level=3)
    add_paragraph(doc, plan_content['teaching_objectives']['method'],
                  alignment=WD_ALIGN_PARAGRAPH.JUSTIFY)

    # 情感态度目标（三级标题，可选）
    if 'emotion' in plan_content['teaching_objectives']:
        doc.add_heading("情感态度目标", level=3)
        add_paragraph(doc, plan_content['teaching_objectives']['emotion'])

    # 重点、难点、常见误区（加粗标签 + 正文）
    for label, value in [
        ("教学重点", plan_content['key_points']),
        ("教学难点", plan_content['difficult_points']),
        ("常见误区预警", plan_content['common_mistakes']),
    ]:
        p = doc.add_paragraph()
        run_label = p.add_run(f"{label}：")
        set_run_font(run_label, '黑体', FONT_SIZE_SONG_WU, bold=True)
        run_val = p.add_run(str(value))
        set_run_font(run_val, '宋体', FONT_SIZE_SONG_WU)
        set_body_para(p)

    # ========== 二、教学流程与时间分配（二级标题） ==========
    doc.add_heading("二、教学流程与时间分配", level=2)

    # 表格（表头：加粗浅灰底纹，外粗内细边框）
    table = doc.add_table(rows=1, cols=3)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    # 取消表格默认样式，用自定义边框
    table.style = 'Table Grid'

    # 表头
    header_cells = table.rows[0].cells
    headers = ['环节', '时长(分钟)', '内容要点']
    for i, header in enumerate(headers):
        header_cells[i].text = header
        run = header_cells[i].paragraphs[0].runs[0]
        set_run_font(run, '黑体', FONT_SIZE_SONG_WU, True)
        header_cells[i].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_shading(header_cells[i], "D9D9D9")
        # 外粗内细：表头上边框加粗
        set_cell_border(header_cells[i],
                        top="single", top_sz="12",  # 外框粗
                        bottom="single", bottom_sz="4",
                        left="single", left_sz="4",
                        right="single", right_sz="4")

    # 数据行
    for row_idx, item in enumerate(plan_content['time_allocation']):
        row = table.add_row()
        row.cells[0].text = item['环节']
        row.cells[1].text = str(item['时长'])
        row.cells[2].text = item['要点']
        for col_idx, cell in enumerate(row.cells):
            set_run_font(cell.paragraphs[0].runs[0], '宋体', FONT_SIZE_SONG_WU)
            cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER if col_idx < 2 else WD_ALIGN_PARAGRAPH.LEFT
            # 最后一行下边框加粗
            bottom_sz = "12" if row_idx == len(plan_content['time_allocation']) - 1 else "4"
            set_cell_border(cell,
                            top="single", top_sz="4",
                            bottom="single", bottom_sz=bottom_sz,
                            left="single", left_sz="4",
                            right="single", right_sz="4")

    doc.add_paragraph()  # 表后空行

    # ========== 三、知识讲解要点（二级标题） ==========
    doc.add_heading("三、知识讲解要点", level=2)

    for i, kp in enumerate(plan_content['knowledge_points'], 1):
        # 知识点名称（四级标题：宋体，小四，加粗）
        kp_name = latex_to_unicode(kp['名称'])
        doc.add_heading(f"{i}. {kp_name}", level=4)

        details = [
            f"定义/概念：{latex_to_unicode(kp['定义'])}",
            f"通俗化解释：{latex_to_unicode(kp['解释'])}",
            f"常见考法：{latex_to_unicode(kp['考法'])}",
            f"易错提示：{latex_to_unicode(kp['易错'])}",
        ]
        for detail in details:
            label, _, text = detail.partition('：')
            p = doc.add_paragraph()
            run_l = p.add_run(f"{label}：")
            set_run_font(run_l, '宋体', FONT_SIZE_SONG_WU, bold=True)
            run_t = p.add_run(text)
            set_run_font(run_t, '宋体', FONT_SIZE_SONG_WU)
            set_body_para(p, before=0, after=2)

        # 如果有配图，插入到知识点下方
        if image_map and f'kp_{i-1}' in image_map:
            img_path = image_map[f'kp_{i-1}']
            if os.path.exists(img_path):
                # 插入配图（宽度不超过 12cm）
                p_img = doc.add_paragraph()
                p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_img.paragraph_format.first_line_indent = Pt(0)
                run_img = p_img.add_run()
                run_img.add_picture(img_path, width=Cm(10))

                # 图注
                add_paragraph(doc, f"图{i}：{kp_name} 示意图",
                              font_name='宋体', font_size=FONT_SIZE_SONG_WU,
                              alignment=WD_ALIGN_PARAGRAPH.CENTER, first_indent=0,
                              before=2, after=6)

    # ========== 四、例题精讲（二级标题） ==========
    doc.add_heading("四、例题精讲", level=2)

    for i, ex in enumerate(plan_content['examples'], 1):
        # 例题区用浅灰底色
        ex_table = doc.add_table(rows=1, cols=1)
        ex_table.style = 'Table Grid'
        cell = ex_table.cell(0, 0)
        cell.text = ""
        set_cell_border(cell, "nil", "nil", "nil", "nil", "0", "0", "0", "0")
        add_shading(cell, "F2F2F2")

        # 例标题
        p = cell.paragraphs[0]
        ex_title = latex_to_unicode(ex['题'])
        run = p.add_run(f"例{i}：{ex_title}")
        set_run_font(run, '黑体', FONT_SIZE_SONG_WU, True)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.first_line_indent = Pt(0)

        details = [
            ("考点分析", latex_to_unicode(ex['考点'])),
            ("完整解析", latex_to_unicode(ex['解析'])),
            ("点拨语", latex_to_unicode(ex['点拨'])),
            ("变式拓展", latex_to_unicode(ex['变式'])),
        ]
        for label, value in details:
            p = cell.add_paragraph()
            run_l = p.add_run(f"{label}：")
            set_run_font(run_l, '宋体', FONT_SIZE_SONG_WU, bold=True)
            run_v = p.add_run(value)
            set_run_font(run_v, '宋体', FONT_SIZE_SONG_WU)
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.first_line_indent = Pt(21)

        # 如果有配图，插入到例题下方
        if image_map and f'ex_{i-1}' in image_map:
            img_path = image_map[f'ex_{i-1}']
            if os.path.exists(img_path):
                p_img = doc.add_paragraph()
                p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_img.paragraph_format.first_line_indent = Pt(0)
                run_img = p_img.add_run()
                run_img.add_picture(img_path, width=Cm(8))

                add_paragraph(doc, f"图：例{i} 示意图",
                              font_name='宋体', font_size=FONT_SIZE_SONG_WU,
                              alignment=WD_ALIGN_PARAGRAPH.CENTER, first_indent=0,
                              before=2, after=6)

        doc.add_paragraph()  # 题后空行

    # ========== 五、随堂练习（二级标题） ==========
    doc.add_heading("五、随堂练习", level=2)

    for i, ex in enumerate(plan_content['exercises'], 1):
        add_paragraph(doc, f"{i}. {ex['题']}", before=0, after=12)

    # 答案与简析（加粗标签）
    p = doc.add_paragraph()
    run = p.add_run("答案与简析：")
    set_run_font(run, '黑体', FONT_SIZE_SONG_WU, True)
    set_body_para(p, before=6, after=3)

    for i, ex in enumerate(plan_content['exercises'], 1):
        add_paragraph(doc, f"{i}. {ex['答案']}（{ex['解析']}）", before=0, after=2)

    # ========== 六、课后作业（二级标题） ==========
    doc.add_heading("六、课后作业", level=2)

    # 基础巩固
    doc.add_heading("基础巩固", level=3)
    for i, hw in enumerate(plan_content['homework_basic'], 1):
        add_paragraph(
            doc, f"{i}. {hw['题']}（预计 {hw['用时']} 分钟，批改重点：{hw['批改重点']}）",
            before=0, after=2)

    # 能力提升
    doc.add_heading("能力提升", level=3)
    for i, hw in enumerate(plan_content['homework_advanced'], 1):
        add_paragraph(
            doc, f"{i}. {hw['题']}（预计 {hw['用时']} 分钟，批改重点：{hw['批改重点']}）",
            before=0, after=2)

    # 完成情况 / 家长签字
    add_paragraph(doc, "完成情况：_________________________________", before=12, after=6, first_indent=0)
    add_paragraph(doc, "家长签字：_________________________________", first_indent=0)

    # ========== 七、备忘卡片（二级标题） ==========
    doc.add_heading("七、备忘卡片", level=2)

    # 知识清单
    doc.add_heading("本节课知识清单", level=3)
    for i, item in enumerate(plan_content['knowledge_summary'], 1):
        add_paragraph(doc, f"{i}. {item}", before=0, after=2)

    # 必问的3个关键问题
    doc.add_heading("必问的 3 个关键问题", level=3)
    for i, q in enumerate(plan_content['key_questions'], 1):
        add_paragraph(doc, f"{i}. {q}", before=0, after=2)

    # 易错点速查
    doc.add_heading("易错点速查", level=3)
    for i, m in enumerate(plan_content['mistake_quick_ref'], 1):
        add_paragraph(doc, f"{i}. {m}", before=0, after=2)

    # 家长沟通要点
    doc.add_heading("课后家长沟通要点", level=3)
    add_paragraph(doc, plan_content['parent_communication'], before=0, after=6,
                  alignment=WD_ALIGN_PARAGRAPH.JUSTIFY)

    # ========== 保存文件 ==========
    filename = os.path.join(
        folder_path,
        f"{student_info['name']}_{student_info['topic']}_教案.docx"
    )
    doc.save(filename)
    return filename


if __name__ == '__main__':
    student_info = {
        'name': '小明',
        'subject': '英语',
        'grade': '六年级',
        'textbook': '人教版',
        'topic': '动词不定式',
        'school_type': '普通',
        'exam_type': '单元测',
        'weak_points': '各时态均需强化',
        'learning_style': '视觉型',
        'teaching_style': '鼓励型',
        'duration': 60,
        'date': '2026-05-23',
    }

    plan_content = {
        'teaching_objectives': {
            'knowledge': ['理解动词不定式的基本结构 (to + 动词原形)',
                          '掌握动词不定式作宾语 (want/like/hope to do) 的用法'],
            'method': '通过对比归纳，区分动词不定式与动词ing形式的用法差异'
        },
        'key_points': '动词不定式的基本结构及作宾语的用法',
        'difficult_points': '动词不定式在句中作不同成分的辨别',
        'common_mistakes': '忘记to、动词形式错误、与动名词混淆',
        'time_allocation': [
            {'环节': '导入', '时长': 5, '要点': '复习旧知，引出动词不定式'},
            {'环节': '新知讲解', '时长': 15, '要点': '结构讲解 + 作宾语/状语用法'},
            {'环节': '例题演示', '时长': 12, '要点': '3道典型例题精讲'},
            {'环节': '互动练习', '时长': 15, '要点': '5道随堂练习'},
            {'环节': '总结回顾', '时长': 3, '要点': '知识梳理 + 易错强调'},
        ],
        'knowledge_points': [
            {'名称': '动词不定式的定义',
             '定义': '动词不定式是"to + 动词原形"构成的一种非谓语动词形式',
             '解释': '就像给动词穿上"to"这件外套，让它能在句中扮演不同角色',
             '考法': '判断动词不定式在句中的成分',
             '易错': '忘记写to或to后面误用ing形式'},
            {'名称': '动词不定式作宾语',
             '定义': '某些动词后需要用动词不定式作宾语，如 want, like, hope, plan',
             '解释': '这些动词后不能直接加动词原形，要用 to + 动词原形',
             '考法': '选择题中判断动词后的搭配',
             '易错': '常见错误：I want go home (漏to) -> I want to go home'},
        ],
        'examples': [
            {'题': 'I want ___ (play) football after school.',
             '考点': 'want to do 结构',
             '解析': 'want 后接动词不定式作宾语，答案为 to play',
             '点拨': '问学生："want后面能直接加play吗？"',
             '变式': 'She likes ___ (read) books.'},
            {'题': 'My mother hopes ___ (buy) a new dress.',
             '考点': 'hope to do 结构',
             '解析': 'hope 后接动词不定式，答案为 to buy',
             '点拨': '提醒学生 hope 和 want 用法相同',
             '变式': 'They plan ___ (visit) the museum.'},
            {'题': 'He went to the library ___ (borrow) some books.',
             '考点': '动词不定式作目的状语',
             '解析': '用动词不定式表示"去图书馆"的目的，答案为 to borrow',
             '点拨': '问学生："他去图书馆是为了什么？"',
             '变式': 'She came here ___ (help) me.'},
        ],
        'exercises': [
            {'题': 'I hope ___ (see) you soon.', '答案': 'to see', '解析': 'hope to do'},
            {'题': 'They want ___ (play) basketball.', '答案': 'to play', '解析': 'want to do'},
            {'题': 'She likes ___ (sing) songs.', '答案': 'to sing', '解析': 'like to do'},
            {'题': 'We went to the park ___ (fly) kites.', '答案': 'to fly', '解析': '目的状语'},
            {'题': 'My father plans ___ (buy) a car.', '答案': 'to buy', '解析': 'plan to do'},
        ],
        'homework_basic': [
            {'题': '用动词不定式填空：I want ___ (eat) an apple.', '用时': 3, '批改重点': 'to 是否遗漏'},
            {'题': 'She hopes ___ (get) good grades.', '用时': 3, '批改重点': 'hope to do 结构'},
            {'题': 'They like ___ (swim) in summer.', '用时': 3, '批改重点': 'like to do 结构'},
            {'题': 'He plans ___ (study) hard.', '用时': 3, '批改重点': 'plan to do 结构'},
        ],
        'homework_advanced': [
            {'题': '用动词不定式改写句子：I want that I can go to Beijing.', '用时': 5, '批改重点': '是否转为 to go'},
            {'题': 'My mother went to the supermarket. She wanted to buy some food.（合并为一句）', '用时': 5, '批改重点': '目的状语的理解'},
        ],
        'knowledge_summary': [
            '动词不定式 = to + 动词原形',
            'want / like / hope / plan + to do',
            '动词不定式可作宾语和目的状语',
            'to 后面必须用动词原形',
        ],
        'key_questions': [
            '动词不定式的基本结构是什么？',
            '哪些动词后面常接动词不定式作宾语？',
            '动词不定式表示目的时怎么用？',
        ],
        'mistake_quick_ref': [
            '遗忘 to (如 want go)',
            'to 后面误用 ing 形式',
            '与动名词混淆',
        ],
        'parent_communication': '本节课学习了动词不定式的基本结构和用法。小明需要重点掌握 want, like, hope, plan 等动词后接 to do 的搭配，注意不要遗漏 to。建议在家多做填空练习，巩固结构意识。',
    }

    filename = create_teaching_plan(student_info, plan_content)
    print(f"教案已生成：{filename}")
