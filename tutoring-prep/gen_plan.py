# -*- coding: utf-8 -*-
import os
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

def set_cell_shading(cell, color):
    shading = OxmlElement('w:shd')
    shading.set(qn('w:fill'), color)
    cell._tc.get_or_add_tcPr().append(shading)

def set_run_font(run, font_name='宋体', font_size=12, bold=False):
    run.font.name = font_name
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run._element.rPr.rFonts.set(qn('w:eastAsia'), font_name)

def set_paragraph_spacing(para, before=0, after=6, line_spacing=1.15):
    para.paragraph_format.space_before = Pt(before)
    para.paragraph_format.space_after = Pt(after)
    para.paragraph_format.line_spacing = line_spacing

def add_heading(doc, text, font_size=14, center=True):
    para = doc.add_paragraph()
    run = para.add_run(text)
    set_run_font(run, '黑体', font_size, bold=True)
    if center:
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_paragraph_spacing(para, before=6, after=6)
    return para

def add_normal_para(doc, text, font_size=12, bold=False):
    para = doc.add_paragraph()
    run = para.add_run(text)
    set_run_font(run, '宋体', font_size, bold=bold)
    set_paragraph_spacing(para, before=0, after=3)
    return para

def add_bullet_para(doc, text, font_size=12):
    para = doc.add_paragraph()
    run = para.add_run('  ' + text)
    set_run_font(run, '宋体', font_size)
    set_paragraph_spacing(para, before=0, after=2)
    return para

folder_path = os.path.join(os.path.dirname(os.path.abspath('.')), 'tutoring-prep', '教案')
if not os.path.exists(folder_path):
    os.makedirs(folder_path)

doc = Document()
section = doc.sections[0]
section.page_width = Cm(21)
section.page_height = Cm(29.7)
section.left_margin = Cm(1.2)
section.right_margin = Cm(1.2)
section.top_margin = Cm(1.2)
section.bottom_margin = Cm(1.2)

# 封面区
add_heading(doc, '定语从句 家教备课教案', font_size=18)

info_items = [
    ('学生姓名', '小明'),
    ('所属科目', '英语'),
    ('年级', '六年级'),
    ('教材版本', '人教版'),
    ('课时长', '60分钟'),
    ('日期', '2026年5月16日'),
]
for label, value in info_items:
    para = doc.add_paragraph()
    run1 = para.add_run(label + '：')
    set_run_font(run1, '宋体', 12, bold=True)
    run2 = para.add_run(value)
    set_run_font(run2, '宋体', 12)
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_paragraph_spacing(para, before=2, after=2)

doc.add_paragraph()

# 一、教学目标与重难点
add_heading(doc, '一、教学目标与重难点', font_size=14)
add_normal_para(doc, '【知识与技能目标】')
add_bullet_para(doc, '理解定语从句的概念，掌握关系代词 who、which、that 的用法')
add_bullet_para(doc, '能正确使用关系代词连接主句与从句，使句子更加丰富')
add_bullet_para(doc, '能识别并改写含有定语从句的复合句')
add_normal_para(doc, '【过程与方法目标】')
add_bullet_para(doc, '通过图片情景导入、观察比较、归纳总结，培养学生的语法思维能力')
add_bullet_para(doc, '采用鼓励式教学，给予充分的肯定和表扬，增强学习信心')
add_normal_para(doc, '【教学重点】')
add_bullet_para(doc, '关系代词 who、which、that 的正确选用')
add_bullet_para(doc, '定语从句的基本结构：先行词 + 关系代词 + 从句')
add_normal_para(doc, '【教学难点】')
add_bullet_para(doc, '关系代词与被修饰词（先行词）的对应关系')
add_bullet_para(doc, 'that 与 which、who 与 that 在使用场景上的区别')
add_normal_para(doc, '【常见误区预警】')
add_bullet_para(doc, 'who 和 which 混用：把修饰人的词误用 which，如 This is the girl which sings.（错）')
add_bullet_para(doc, '关系代词省略错误：在限定性定语从句中，关系代词作宾语时可省略，但作主语时不能省略')
add_bullet_para(doc, 'that 和 which 混淆：非限制性定语从句中只用 which，不用 that')
doc.add_paragraph()

# 二、教学流程与时间分配
add_heading(doc, '二、教学流程与时间分配', font_size=14)
table = doc.add_table(rows=6, cols=3)
table.style = 'Table Grid'
table.alignment = WD_TABLE_ALIGNMENT.CENTER
headers = ['环节', '时长(分钟)', '内容要点']
for i, header in enumerate(headers):
    cell = table.rows[0].cells[i]
    cell.text = header
    set_run_font(cell.paragraphs[0].runs[0], '黑体', 11, bold=True)
    set_cell_shading(cell, 'D9D9D9')
    cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
data = [
    ('导入', '5', '用图片引出"修饰名词"的概念'),
    ('新知讲解', '15', '定语从句定义、关系代词 who/which/that 用法'),
    ('例题演示', '15', '3道典型例题逐步讲解'),
    ('互动练习', '15', '学生翻译练习+即时点评'),
    ('总结回顾', '10', '知识梳理+作业布置'),
]
for i, row_data in enumerate(data):
    for j, cell_text in enumerate(row_data):
        cell = table.rows[i + 1].cells[j]
        cell.text = cell_text
        set_run_font(cell.paragraphs[0].runs[0], '宋体', 10)
        if j == 1:
            cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
doc.add_paragraph()

# 三、知识讲解要点
add_heading(doc, '三、知识讲解要点', font_size=14)
kp_list = [
    ('知识点1：定语从句概述', '定语从句是修饰名词或代词的从句，用关系代词连接。', '可以理解为"给名词戴帽子"，如 the book（那本书）→ the book which is on the desk（桌上那本书）', '选择题：选出含有定语从句的句子', '易错：把定语从句与并列句混淆。'),
    ('知识点2：关系代词 who 的用法', 'who 用于指人，在定语从句中作主语或宾语。作主语时不可省略，作宾语时可省略。', '记忆口诀：指人用 who，主语位置不可省。', '填空题：The boy _____ is playing is my brother.', '易错：在非限制性定语从句中用 who。'),
    ('知识点3：关系代词 which 的用法', 'which 用于指物，在定语从句中作主语或宾语。作主语时不可省略，作宾语时可省略。', '记忆口诀：指物用 which，与 who 对应。', '填空题：The book _____ is on the desk is mine.', '易错：在非限制性定语从句中误用 that。'),
    ('知识点4：关系代词 that 的用法', 'that 既可指人也可指物，多用于限定性定语从句中。', '记忆口诀：that 是万能牌，但非限制性从句不用它。', '填空题：The boy that/who likes math is clever.', '易错：在非限制性定语从句中误用 that。'),
    ('知识点5：选用规则', '指人用 who，指物用 which，两者都行用 that。宾语时可省略。', '记忆口诀：人 who，物 which，两者都行用 that，宾语可省要牢记。', '选择题：先行词指人、从句缺主语 → who 或 that', '易错：在所有情况下都用 that。'),
    ('知识点6：只用 that 的情况', '先行词为 everything/something/all 等；先行词被最高级/序数词修饰；主句以 there be 开头。', '记忆口诀：最、高、序、全都用 that。', '填空题：This is the best book _____ I have ever read.', '易错：混用 which 和 that。'),
    ('知识点7：非限制性定语从句', '用逗号与主句隔开，只用 who/which，不用 that。', '与��定性从句的区别：去掉后不影响基本意思。', '例句：My father, who is a teacher, is kind.', '易错：忽略逗号，或误用 that。'),
    ('知识点8：关系代词作宾语可省略', '在限定性定语从句中，当关系代词作宾语时可以省略。', '口诀：宾语可省，主语不可。', 'The book (which/that) I bought is new.', '易错：在主语位置误删关系代词。'),
]
for title, definition, analogy, exam_tip, error_tip in kp_list:
    para = doc.add_paragraph()
    run = para.add_run(title)
    set_run_font(run, '黑体', 12, bold=True)
    set_paragraph_spacing(para, before=4, after=2)
    for item_text, label in [(definition, '定义：'), (analogy, '通俗解释：'), (exam_tip, '常见考法：'), (error_tip, '易错提示：')]:
        if item_text:
            para = doc.add_paragraph()
            run1 = para.add_run(label)
            set_run_font(run1, '宋体', 11, bold=True)
            run2 = para.add_run(item_text)
            set_run_font(run2, '宋体', 11)
            set_paragraph_spacing(para, before=0, after=2)

# 四、例题精讲
add_heading(doc, '四、例题精讲', font_size=14)
examples = [
    ('例题1（基础题）', '用适当的关系代词填空：The boy _____ is playing football is my brother.', '考点：关系代词作主语时指人用 who 或 that。', '解题步骤：\n1. 先行词：The boy（指人）\n2. 从句缺主语，用 who 或 that\n答案：who / that', '指人作主语，who 或 that 都可以！', '变式：The girl _____ sang at the party is my sister.'),
    ('例题2（基础题）', '选择正确答案：This is the book _____ I bought yesterday. A. who B. which C. that D. all', '考点：关系代词指物，且在从句中作宾语。', '解题步骤：\n1. 先行词：the book（指物）\n2. 从句中 bought 缺宾语，which/that 都可，也可省略\n答案：D', '宾语位置的关系代词很灵活，which 和 that 都可以，甚至可以省略！', '变式：The song _____ he sang is beautiful.'),
    ('例题3（提高题）', '改写句子：The book which is on the desk is mine.（改为非限制性定语从句）', '考点：非限制性定语从句的写法。', '解题步骤：\n1. 非限制性定语从句要用逗号与主句隔开\n2. 非限制性定语从句中不用 that，只用 which\n答案：The book, which is on the desk, is mine.', '非限制性从句用逗号，不用 that！', '变式：He is the teacher. He taught me English. → He is the teacher, who taught me English.'),
]
for title, question, analysis, solution, tip, variant in examples:
    para = doc.add_paragraph()
    run = para.add_run(title)
    set_run_font(run, '黑体', 12, bold=True)
    set_paragraph_spacing(para, before=6, after=2)
    for label, content in [('题目：', question), ('考点分析：', analysis), ('完整解析：', solution), ('点拨：', tip), ('变式拓展：', variant)]:
        para = doc.add_paragraph()
        run1 = para.add_run(label)
        set_run_font(run1, '宋体', 11, bold=True)
        run2 = para.add_run(content)
        set_run_font(run2, '宋体', 11)
        set_paragraph_spacing(para, before=0, after=2)
doc.add_paragraph()

# 五、随堂练习
add_heading(doc, '五、随堂练习', font_size=14)
add_normal_para(doc, '【基础题】请用适当的关系代词填空：')
exercises = [
    '1. The boy _____ is wearing a red shirt is my friend.',
    '2. The book _____ I borrowed from the library is interesting.',
    '3. The teacher _____ teaches us English is very kind.',
    '4. The cat _____ is sleeping on the sofa is mine.',
]
for ex in exercises:
    add_bullet_para(doc, ex)
add_normal_para(doc, '【提高题】按要求改写句子：')
exercises2 = [
    '5. The girl is my sister. She sang at the party.（合并为定语从句）',
    '6. I have a book. It is about history.（合并为定语从句，用 which）',
]
for ex in exercises2:
    add_bullet_para(doc, ex)
doc.add_paragraph()
add_normal_para(doc, '【参考答案与简析】')
answers = [
    '1. who / that — 指人，从句缺主语',
    '2. which / that / 省略 — 指物，从句缺宾语',
    '3. who / that — 指人，从句缺主语',
    '4. which / that — 指物，从句缺主语',
    '5. The girl who sang at the party is my sister.',
    '6. I have a book which is about history.',
]
for ans in answers:
    add_bullet_para(doc, ans)
doc.add_paragraph()

# 六、课后作业
add_heading(doc, '六、课后作业', font_size=14)
add_normal_para(doc, '【基础巩固】（预计用时15分钟）')
add_bullet_para(doc, '1. 用适当的关系代词填空：The boy _____ helped me is a policeman.')
add_bullet_para(doc, '2. 用适当的关系代词填空：The book _____ I bought yesterday is interesting.')
add_bullet_para(doc, '3. 改写句子：I know the girl. She is singing.（合并为定语从句）')
add_bullet_para(doc, '4. 翻译句子：那个在踢足球的男孩是我的弟弟。')
add_normal_para(doc, '【能力提升】（预计用时20分钟）')
add_bullet_para(doc, '1. 判断正误并改正：The book which is on the desk, is mine.（标点错误）')
add_bullet_para(doc, '2. 用 that 或 which 填空：This is the best film _____ I have ever seen.')
add_bullet_para(doc, '3. 写作练习：用定语从句写5句话，描述你的家人或朋友。')
doc.add_paragraph()
para = doc.add_paragraph()
run = para.add_run('完成情况：__________    家长签字：__________')
set_run_font(run, '宋体', 11)
para.alignment = WD_ALIGN_PARAGRAPH.CENTER
doc.add_paragraph()

# 七、备忘卡片
add_heading(doc, '七、备忘卡片', font_size=14)
add_normal_para(doc, '【本节课知识清单】')
summary = [
    '定语从句：修饰名词的从句，用关系代词连接',
    'who 指人，作主语或宾语',
    'which 指物，作主语或宾语',
    'that 既可指人也可指物，多用于限定性定语从句',
    '作宾语时，关系代词可省略',
    '非限制性定语从句用逗号，不用 that',
    '只用 that：先行词为 all/最高级/序数词等',
]
for s in summary:
    add_bullet_para(doc, s)
add_normal_para(doc, '【必问的3个关键问题】')
questions = [
    '问题1：指人的先行词，在从句中作主语，应该用哪个关系代词？',
    '问题2：关系代词在什么情况下可以省略？',
    '问题3：非限制性定语从句和限定性定语从句有什么区别？',
]
for q in questions:
    add_bullet_para(doc, q)
add_normal_para(doc, '【易错点速查】')
errors = [
    '错：This is the girl which sings. → 正：This is the girl who sings.（指人用 who）',
    '错：The book, that is on the desk is mine. → 正：The book, which is on the desk, is mine.',
    '错：The book which I bought it is new. → 正：The book (which/that) I bought is new.',
]
for e in errors:
    add_bullet_para(doc, e)
add_normal_para(doc, '【课��家长沟通要点】')
parent_tips = [
    '学情简报：今天学习了定语从句的概念和关系代词 who、which、that 的用法。小明课堂表现积极，对"给名词戴帽子"这个比喻理解得比较好。',
    '家庭配合建议：建议每天让孩子用定语从句描述家人或朋友，5-10分钟即可，形成语感。',
    '下次课预告：下一节课将继续学习关系副词（where、when、why）的用法。',
]
for tip in parent_tips:
    add_bullet_para(doc, tip)

# 保存
filename = os.path.join(folder_path, '小明_定语从句_教案.docx')
doc.save(filename)
print('教案已生成：' + filename)