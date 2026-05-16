# -*- coding: utf-8 -*-
import os
import sys
os.environ['PYTHONIOENCODING'] = 'utf-8'
sys.stdout.reconfigure(encoding='utf-8')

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

def add_heading(doc, text, font_size=14):
    para = doc.add_paragraph()
    run = para.add_run(text)
    set_run_font(run, '黑体', font_size, bold=True)
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_paragraph_spacing(para, before=6, after=6)
    return para

def add_normal_para(doc, text, font_size=12):
    para = doc.add_paragraph()
    run = para.add_run(text)
    set_run_font(run, '宋体', font_size)
    set_paragraph_spacing(para, before=0, after=3)
    return para

def add_bullet_para(doc, text, font_size=12):
    para = doc.add_paragraph()
    run = para.add_run('  ' + text)
    set_run_font(run, '宋体', font_size)
    set_paragraph_spacing(para, before=0, after=2)
    return para

folder_path = os.path.join(os.path.dirname(__file__), '教案')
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
add_heading(doc, 'be动词 家教备课教案', font_size=18)
doc.add_paragraph()
info_items = [
    ('学生姓名', '郑浩南'),
    ('所属科目', '英语'),
    ('年级', '六年级'),
    ('教材版本', '人教版'),
    ('课时长', '90分钟'),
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

doc.add_page_break()

# 一、教学目标与重难点
add_heading(doc, '一、教学目标与重难点', font_size=14)
add_normal_para(doc, '【知识与技能目标】')
add_bullet_para(doc, '掌握 be 动词 am、is、are 的基本用法')
add_bullet_para(doc, '能正确使用 be 动词的肯定句、否定句和一般疑问句')
add_bullet_para(doc, '认得并会使用 be 动词的缩略形式（I am / He is / They are / is not / are not）')
add_normal_para(doc, '【过程与方法目标】')
add_bullet_para(doc, '通过听说练习、情景对话、游戏互动等方式，让学生在语境中感受和运用 be 动词')
add_bullet_para(doc, '采用鼓励式教学，给予充分的肯定和表扬，增强学习信心')
add_normal_para(doc, '【情感态度目标】')
add_bullet_para(doc, '消除对英语语法的畏惧心理，建立学习英语的自信心和兴趣')
add_normal_para(doc, '【教学重点】')
add_bullet_para(doc, 'am、is、are 三个 be 动词的正确选用')
add_bullet_para(doc, 'be 动词的缩略形式（I am = I am / He is = He is / They are = They are）')
add_normal_para(doc, '【教学难点】')
add_bullet_para(doc, 'be 动词后面不能跟动词原形（如 I am dance 错，应为 I am dancing 或 I dance）')
add_bullet_para(doc, '易混淆 be 动词与普通动词（在一般现在时中，普通动词做谓语，be 动词做系动词）')
add_normal_para(doc, '【常见误区预警】')
add_bullet_para(doc, 'be 动词后直接加动词原形：I am have a dog.（错）→ I have a dog.（对）或 I am having a dog.（对）')
add_bullet_para(doc, '主谓搭配错误：They is students.（错）→ They are students.（对）')
add_bullet_para(doc, '缩写形式混用或遗漏：He not is tall.（错）→ He is not tall. 或 He isn\'t tall.（对）')
doc.add_paragraph()

# 二、教学流程与时间分配
add_heading(doc, '二、教学流程与时间分配', font_size=14)
table = doc.add_table(rows=7, cols=3)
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
    ('导入', '5', '用自我介绍引出 be 动词（I am... / You are...），建立轻松氛围'),
    ('新知讲解', '20', 'am/is/are 的定义、使用场景、口诀记忆法（我-I-用am，他她它-he/she/it-用is，其余用are）'),
    ('例题演示', '20', '3道典型例题（选词填空、判断正误、选择题），逐步引导，鼓励式点评'),
    ('互动练习', '25', '听说结合：学生跟读、对话练习、情景表演（互相介绍自己和家人）'),
    ('总结回顾', '15', '思维导图梳理、必背口诀回顾、知识小测验游戏'),
    ('课后作业', '5', '基础巩固+能力提升练习，告知家长配合要点'),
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
    ('知识点1：be 动词概述', 'be 动词是连系动词，用来连接主语和表语，表示"是"的意思。在一般现在时中，be 动词有三种形式：am、is、are。', '可以理解为中文的"是"，但有时不翻译出来。如 I am happy 意思是"我很开心"，不一定翻译为"我是开心的"。', '选择题：选出正确的 be 动词；填空题：He _____ a teacher.', '易错：把 be 动词当成普通动词使用，或在 be 动词后直接加动词原形。'),
    ('知识点2：am 的用法', 'am 只与主语 I 搭配使用，是"独占"的形式。I am 可以缩写为 I\'m。', '记忆口诀：独生子女（I）独享一个词（am），就像家里就你一个孩子，所有好东西都是你的。', '填空题：I _____ a student.（答案：am）改写：I am a teacher. → I\'m a teacher.', '易错：学生容易把 am 写成 is 或 are，如错误写成 I is a student 或 I are a student。'),
    ('知识点3：is 的用法', 'is 与单数名词、单数代词搭配使用。具体包括：he（他）、she（她）、it（它）以及一切单数名词。is 可以缩写为 \'s（如 he is = he\'s）。', '记忆口诀：他（he）她（she）它（it）这三个"单飞"的用 is，就像三个人各自独立，用 is 连起来。', '填空题：She _____ tall. / He _____ a doctor. / The cat _____ on the desk.', '易错：与 are 混淆，尤其在以 s 结尾的复数名词后误用 is（如 This is books 错，应为 These are books）。'),
    ('知识点4：are 的用法', 'are 与复数名词、复数代词搭配使用。具体包括：we（我们）、you（你/你们）、they（他们/她们/它们）以及一切复数名词。are 可以缩写为 \'re（如 we are = we\'re）。', '记忆口诀：we（我们）、you（你们）、they（他们）这些"团队"用 are，you 不管指一个人还是很多人永远用 are。', '填空题：They _____ students. / We _____ in China. / You _____ my friend.', '易错：与 is 混淆，尤其在以 s 结尾的名词后误用 is（如 Those books is mine 错，应为 Those books are mine）。'),
    ('知识点5：be 动词的缩略形式', '肯定式缩略：I am = I\'m / he is = he\'s / she is = she\'s / it is = it\'s / we are = we\'re / you are = you\'re / they are = they\'re；否定式缩略：is not = isn\'t / are not = aren\'t / am not 没有缩略形式。', '口语中常用缩略形式，但正式写作时两种都可以用。注意：am not 通常不缩写（没有 I amn\'t 这种写法）。', '改写句子：He is a teacher. → He\'s a teacher. / They are not students. → They aren\'t students.', '易错：缩写形式混用，如写成 he\'re 或 they\'s；或在不该用缩写的场合过度使用。'),
    ('知识点6：be 动词的否定句', '在 be 动词后面加 not 构成否定句。结构：主语 + be 动词 + not + 表语。', '例子：I am not tired. = I\'m not tired.（我不累）/ He is not here. = He isn\'t here.（他不在这里）/ They are not students. = They aren\'t students.（他们不是学生）', '改写句子：She is a doctor.（否定句）→ She is not a doctor. 或 She isn\'t a doctor.', '易错：在 be 动词前加 do not，如错误写成 She do not like...（这是普通动词的否定方式，be 动词不用 do）'),
    ('知识点7：be 动词的一般疑问句', '把 be 动词移到句首，句末加问号。结构：Be 动词 + 主语 + 表语？回答用 Yes/No。', '例子：Are you a student?（你是学生吗？）Yes, I am. / No, I am not.（或 No, I\'m not.） Is he at home?（他在家吗？）Yes, he is. / No, he isn\'t.', '改写句子：They are in China.（一般疑问句）→ Are they in China?', '易错：be 动词位置放错，如 Are they a student?（复数主语用 are 正确，但问是否是一个学生应该说 Is each of them a student? 或 Are they students?）；还有学生忘记把 be 动词提前。'),
    ('知识点8：be 动词的特殊疑问句', '特殊疑问词 + be 动词 + 主语 + 表语？常见疑问词：What（什么）、Where（哪里）、Who（谁）、How（怎么样）。', '例子：What is your name?（你叫什么名字？）Where are they from?（他们来自哪里？）Who is the teacher?（谁是老师？）How are you?（你好吗？）', '改写句子：Your name is Tom.（用 What 提问）→ What is your name?', '易错：疑问词位置错误，如 What is? your name?（错，正解是 What is your name?）；或 be 动词与主语顺序搞混。'),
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
    ('例题1（基础题）', '选词填空：I _____ a boy. He _____ in the classroom.', '考点：am/is/are 的正确选用。', '解题步骤：\n1. 判断主语：第一个空的主语是 I（我），I 永远与 am 搭配；第二个空的主语是 He（他），是第三人称单数，与 is 搭配\n2. 填入对应形式\n答案：I am a boy. He is in the classroom.', '告诉学生口诀：I 用 am，he/she/it 用 is，其余都用 are。看到主语先判断是"我、单数还是复数"，再选对应的 be 动词。浩南加油，你行的！', '变式：She _____ tall. They _____ students.（答案：is / are）'),
    ('例题2（基础题）', '改写句子：The book is on the desk.（改为否定句和一般疑问句）', '考点：be 动词否定句和疑问句的构成。', '解题步骤：\n1. 原句：The book is on the desk.\n2. 改否定句：在 be 动词后加 not → The book is not on the desk. 或 The book isn\'t on the desk.\n3. 改一般疑问句：把 be 动词 is 移到句首 → Is the book on the desk?\n答案：否定句：The book is not on the desk. 一般疑问句：Is the book on the desk?', '提醒浩南：否定句就是"不是"，疑问句就是"是不是"，只要记住 be 动词的位置变化就 OK了！', '变式：He is at home now. → 否定句：_____ 一般疑问句：_____'),
    ('例题3（提高题）', '判断正误并改正：They is students.', '考点：主谓一致，be 动词与主语的搭配。', '解题步骤：\n1. 分析主语：They 是复数代词，指"他们"\n2. 判断 be 动词：复数主语应该用 are��不是 is\n3. 改正错误\n答案：错误。改正：They are students.', '告诉浩南：有时候主语看起来像单数（以 s 结尾），但其实是指很多东西，就要用 are。判断方法不是看有没有 s，而是看说的是"一个"还是"多个"。', '判断正误：I are a boy. → _____  改正：_____（答案：错误，I am a boy.）'),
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
add_normal_para(doc, '【基础题】请用 be 动词的适当形式填空：')
exercises = [
    '1. I _____ a boy.',
    '2. She _____ tall.',
    '3. They _____ students.',
    '4. We _____ in China.',
    '5. He _____ a teacher.',
]
for ex in exercises:
    add_bullet_para(doc, ex)
add_normal_para(doc, '【提高题】按要求改写句子：')
exercises2 = [
    '6. I am happy.（改为否定句）',
    '7. They are in the classroom.（改为一般疑问句）',
    '8. She is a doctor.（用 What 提问）',
]
for ex in exercises2:
    add_bullet_para(doc, ex)
doc.add_paragraph()
add_normal_para(doc, '【参考答案与简析】')
answers = [
    '1. am — I 永远与 am 搭配',
    '2. is — She 是第三人称单数，用 is',
    '3. are — They 是复数代词，用 are',
    '4. are — We 是复数代词，用 are',
    '5. is — He 是第三人称单数，用 is',
    '6. I am not happy. / I\'m not happy.',
    '7. Are they in the classroom?',
    '8. What is she?',
]
for ans in answers:
    add_bullet_para(doc, ans)
doc.add_paragraph()

# 六、课后作业
add_heading(doc, '六、课后作业', font_size=14)
add_normal_para(doc, '【基础巩固】（预计用时15分钟）')
add_bullet_para(doc, '1. 用 be 动词填空：I _____ happy. She _____ tall. They _____ students. We _____ in China.')
add_bullet_para(doc, '2. 改写句子（否定句）：He is at school. → _____')
add_bullet_para(doc, '3. 改写句子（一般疑问句）：We are in the classroom. → _____')
add_bullet_para(doc, '4. 翻译句子：我是学生，你是我的老师。→ _____')
add_normal_para(doc, '【能力提升】（预计用时20分钟）')
add_bullet_para(doc, '1. 用 be 动词的适当形式填空：There _____ a book and two pens on the desk.（提示：there be 句型遵循就近原则）')
add_bullet_para(doc, '2. 写作练习：用 am/is/are 写一段话，介绍自己和家人（至少5句话）。')
add_bullet_para(doc, '3. 思考题：如果你班上来了一位新同学，你如何用英语问他/她名字和来自哪里？')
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
    'be 动词包括 am、is、are，表示"是"的意思',
    'I 用 am，he/she/it 用 is，其余用 are',
    '否定句：be 动词后加 not（is not = isn\'t / are not = aren\'t）',
    '一般疑问句：把 be 动词提到句首（Are you...? / Is he...?）',
    '缩略形式：I\'m、he\'s、she\'s、we\'re、you\'re、they\'re',
    'be 动词后不能直接跟动词原形（如 I am dance 错）',
    'you 不管指一个人还是多个人，永远用 are',
]
for s in summary:
    add_bullet_para(doc, s)
add_normal_para(doc, '【必问的3个关键问题】')
questions = [
    '问题1：I 后面用 am，he 后面用什么？为什么？',
    '问题2：如何把一个 be 动词句子改成否定句？请举例说明。',
    '问题3：There is 和 There are 有什么区别？什么时候用哪个？',
]
for q in questions:
    add_bullet_para(doc, q)
add_normal_para(doc, '【易错点速查】')
errors = [
    '错：I is a student. → 正：I am a student.',
    '错：He are tall. → 正：He is tall.',
    '错：They is students. → 正：They are students.',
    '错：I am dance. → 正：I dance. 或 I am dancing.',
    '错：She not is a teacher. → 正：She is not a teacher.',
]
for e in errors:
    add_bullet_para(doc, e)
add_normal_para(doc, '【课后家长沟通要点】')
parent_tips = [
    '学情简报：今天学习了 be 动词（am/is/are）的用法，这是英语语法的基础重点。郑浩南同学课堂表现积极，对听说练习比较感兴趣，但对 be 动词与主语的搭配还需要多练习。',
    '家庭配合建议：建议家长每天让孩子用 be 动词练习自我介绍或描述家人，5-10分钟即可，形成语感。可以让孩子口头介绍家庭成员，家长帮忙纠正。',
    '下次课预告：下一节课将继续学习 be 动词的过去式（was/were），为一般过去时学习打基础。',
]
for tip in parent_tips:
    add_bullet_para(doc, tip)

# 页脚
footer = section.footer
footer_para = footer.paragraphs[0]
footer_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = footer_para.add_run('-1-')
set_run_font(run, '宋体', 10)

filename = os.path.join(folder_path, '郑浩南_be动词_教案.docx')
doc.save(filename)
print('教案已生成：' + filename)