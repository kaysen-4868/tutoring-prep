# 教案 PPT 生成器

基于 python-pptx 的教学 PPT 生成工具，用于将教案内容转换为 PowerPoint 演示文稿。

## 安装依赖

```bash
pip install python-pptx
```

## 目录结构

```
ppt_generator/
├── __init__.py              # 包初始化
├── ppt_generator.py         # 核心 PPT 生成模块
├── examples/
│   └── example_usage.py     # 使用示例
└── README.md                # 本文档
```

## 快速使用

```python
from ppt_generator import create_teaching_ppt

# 学生信息
student_info = {
    'name': '小明',
    'subject': '数学',
    'grade': '初一',
    'textbook': '人教版',
    'topic': '一元一次方程',
    'duration': 60,
    'date': '2026-05-23',
}

# 教案内容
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

# 生成 PPT（默认保存到 教案 文件夹）
output_path = create_teaching_ppt(student_info, plan_content)
print(f"PPT 已��成：{output_path}")

# 指定输出路径
# output_path = create_teaching_ppt(student_info, plan_content, output_path="D:/自定义路径/教案.pptx")
```

## API 参考

### `create_teaching_ppt(student_info, plan_content, output_path=None)`

生成教学 PPT。

**参数：**

| 参数名 | 类型 | 说明 |
|--------|------|------|
| `student_info` | dict | 学生信息，包含 name, subject, grade, textbook, topic, duration, date 等字段 |
| `plan_content` | dict | 教案内容，包含 teaching_objectives, key_points, time_allocation 等字段 |
| `output_path` | str | 输出路径（可选），默认保存到同目录下的 `教案` 文件夹 |

**返回：**
- `str`: 生成的 PPT 文件路径

## PPT 内容结构

| 页码 | 内容 |
|------|------|
| 1 | 封面（标题、学生信息） |
| 2 | 目录 |
| 3 | 教学目标 |
| 4 | 重难点与常见误区 |
| 5 | 教学流程与时间分配（表格） |
| 6-N | 知识讲解（每知识点一页） |
| N+1 | 例题精讲（每例题一页） |
| 最后 | 随堂练习、课后作业、总结 |