# -*- coding: utf-8 -*-
"""
本地模式运行封装脚本
解决 -c 命令中的 __file__ 未定义、importlib 未导入等问题
在脚本开头统一设置 UTF-8 编码
"""
import sys
import os
import json
import importlib.util
from datetime import datetime

from utils import (
    setup_windows_encoding, get_scripts_dir, get_output_dir,
    safe_json_write, safe_json_read, normalize_path_display,
)
from memory_manager import update_learning_plan_chapter

# ===== 编码设置 =====
setup_windows_encoding()

# ===== 路径常量 =====
SCRIPT_DIR = get_scripts_dir()
PROJECT_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))
OUTPUT_DIR = get_output_dir()

# 确保路径已添加到 sys.path
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
ppt_generator_dir = os.path.join(SCRIPT_DIR, "ppt_generator")
if ppt_generator_dir not in sys.path:
    sys.path.insert(0, ppt_generator_dir)


def run_local_generation(student_info: dict, plan_content: dict = None) -> dict:
    """
    运行本地模式文档生成

    Args:
        student_info: 学生信息字典
        plan_content: 教案内容字典（如果为 None，则调用本地模型服务）

    Returns:
        dict: 包含生成结果的字典
    """
    student_name = student_info.get('name', '未知学生')
    topic = student_info.get('topic', '未知课题')

    print(f"\n[本地模式] 开始生成文档...")
    print(f"[本地模式] 学生: {student_name} | 课题: {topic}")

    # 如果没有教案内容，从本地模型服务获取
    if plan_content is None:
        from local_model_service import LocalModelService
        local_service = LocalModelService()
        result = local_service.generate_teaching_plan(student_info)

        if not result["success"]:
            print(f"[本地模式] 教案生成失败: {result.get('error')}")
            return {
                "success": False,
                "error": result.get('error'),
                "student_info": student_info,
                "plan_content": None,
                "word_file": None,
                "ppt_file": None
            }

        plan_content = result["plan_content"]
        print(f"[本地模式] 教案内容已获取")

    # 数学符号规范化
    from math_normalizer import normalize_plan_content
    try:
        plan_content = normalize_plan_content(plan_content)
        print(f"[本地模式] 数学符号规范化完成")
    except Exception as e:
        print(f"[本地模式] 数学符号规范化警告: {e}")

    # 补全缺失的配图规格字段（修复本地模式 AI 生成时漏掉 illustration 的问题）
    from generate_with_ai import ensure_illustration_fields, extract_image_requirements, save_image_requirements
    try:
        plan_content = ensure_illustration_fields(plan_content, student_info)
        print(f"[本地模式] 配图规格字段已补全")
    except Exception as e:
        print(f"[本地模式] 配图规格补全警告: {e}")

    # 提取配图需求
    image_requirements = extract_image_requirements(plan_content, student_info)
    kp_count = image_requirements["total_kp_with_image"]
    ex_count = image_requirements["total_ex_with_image"]
    print(f"[本地模式] 配图需求: {kp_count} 个知识点配图, {ex_count} 个例题配图")

    if kp_count > 0 or ex_count > 0:
        save_image_requirements(image_requirements, OUTPUT_DIR)
        print(f"[本地模式] 配图需求已保存")

    # 动态导入 app.py
    app_module_path = os.path.join(SCRIPT_DIR, "app.py")
    spec = importlib.util.spec_from_file_location("tutoring_prep_app", app_module_path)
    tutoring_prep_app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tutoring_prep_app)

    # 生成 Word 文档
    print("[本地模式] 正在生成 Word 文档...")
    try:
        word_file = tutoring_prep_app.create_teaching_plan(
            student_info, plan_content, OUTPUT_DIR, {}
        )
        # 规范化路径显示
        display_word = normalize_path_display(word_file)
        print(f"[本地模式] Word 文档已生成: {display_word}")
    except Exception as e:
        print(f"[本地模式] Word 文档生成失败: {e}")
        word_file = None

    # 生成 PPT
    ppt_file = None
    try:
        from ppt_generator import create_teaching_ppt
        print("[本地模式] 正在生成 PPT 演示文稿...")
        ppt_file = create_teaching_ppt(
            student_info, plan_content, output_path=None, image_map={}
        )
        display_ppt = normalize_path_display(ppt_file)
        print(f"[本地模式] PPT 演示文稿已生成: {display_ppt}")
    except Exception as e:
        print(f"[本地模式] PPT 演示文稿生成失败: {e}")

    return {
        "success": True,
        "student_info": student_info,
        "plan_content": plan_content,
        "word_file": word_file,
        "ppt_file": ppt_file,
        "performance": {
            "latency_ms": 0,
            "total_tokens": 0,
            "model": "local"
        }
    }


def update_learning_plan(student_name: str, chapter_id: int, status: str = "completed") -> bool:
    """
    更新学习计划中章节的状态（委托给 memory_manager）

    Args:
        student_name: 学生姓名
        chapter_id: 章节 ID
        status: 状态 (pending/in_progress/completed)

    Returns:
        bool: 更新是否成功
    """
    return update_learning_plan_chapter(student_name, chapter_id, status)


if __name__ == "__main__":
    # 测试代码
    print("=" * 50)
    print("本地模式运行封装脚本测试")
    print("=" * 50)

    # 测试 safe_json_write
    test_data = {
        "name": "测试学生",
        "topic": "椭圆的标准方程",
        "description": '这是一个测试，含有"中文引号"和\'英文引号\''
    }

    test_file = os.path.join(OUTPUT_DIR, "test_safe_write.json")
    print(f"\n测试 safe_json_write...")
    safe_json_write(test_file, test_data)
    print(f"写入成功: {test_file}")

    # 验证写入内容
    with open(test_file, 'r', encoding='utf-8') as f:
        content = f.read()
        print(f"文件内容片段: {content[:100]}...")

    # 删除测试文件
    os.remove(test_file)
    print("测试文件已清理")

    # 测试 normalize_path_display
    test_path = r"C:\Users\Administrator\Desktop\备课.skill\教案\示例学生_椭圆的标准方程_教案.docx"
    display_path = normalize_path_display(test_path)
    print(f"\n路径显示测试:")
    print(f"  原始: {test_path}")
    print(f"  显示: {display_path}")

    print("\n" + "=" * 50)
    print("测试完成")
    print("=" * 50)
