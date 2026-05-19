# -*- coding: utf-8 -*-
"""临时脚本：生成小明动词不定式教案"""
import sys
import os
import json
from datetime import datetime
sys.path.insert(0, os.path.dirname(__file__))

from model_service import GiteeAIModelService
from app import create_teaching_plan

api_key = "AMSIIEA0FFBSYM5OJNSY8FVM1GFVSTZIT3QNE917"

student_info = {
    "name": "小明",
    "subject": "英语",
    "grade": "六年级",
    "topic": "动词不定式",
    "textbook": "人教版",
    "school_type": "普通",
    "exam_type": "单元测",
    "weak_points": "动词不定式结构不熟悉，与动名词用法混淆",
    "learning_style": "视觉型",
    "teaching_style": "鼓励型",
    "duration": 60,
    "date": "2026-05-19",
}

print("=" * 50)
print("调用 MiniMax 生成教案内容...")
print("=" * 50)

service = GiteeAIModelService(api_key=api_key, model="MiniMax-M2.7")
result = service.generate_teaching_plan(student_info)

if not result["success"]:
    print(f"生成失败: {result['error']}")
    sys.exit(1)

plan_content = result["plan_content"]
print(f"生成成功！延迟: {result['latency_ms']}ms, Token: {result['total_tokens']}")

print("\n" + "=" * 50)
print("生成 Word 文档...")
print("=" * 50)

word_file = create_teaching_plan(student_info, plan_content)
print(f"Word 文档已保存: {word_file}")
print(f"绝对路径: {os.path.abspath(word_file)}")
