# -*- coding: utf-8 -*-
"""
家教备课 Word 教案生成器
依赖：pip install python-docx
"""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


def set_run_font(run, font_name='宋体', font_size=12, bold=False):
    """设置 Run 的字体"""
    run.font.name = font_name
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run._element.rPr.rFonts.set(qn('w:eastAsia'), font_name)


def set_paragraph_spacing(para, before=0, after=6, line_spacing=1.15):
    """设置段落间距"""
    para.paragraph_format.space_before = Pt(before)
    para.paragraph_format.space_after = Pt(after)
    para.paragraph_format.line_spacing = line_spacing


def add_shading(cell, fill_color="D9D9D9"):
    """为单元格添加背景色"""
    shading_elm = OxmlElement('w:shd')
    shading_elm.set(qn('w:fill'), fill_color)
    cell._tc.get_or_add_tcPr().append(shading_elm)


def create_teaching_plan(student_info, plan_content):
    """
    生成 Word 教案文件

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
    """
    # 自动创建教案文件夹
    folder_path = os.path.join(os.path.dirname(__file__), '教案')
    if not os.path.exists(folder_path):
        os.makedirs(folder_path)

    doc = Document()

    # ========== ��面设置 A4 ==========
    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(1.2)
    section.right_margin = Cm(1.2)
    section.top_margin = Cm(1.2)
    section.bottom_margin = Cm(1.2)

    # ========== 封面区 ==========
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run(f"{student_info['topic']} 家教备课教案")
    set_run_font(run, '黑体', 22, True)
    set_paragraph_spacing(title, before=0, after=20)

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
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(item)
        set_run_font(run, '宋体', 12)
        set_paragraph_spacing(p, before=0, after=6)

    doc.add_paragraph()

    # ========== 一、教学目标与重难点 ==========
    h1 = doc.add_paragraph()
    run = h1.add_run("一、教学目标与重难点")
    set_run_font(run, '黑体', 14, True)
    set_paragraph_spacing(h1, before=12, after=6)

    # 知识与技能目标
    p = doc.add_paragraph()
    run = p.add_run("知识与技能目标：")
    set_run_font(run, '宋体', 12, True)
    set_paragraph_spacing(p, before=0, after=3)
    for obj in plan_content['teaching_objectives']['knowledge']:
        p = doc.add_paragraph(f"  {obj}")
        set_run_font(p.runs[0], '宋体', 12)
        set_paragraph_spacing(p, before=0, after=3)

    # 过程与方法目标
    p = doc.add_paragraph()
    run = p.add_run("过程与方法目标：")
    set_run_font(run, '宋体', 12, True)
    set_paragraph_spacing(p, before=0, after=3)
    p2 = doc.add_paragraph(f"  {plan_content['teaching_objectives']['method']}")
    set_run_font(p2.runs[0], '宋体', 12)
    set_paragraph_spacing(p2, before=0, after=3)

    # 重点
    p = doc.add_paragraph()
    run = p.add_run(f"重点：{plan_content['key_points']}")
    set_run_font(run, '宋体', 12)
    set_paragraph_spacing(p, before=0, after=3)

    # 难点
    p = doc.add_paragraph()
    run = p.add_run(f"难点：{plan_content['difficult_points']}")
    set_run_font(run, '宋体', 12)
    set_paragraph_spacing(p, before=0, after=3)

    # 常见误区
    p = doc.add_paragraph()
    run = p.add_run(f"常见误区预警：{plan_content['common_mistakes']}")
    set_run_font(run, '宋体', 12)
    set_paragraph_spacing(p, before=0, after=6)

    # ========== 二、教学流程与时间分配 ==========
    h2 = doc.add_paragraph()
    run = h2.add_run("二、教学流程与时间分配")
    set_run_font(run, '黑体', 14, True)
    set_paragraph_spacing(h2, before=12, after=6)

    # 时间分配表格
    table = doc.add_table(rows=1, cols=3)
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    # 表头
    header_cells = table.rows[0].cells
    headers = ['环节', '时长(分钟)', '内容要点']
    for i, header in enumerate(headers):
        header_cells[i].text = header
        run = header_cells[i].paragraphs[0].runs[0]
        set_run_font(run, '黑体', 12, True)
        add_shading(header_cells[i], "D9D9D9")

    # 数据行
    for item in plan_content['time_allocation']:
        row = table.add_row()
        row.cells[0].text = item['环节']
        row.cells[1].text = str(item['时长'])
        row.cells[2].text = item['要点']
        for cell in row.cells:
            set_run_font(cell.paragraphs[0].runs[0], '宋体', 11)

    doc.add_paragraph()

    # ========== 三、知识讲解要点 ==========
    h3 = doc.add_paragraph()
    run = h3.add_run("三、知识讲解要点")
    set_run_font(run, '黑体', 14, True)
    set_paragraph_spacing(h3, before=12, after=6)

    for i, kp in enumerate(plan_content['knowledge_points'], 1):
        p = doc.add_paragraph()
        run = p.add_run(f"{i}. {kp['名称']}")
        set_run_font(run, '宋体', 12, True)
        set_paragraph_spacing(p, before=0, after=3)

        details = [
            f"定义/概念：{kp['定义']}",
            f"通俗化解释：{kp['解释']}",
            f"常见考法：{kp['考法']}",
            f"易错提示：{kp['易错']}",
        ]
        for detail in details:
            p = doc.add_paragraph(f"  {detail}")
            set_run_font(p.runs[0], '宋体', 11)
            set_paragraph_spacing(p, before=0, after=2)

    # ========== 四、例题精讲 ==========
    h4 = doc.add_paragraph()
    run = h4.add_run("四、例题精讲")
    set_run_font(run, '黑体', 14, True)
    set_paragraph_spacing(h4, before=12, after=6)

    for i, ex in enumerate(plan_content['examples'], 1):
        # 题目
        p = doc.add_paragraph()
        run = p.add_run(f"例{i}：{ex['题']}")
        set_run_font(run, '宋体', 12, True)
        set_paragraph_spacing(p, before=0, after=3)

        details = [
            f"考点分析：{ex['考点']}",
            f"完整解析：{ex['解析']}",
            f"点拨语：{ex['点拨']}",
            f"变式拓展：{ex['变式']}",
        ]
        for detail in details:
            p = doc.add_paragraph(f"  {detail}")
            set_run_font(p.runs[0], '宋体', 11)
            set_paragraph_spacing(p, before=0, after=2)

    # ========== 五、随堂练习 ==========
    h5 = doc.add_paragraph()
    run = h5.add_run("五、随堂练习")
    set_run_font(run, '黑体', 14, True)
    set_paragraph_spacing(h5, before=12, after=6)

    for i, ex in enumerate(plan_content['exercises'], 1):
        p = doc.add_paragraph()
        run = p.add_run(f"{i}. {ex['题']}")
        set_run_font(run, '宋体', 12)
        set_paragraph_spacing(p, before=0, after=12)  # 留空位

    # 答案与简析
    p = doc.add_paragraph()
    run = p.add_run("答案与简析：")
    set_run_font(run, '宋体', 12, True)
    set_paragraph_spacing(p, before=6, after=3)

    for i, ex in enumerate(plan_content['exercises'], 1):
        p = doc.add_paragraph(f"{i}. {ex['答案']}（{ex['解析']}）")
        set_run_font(p.runs[0], '宋体', 11)
        set_paragraph_spacing(p, before=0, after=2)

    # ========== 六、课后作业 ==========
    h6 = doc.add_paragraph()
    run = h6.add_run("六、课后作业")
    set_run_font(run, '黑体', 14, True)
    set_paragraph_spacing(h6, before=12, after=6)

    # 基础巩固
    p = doc.add_paragraph()
    run = p.add_run("基础巩固：")
    set_run_font(run, '宋体', 12, True)
    set_paragraph_spacing(p, before=0, after=3)
    for i, hw in enumerate(plan_content['homework_basic'], 1):
        p = doc.add_paragraph(f"{i}. {hw['题']}（预计 {hw['用时']} 分钟，批改重点：{hw['批改重点']}）")
        set_run_font(p.runs[0], '宋体', 11)
        set_paragraph_spacing(p, before=0, after=2)

    # 能力提升
    p = doc.add_paragraph()
    run = p.add_run("能力提升：")
    set_run_font(run, '宋体', 12, True)
    set_paragraph_spacing(p, before=6, after=3)
    for i, hw in enumerate(plan_content['homework_advanced'], 1):
        p = doc.add_paragraph(f"{i}. {hw['题']}（预计 {hw['用时']} 分钟，批改重点：{hw['批改重点']}）")
        set_run_font(p.runs[0], '宋体', 11)
        set_paragraph_spacing(p, before=0, after=2)

    # 完成情况和家长签字
    p = doc.add_paragraph()
    run = p.add_run("完成情况：")
    set_run_font(run, '宋体', 12)
    set_paragraph_spacing(p, before=12, after=6)
    p = doc.add_paragraph("家长签字：")
    set_run_font(p.runs[0], '宋体', 12)
    set_paragraph_spacing(p, before=0, after=6)

    # ========== 七、备忘卡片 ==========
    h7 = doc.add_paragraph()
    run = h7.add_run("七、备忘卡片")
    set_run_font(run, '黑体', 14, True)
    set_paragraph_spacing(h7, before=12, after=6)

    # 知识清单
    p = doc.add_paragraph()
    run = p.add_run("本节课知识清单：")
    set_run_font(run, '宋体', 12, True)
    set_paragraph_spacing(p, before=0, after=3)
    for i, item in enumerate(plan_content['knowledge_summary'], 1):
        p = doc.add_paragraph(f"{i}. {item}")
        set_run_font(p.runs[0], '宋体', 11)
        set_paragraph_spacing(p, before=0, after=2)

    # 必问题目
    p = doc.add_paragraph()
    run = p.add_run("必问的 3 个关键问题：")
    set_run_font(run, '宋体', 12, True)
    set_paragraph_spacing(p, before=6, after=3)
    for i, q in enumerate(plan_content['key_questions'], 1):
        p = doc.add_paragraph(f"{i}. {q}")
        set_run_font(p.runs[0], '宋体', 11)
        set_paragraph_spacing(p, before=0, after=2)

    # 易错点速查
    p = doc.add_paragraph()
    run = p.add_run("易错点速查：")
    set_run_font(run, '宋体', 12, True)
    set_paragraph_spacing(p, before=6, after=3)
    for i, m in enumerate(plan_content['mistake_quick_ref'], 1):
        p = doc.add_paragraph(f"{i}. {m}")
        set_run_font(p.runs[0], '宋体', 11)
        set_paragraph_spacing(p, before=0, after=2)

    # 家长沟通要点
    p = doc.add_paragraph()
    run = p.add_run("课后家长沟通要点：")
    set_run_font(run, '宋体', 12, True)
    set_paragraph_spacing(p, before=6, after=3)
    p = doc.add_paragraph(plan_content['parent_communication'])
    set_run_font(p.runs[0], '宋体', 11)
    set_paragraph_spacing(p, before=0, after=6)

    # ========== 保存文件 ==========
    filename = os.path.join(
        folder_path,
        f"{student_info['name']}_{student_info['topic']}_教案.docx"
    )
    doc.save(filename)
    return filename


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
        'date': '2026-05-16',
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

    filename = create_teaching_plan(student_info, plan_content)
    print(f"教案已生成：{filename}")