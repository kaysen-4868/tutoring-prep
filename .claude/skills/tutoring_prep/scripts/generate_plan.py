# -*- coding: utf-8 -*-
"""生成小明动词不定式教案 - 优化版本"""
import sys
import os
import json
import time
from datetime import datetime

sys.path.insert(0, os.path.dirname(__file__))
from model_service import GiteeAIModelService
from app import create_teaching_plan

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

# 直接发起HTTP请求，使用更长的超时时间
import requests

api_key = "AMSIIEA0FFBSYM5OJNSY8FVM1GFVSTZIT3QNE917"
url = "https://ai.gitee.com/v1/chat/completions"

prompt = f"""你是一位专业的家教老师备课助手。请根据以下学生信息，生成一份详细的家教备课教案，直接输出JSON格式（不要任何markdown标记或思考过程）。

学生信息：
- 学生姓名：{student_info['name']}
- 科目：{student_info['subject']}
- 年级：{student_info['grade']}
- 课题：{student_info['topic']}
- 教材版本：{student_info.get('textbook', '人教版')}
- 考试类型：{student_info.get('exam_type', '单元测')}
- 薄弱点：{student_info.get('weak_points', '待补充')}
- 课时长：{student_info.get('duration', 60)}分钟
- 日期：{student_info.get('date', datetime.now().strftime('%Y-%m-%d'))}

JSON格式：
{{"teaching_objectives":{{"knowledge":["目标1","目标2"],"method":"方法目标"}},"key_points":"重点","difficult_points":"难点","common_mistakes":"误区","time_allocation":[{{"环节":"导入","时长":5,"要点":"..."}},{{"环节":"新知讲解","时长":20,"要点":"..."}},{{"环节":"例题演示","时长":15,"要点":"..."}},{{"环节":"互动练习","时长":15,"要点":"..."}},{{"环节":"总结回顾","时长":5,"要点":"..."}}],"knowledge_points":[{{"名称":"知识点","定义":"定义","解释":"通俗解释","考法":"常见考法","易错":"易错提示"}}],"examples":[{{"题":"题目","考点":"考点分析","解析":"完整解析","点拨":"点拨语","变式":"变式拓展"}}],"exercises":[{{"题":"题目","答案":"答案","解析":"简析"}}],"homework_basic":[{{"题":"题目","用时":3,"批改重点":"重点"}}],"homework_advanced":[{{"题":"题目","用时":5,"批改重点":"重点"}}],"knowledge_summary":["清单1","清单2"],"key_questions":["问题1","问题2","问题3"],"mistake_quick_ref":["易错1","易错2"],"parent_communication":"沟通要点"}}

要求：knowledge_points至少8个，examples至少3个，exercises 5-6个。"""

headers = {
    "Content-Type": "application/json",
    "Authorization": f"Bearer {api_key}"
}
payload = {
    "model": "MiniMax-M2.7",
    "messages": [{"role": "user", "content": prompt}],
    "temperature": 0.7,
    "max_tokens": 4096
}

print("正在调用 MiniMax 模型生成教案...（超时时间240秒）")
response = requests.post(url, headers=headers, json=payload, timeout=240)
response.raise_for_status()
result = response.json()

content = result["choices"][0]["message"]["content"]

# 保存原始响应
debug_path = os.path.join(os.path.dirname(__file__), "last_response.txt")
with open(debug_path, "w", encoding="utf-8") as f:
    f.write(content)
print(f"原始响应已保存到: {debug_path}")

# 清理think标签
if "<think>" in content:
    if "</think>" in content:
        content = content.split("</think>")[-1]
    else:
        content = content.split("<think>")[-1]

# 清理markdown代码块
if "```json" in content:
    content = content.split("```json")[1].split("```")[0]
elif "```" in content:
    parts = content.split("```")
    if len(parts) >= 3:
        content = parts[1]
        if parts[2]:
            content = parts[1]

content = content.strip()

# 尝试找到JSON对象
first_brace = content.find('{')
last_brace = content.rfind('}')
if first_brace != -1 and last_brace != -1:
    content = content[first_brace:last_brace+1]

print("正在解析JSON...")
try:
    plan_content = json.loads(content)
    print(f"教案生成成功！")
    print(f"知识点数: {len(plan_content.get('knowledge_points', []))}")
    print(f"例题数: {len(plan_content.get('examples', []))}")
    print(f"练习数: {len(plan_content.get('exercises', []))}")
except json.JSONDecodeError as e:
    print(f"JSON解析失败: {e}")
    print(f"内容片段: {content[:500]}")
    sys.exit(1)

filename = create_teaching_plan(student_info, plan_content)
print(f"\nWord 教案已保存至: {os.path.abspath(filename)}")
