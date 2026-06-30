# -*- coding: utf-8 -*-
"""
本地模式运行封装脚本
解决 -c 命令中的 __file__ 未定义、importlib 未导入等问题
在脚本开头统一设置 UTF-8 编码
"""
import sys
import os

# ===== 编码设置（必须放在最前面） =====
# 解决 Windows 终端 GBK 编码与 UTF-8 输出冲突
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        # 如果 reconfigure 不支持，尝试设置 PYTHONIOENCODING
        os.environ['PYTHONIOENCODING'] = 'utf-8'

# ===== 动态路径定义（基于脚本所在位置自动计算） =====
# 获取脚本所在目录的绝对路径
# local_run.py 位于 tutoring_prep/scripts/ 目录下
_SCRIPT_LOC = os.path.abspath(__file__) if '__file__' in dir() else None
SCRIPT_DIR = os.path.dirname(_SCRIPT_LOC) if _SCRIPT_LOC else os.getcwd()
# PROJECT_ROOT 是 tutoring_prep 的上级目录（即项目根目录）
# SCRIPT_DIR = tutoring_prep/scripts，需要上两级得到项目根目录
PROJECT_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))
OUTPUT_DIR = os.path.join(PROJECT_ROOT, "教案")

# 确保路径已添加到 sys.path
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
ppt_generator_dir = os.path.join(SCRIPT_DIR, "ppt_generator")
if ppt_generator_dir not in sys.path:
    sys.path.insert(0, ppt_generator_dir)


def safe_json_write(filepath: str, data: dict, encoding: str = 'utf-8') -> None:
    """
    安全写入 JSON 文件，确保中文引号等特殊字符正确转义

    Args:
        filepath: 文件路径
        data: 要写入的数据（字典）
        encoding: 文件编码，默认 utf-8
    """
    os.makedirs(os.path.dirname(filepath) if os.path.dirname(filepath) else OUTPUT_DIR, exist_ok=True)
    with open(filepath, 'w', encoding=encoding) as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.flush()


def safe_json_read(filepath: str, encoding: str = 'utf-8') -> dict:
    """
    安全读取 JSON 文件

    Args:
        filepath: 文件路径
        encoding: 文件编码，默认 utf-8

    Returns:
        dict: 解析后的数据
    """
    with open(filepath, 'r', encoding=encoding) as f:
        return json.load(f)


def normalize_path_display(path: str) -> str:
    """
    规范化路径显示，解决 Windows 控制台中文路径乱码问题

    Args:
        path: 原路径

    Returns:
        str: 规范化后的路径（用于显示）
    """
    try:
        # 尝试用 UTF-8 解码再编码为 GBK（Windows 控制台默认 GBK）
        return path.encode('utf-8').decode('gbk')
    except Exception:
        return path


def run_local_generation(student_info: dict, plan_content: dict = None) -> dict:
    """
    运行本地模式文档生成

    Args:
        student_info: 学生信息字典
        plan_content: 教案内容字典（如果为 None，则调用本地模型服务）

    Returns:
        dict: 包含生成结果的字典
    """
    import json
    import importlib.util
    from datetime import datetime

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

    # 提取配图需求
    from generate_with_ai import extract_image_requirements, save_image_requirements
    image_requirements = extract_image_requirements(plan_content, student_info)
    kp_count = image_requirements["total_kp_with_image"]
    ex_count = image_requirements["total_ex_with_image"]
    print(f"[本地模式] 配图需求: {kp_count} 个知识点配图, {ex_count} 个例题配图")

    if kp_count > 0 or ex_count > 0:
        save_image_requirements(image_requirements, OUTPUT_DIR)
        print(f"[本地模式] 配图需求已保存")

    # 动态导入 app.py（文件名含连字符，无法直接 import）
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
            student_info, plan_content, output_path=None, api_key=None, image_map={}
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
    更新学习计划中章节的状态

    Args:
        student_name: 学生姓名
        chapter_id: 章节 ID
        status: 状态 (pending/in_progress/completed)

    Returns:
        bool: 更新是否成功
    """
    import json
    from datetime import datetime

    plans_file = os.path.join(SCRIPT_DIR, "memory", "learning_plans.json")

    try:
        with open(plans_file, 'r', encoding='utf-8') as f:
            plans_data = json.load(f)

        if student_name in plans_data.get('plans', {}):
            chapters = plans_data['plans'][student_name].get('chapters', [])
            for chapter in chapters:
                if chapter['id'] == chapter_id:
                    chapter['status'] = status
                    if status == 'completed':
                        chapter['completed_at'] = datetime.now().strftime('%Y-%m-%d')
                    break

            plans_data['plans'][student_name]['last_updated'] = datetime.now().strftime('%Y-%m-%d')

            with open(plans_file, 'w', encoding='utf-8') as f:
                json.dump(plans_data, f, ensure_ascii=False, indent=2)

            return True
    except Exception as e:
        print(f"[本地模式] 更新学习计划失败: {e}")

    return False


if __name__ == "__main__":
    # 测试代码
    import json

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