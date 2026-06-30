# -*- coding: utf-8 -*-
"""
AI Lesson Plan Generator
两种运行模式：
1. Gitee.AI API 模式 - 调用 Gitee.AI 生成教案
2. 本地模式 - 由主 AI (Claude Code) 直接生成教案，本脚本只负责收集学生信息和生成文档
"""
import os
import sys
import json
import importlib.util
from datetime import datetime

# ===== 编码设置（Windows 终端乱码解决方案） =====
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        # 如果 reconfigure 不支持，尝试设置环境变量
        os.environ['PYTHONIOENCODING'] = 'utf-8'


def safe_json_write(filepath: str, data: dict, encoding: str = 'utf-8') -> None:
    """
    安全写入 JSON 文件，确保中文引号等特殊字符正确转义

    Args:
        filepath: 文件路径
        data: 要写入的数据（字典）
        encoding: 文件编码，默认 utf-8
    """
    os.makedirs(os.path.dirname(filepath) if os.path.dirname(filepath) else '.', exist_ok=True)
    with open(filepath, 'w', encoding=encoding) as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.flush()


def normalize_path_display(path: str) -> str:
    """
    规范化路径显示，解决 Windows 控制台中文路径乱码问题

    Args:
        path: 原路径

    Returns:
        str: 规范化后的路径（用于显示）
    """
    if not path:
        return ""
    try:
        # Windows 控制台默认 GBK 编码
        return path.encode('utf-8').decode('gbk')
    except Exception:
        return path


def import_tutoring_prep():
    """Dynamically import app.py (filename contains hyphen, cannot use direct import)"""
    module_path = os.path.join(os.path.dirname(__file__), "app.py")
    spec = importlib.util.spec_from_file_location("tutoring_prep", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

tutoring_prep = import_tutoring_prep()

from model_service import GiteeAIModelService, get_call_stats
from local_model_service import LocalModelService

# 导入数学符号规范化工具
from math_normalizer import normalize_plan_content

# 导入数学符号书面化工具用于配图需求提取
try:
    from math_normalizer import latex_to_unicode
except ImportError:
    def latex_to_unicode(text): return text

# 导入 PPT 生成器
try:
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "ppt_generator"))
    from ppt_generator import create_teaching_ppt
    PPT_GENERATOR_AVAILABLE = True
except Exception:
    PPT_GENERATOR_AVAILABLE = False


def extract_image_requirements(plan_content: dict, student_info: dict) -> dict:
    """
    从教案内容中提取需要配图的知识点和例题

    Args:
        plan_content: 教案内容字典
        student_info: 学生信息字典

    Returns:
        dict: 包含提取的配图需求
    """
    image_requirements = {
        "student_info": {
            "name": student_info.get("name", ""),
            "subject": student_info.get("subject", ""),
            "grade": student_info.get("grade", ""),
            "topic": student_info.get("topic", ""),
        },
        "knowledge_points_needing_images": [],
        "examples_needing_images": [],
        "total_kp_with_image": 0,
        "total_ex_with_image": 0,
    }

    # 提取需要配图的知识点（只保留名称和描述）
    for i, kp in enumerate(plan_content.get('knowledge_points', [])):
        ill = kp.get('illustration', {})
        if ill.get('need_image', False):
            image_req = {
                "index": i + 1,
                "name": latex_to_unicode(kp.get('名称', '')),
                "description": ill.get('description', ''),
            }
            image_requirements["knowledge_points_needing_images"].append(image_req)

    # 提取需要配图的例题（只保留题目和描述）
    for i, ex in enumerate(plan_content.get('examples', [])):
        ill = ex.get('illustration', {})
        if ill.get('need_image', False):
            image_req = {
                "index": i + 1,
                "question": latex_to_unicode(ex.get('题', '')),
                "description": ill.get('description', ''),
            }
            image_requirements["examples_needing_images"].append(image_req)

    image_requirements["total_kp_with_image"] = len(image_requirements["knowledge_points_needing_images"])
    image_requirements["total_ex_with_image"] = len(image_requirements["examples_needing_images"])

    return image_requirements


def save_image_requirements(image_requirements: dict, output_dir: str = None) -> str:
    """
    将配图需求保存到教案文件夹的 JSON 文件中

    Args:
        image_requirements: 配图需求字典
        output_dir: 输出目录

    Returns:
        str: 保存的文件路径
    """
    if output_dir is None:
        # generate_with_ai.py 在 tutoring_prep/scripts/ 下，需要向上2层到项目根目录
        output_dir = os.path.abspath(os.path.join(
            os.path.dirname(__file__), '..', '..', '教案'
        ))

    student_info = image_requirements["student_info"]
    student_name = student_info['name']
    topic = student_info['topic']

    os.makedirs(output_dir, exist_ok=True)

    # 构建新的格式化输出
    output_data = {
        "student_info": student_info,
        "配图需求": []
    }

    # 添加知识点配图需求
    for kp in image_requirements.get("knowledge_points_needing_images", []):
        output_data["配图需求"].append({
            "类型": "知识点配图",
            "名称": kp["name"],
            "配图描述": kp["description"]
        })

    # 添加例题配图需求
    for ex in image_requirements.get("examples_needing_images", []):
        output_data["配图需求"].append({
            "类型": "例题配图",
            "题目": ex["question"],
            "配图描述": ex["description"]
        })

    output_data["总计"] = {
        "知识点配图": len(image_requirements.get("knowledge_points_needing_images", [])),
        "例题配图": len(image_requirements.get("examples_needing_images", []))
    }

    filename = os.path.join(output_dir, f"{student_name}_{topic}_配图需求.json")
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)

    return filename


def generate_teaching_plan_with_ai(
    api_key: str,
    student_info: dict,
    model: str = "MiniMax-M2.7",
    output_dir: str = None,
    generate_ppt: bool = True
) -> dict:
    """
    Generate lesson plan using AI and save as Word document and PPT

    Args:
        api_key: Gitee.AI API key
        student_info: Student info dict
        model: Model name to use
        output_dir: Output directory
        generate_ppt: Whether to generate PPT (default True)

    Returns:
        dict: Result containing generation status
    """
    service = GiteeAIModelService(api_key=api_key, model=model)

    print(f"[{datetime.now().strftime('%H:%M:%S')}] Calling Gitee.AI model {model}...")
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Student: {student_info['name']} | {student_info['subject']} | {student_info['topic']}")

    result = service.generate_teaching_plan(student_info)

    if not result["success"]:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Generation failed: {result['error']}")
        return {
            "success": False,
            "error": result["error"],
            "student_info": student_info,
            "plan_content": None,
            "word_file": None,
            "ppt_file": None
        }

    plan_content = result["plan_content"]

    print(f"[{datetime.now().strftime('%H:%M:%S')}] Content generated successfully")
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Latency: {result['latency_ms']}ms | Tokens: {result['total_tokens']}")

    # ===== Step A: 数学符号书面化 =====
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Normalizing math notation...")
    try:
        plan_content = normalize_plan_content(plan_content)
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Math notation normalization complete")
    except Exception as e:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Math normalization warning: {e}")

    # ===== Step B: 提取配图需求并保存 =====
    image_requirements = extract_image_requirements(plan_content, student_info)
    kp_count = image_requirements["total_kp_with_image"]
    ex_count = image_requirements["total_ex_with_image"]
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Image requirements: {kp_count} knowledge points, {ex_count} examples need images")

    if kp_count > 0 or ex_count > 0:
        image_req_file = save_image_requirements(image_requirements, output_dir)
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Image requirements saved: {image_req_file}")

    # ===== Step C: 生成 Word 文档 =====
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Generating Word document...")

    image_map = {}
    try:
        word_file = tutoring_prep.create_teaching_plan(student_info, plan_content, output_dir, image_map)
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Word saved: {word_file}")
    except Exception as e:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Word generation failed: {str(e)}")
        return {
            "success": False,
            "error": f"Word generation failed: {str(e)}",
            "student_info": student_info,
            "plan_content": plan_content,
            "word_file": None,
            "ppt_file": None,
            "performance": {
                "latency_ms": result["latency_ms"],
                "total_tokens": result["total_tokens"],
                "model": model
            }
        }

    # ===== Step D: 生成 PPT =====
    ppt_file = None
    if generate_ppt and PPT_GENERATOR_AVAILABLE:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Generating PPT...")
        try:
            ppt_file = create_teaching_ppt(student_info, plan_content, output_path=None, api_key=api_key, image_map=image_map)
            print(f"[{datetime.now().strftime('%H:%M:%S')}] PPT saved: {ppt_file}")
        except Exception as e:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] PPT generation failed: {str(e)}")

    return {
        "success": True,
        "student_info": student_info,
        "plan_content": plan_content,
        "word_file": word_file,
        "ppt_file": ppt_file,
        "performance": {
            "latency_ms": result["latency_ms"],
            "total_tokens": result["total_tokens"],
            "model": model
        }
    }


def save_generation_report(result: dict, report_path: str = None):
    """Save generation report to file"""
    if report_path is None:
        report_path = os.path.join(
            os.path.dirname(__file__),
            "generation_reports",
            f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )

    os.makedirs(os.path.dirname(report_path), exist_ok=True)

    report = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "success": result["success"],
        "student_info": result["student_info"],
        "word_file": result.get("word_file"),
        "ppt_file": result.get("ppt_file"),
        "performance": result.get("performance", {}),
    }

    if not result["success"]:
        report["error"] = result.get("error")

    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"Report saved: {report_path}")
    return report_path


def batch_generate(api_key: str, student_list: list, model: str = "MiniMax-M2.7"):
    """
    Batch generate lesson plans

    Args:
        api_key: Gitee.AI API key
        student_list: List of student info dicts
        model: Model name

    Returns:
        list: List of results
    """
    results = []
    for i, student_info in enumerate(student_list):
        print(f"\n{'='*50}")
        print(f"Generating {i+1}/{len(student_list)}")
        print(f"{'='*50}")

        result = generate_teaching_plan_with_ai(api_key, student_info, model)
        save_generation_report(result)
        results.append(result)

        if i < len(student_list) - 1:
            print("Waiting 2s for next...")
            import time
            time.sleep(2)

    print(f"\n{'='*50}")
    print("Batch generation complete")
    print(f"{'='*50}")
    successful = sum(1 for r in results if r["success"])
    failed = len(results) - successful
    print(f"Success: {successful} | Failed: {failed}")

    if successful > 0:
        total_tokens = sum(r.get("performance", {}).get("total_tokens", 0) for r in results if r["success"])
        total_latency = sum(r.get("performance", {}).get("latency_ms", 0) for r in results if r["success"])
        print(f"Total tokens: {total_tokens}")
        print(f"Total latency: {total_latency}ms | Avg: {total_latency/successful:.2f}ms")

    return results


def interactive_input_student_info():
    """
    交互式收集学生信息
    逐步引导，每次1-2个问题
    """
    print("\n" + "=" * 50)
    print("AI 教案生成器 - 学生信息录入")
    print("=" * 50)

    student_info = {}
    student_info["date"] = datetime.now().strftime("%Y-%m-%d")

    # 1. 学生姓名
    name = input("请输入学生姓名：").strip()
    while not name:
        print("姓名不能为空，请重新输入")
        name = input("请输入学生姓名：").strip()
    student_info["name"] = name

    # 2. 年级
    grade = input("请输入年级（如：高三、初二、七年级）：").strip()
    while not grade:
        print("年级不能为空，请重新输入")
        grade = input("请输入年级：").strip()
    student_info["grade"] = grade

    # 3. 科目
    subject = input("请输入科目（如：数学、英语、物理）：").strip()
    while not subject:
        print("科目不能为空，请重新输入")
        subject = input("请输入科目：").strip()
    student_info["subject"] = subject

    # 4. 教材版本（可选）
    textbook = input("请输入教材版本（如：人教版、北师大版，不输入则跳过）：").strip()
    student_info["textbook"] = textbook if textbook else ""

    # 5. 本次课题
    topic = input("请输入本次备课课题：").strip()
    while not topic:
        print("课题不能为空，请重新输入")
        topic = input("请输入本次备课课题：").strip()
    student_info["topic"] = topic

    # 6. 学校类型（可选）
    school_type = input("请输入学校类型（普通/重点/国际，不输入则默认普通）：").strip()
    student_info["school_type"] = school_type if school_type else "普通"

    # 7. 考试类型（可选）
    exam_type = input("请输入近期考试类型（单元测/期中/期末/中考/高考，不输入则无）：").strip()
    student_info["exam_type"] = exam_type if exam_type else "无"

    # 8. 薄弱点（可选）
    weak_points = input("请输入学生主要薄弱点（不输入则跳过）：").strip()
    student_info["weak_points"] = weak_points if weak_points else ""

    # 9. 学习风格（可选）
    learning_style = input("请输入学习风格（视觉型/听觉型/动手型，不输入则默认视觉型）：").strip()
    student_info["learning_style"] = learning_style if learning_style else "视觉型"

    # 10. 教学风格（可选）
    teaching_style = input("请输入教学风格倾向（幽默型/严谨型/鼓励型，不输入则默认鼓励型）：").strip()
    student_info["teaching_style"] = teaching_style if teaching_style else "鼓励型"

    # 11. 课时长（可选）
    duration_input = input("请输入课时长（分钟，默认60分钟，不输入则默认60）：").strip()
    try:
        student_info["duration"] = int(duration_input) if duration_input else 60
    except ValueError:
        student_info["duration"] = 60

    # 保存学生信息到 memory/students.json
    _save_student_info(student_info)

    return student_info


def _save_student_info(student_info: dict) -> bool:
    """
    将学生信息保存到 memory/students.json
    """
    memory_dir = os.path.join(os.path.dirname(__file__), "memory")
    os.makedirs(memory_dir, exist_ok=True)
    students_file = os.path.join(memory_dir, "students.json")

    data = {"_metadata": {"description": "学生信息记忆索引", "version": "1.0"}, "students": {}}
    if os.path.exists(students_file):
        try:
            with open(students_file, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (json.JSONDecodeError, IOError):
            pass

    student_name = student_info.get("name", "未知学生")
    if "students" not in data:
        data["students"] = {}

    data["students"][student_name] = {
        "name": student_info.get("name", ""),
        "grade": student_info.get("grade", ""),
        "subject": student_info.get("subject", ""),
        "textbook": student_info.get("textbook", ""),
        "topic": student_info.get("topic", ""),
        "school_type": student_info.get("school_type", ""),
        "exam_type": student_info.get("exam_type", ""),
        "weak_points": student_info.get("weak_points", ""),
        "learning_style": student_info.get("learning_style", ""),
        "teaching_style": student_info.get("teaching_style", ""),
        "duration": student_info.get("duration", 60),
        "last_updated": datetime.now().strftime("%Y-%m-%d")
    }
    data["_metadata"]["last_updated"] = datetime.now().strftime("%Y-%m-%d")

    try:
        with open(students_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"[信息存储] 学生信息已保存到 memory/students.json")
        return True
    except IOError as e:
        print(f"[信息存储] 保存失败: {e}")
        return False


def parse_cli_args():
    """
    解析命令行参数
    支持格式：python generate_with_ai.py --name 小明 --grade 高三 --subject 数学 --topic 椭圆
    """
    import argparse
    parser = argparse.ArgumentParser(description="AI 教案生成器")
    parser.add_argument("--name", "-n", help="学生姓名")
    parser.add_argument("--grade", "-g", help="年级")
    parser.add_argument("--subject", "-s", help="科目")
    parser.add_argument("--topic", "-t", help="本次备课课题")
    parser.add_argument("--textbook", help="教材版本（可选）")
    parser.add_argument("--school-type", help="学校类型（可选）")
    parser.add_argument("--exam-type", help="考试类型（可选）")
    parser.add_argument("--weak-points", help="主要薄弱点（可选）")
    parser.add_argument("--learning-style", help="学习风格（可选）")
    parser.add_argument("--teaching-style", help="教学风格（可选）")
    parser.add_argument("--duration", "-d", type=int, help="课时长（分钟，默认60）")

    args = parser.parse_args()

    # 检查是否提供了必要的命令行参数
    if args.name and args.grade and args.subject and args.topic:
        student_info = {
            "name": args.name,
            "grade": args.grade,
            "subject": args.subject,
            "topic": args.topic,
            "date": datetime.now().strftime("%Y-%m-%d"),
        }
        if args.textbook:
            student_info["textbook"] = args.textbook
        if args.school_type:
            student_info["school_type"] = args.school_type
        if args.exam_type:
            student_info["exam_type"] = args.exam_type
        if args.weak_points:
            student_info["weak_points"] = args.weak_points
        if args.learning_style:
            student_info["learning_style"] = args.learning_style
        if args.teaching_style:
            student_info["teaching_style"] = args.teaching_style
        if args.duration:
            student_info["duration"] = args.duration
        _save_student_info(student_info)
        return student_info, "cli"
    return None, None


def setup_api_mode():
    """
    检查并选择 API 运行模式：
    1. gitee - 使用 Gitee.AI API
    2. local - 本地模式，由主 AI 直接生成
    """
    from dotenv import load_dotenv
    import os

    # 尝试从环境变量和 .env 加载
    load_dotenv()
    api_key = os.getenv("GITEE_AI_API_KEY")

    if api_key:
        return "gitee", api_key

    # 无 API Key，交互式选择
    print("\n" + "=" * 50)
    print("选择教案生成模式")
    print("=" * 50)
    print("1. 使用 Gitee.AI API 生成教案（需要 API Key）")
    print("2. 由主 AI 直接生成教案（无需 API Key）")
    print("3. 退出")
    choice = input("\n请选择 (1/2/3): ").strip()

    if choice == "1":
        api_key = input("请输入 Gitee.AI API Key: ").strip()
        while not api_key:
            print("API Key 不能为空")
            api_key = input("请输入 Gitee.AI API Key: ").strip()
        # 保存到 .env
        _save_to_env("GITEE_AI_API_KEY", api_key)
        return "gitee", api_key

    elif choice == "2":
        return "local", None

    else:
        print("已退出")
        exit(0)


def _save_to_env(key: str, value: str):
    """保存配置到 .env 文件"""
    env_path = os.path.join(os.path.dirname(__file__), "..", "..", ".env")
    env_path = os.path.abspath(env_path)

    existing = {}
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if "=" in line and not line.startswith("#"):
                    k, v = line.split("=", 1)
                    existing[k.strip()] = v.strip()

    existing[key] = value

    with open(env_path, "w", encoding="utf-8") as f:
        for k, v in existing.items():
            f.write(f"{k}={v}\n")

    print(f"已保存 {key} 到 .env 文件")


def export_student_info_for_local_mode(student_info: dict) -> str:
    """
    本地模式下导出学生信息到文件，供主 AI 读取生成教案
    返回导出的文件路径
    """
    output_dir = os.path.abspath(os.path.join(
        os.path.dirname(__file__), "..", "..", "教案"
    ))
    os.makedirs(output_dir, exist_ok=True)

    filename = os.path.join(output_dir, f"{student_info['name']}_{student_info['topic']}_学生信息.json")
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(student_info, f, ensure_ascii=False, indent=2)

    return filename


if __name__ == "__main__":
    # 选择运行模式
    mode, api_key = setup_api_mode()

    # 解析命令行参数获取学生信息
    student_info, input_mode = parse_cli_args()

    # 如果没有命令行参数，交互式输入
    if not student_info:
        student_info = interactive_input_student_info()
        input_mode = "interactive"

    print("\n" + "=" * 50)
    print("开始生成教案")
    print("=" * 50)
    print(f"学生：{student_info['name']} | {student_info['grade']} | {student_info['subject']}")
    print(f"课题：{student_info['topic']}")
    print(f"课时：{student_info.get('duration', 60)}分钟")
    print("=" * 50)

    if mode == "local":
        # 本地模式：使用 LocalModelService，由主 AI 生成教案
        print("\n[本地模式] 正在等待主 AI 生成教案...")
        local_service = LocalModelService()
        result = local_service.generate_teaching_plan(student_info)

        if not result["success"]:
            print(f"\n[本地模式] 教案生成失败: {result['error']}")
            exit(1)

        # 教案生成成功，继续生成文档
        plan_content = result["plan_content"]
        print(f"\n[本地模式] 教案生成成功，正在生成文档...")

        # 数学符号规范化
        try:
            plan_content = normalize_plan_content(plan_content)
        except Exception as e:
            print(f"[警告] 数学符号规范化失败: {e}")

        # 提取配图需求
        image_requirements = extract_image_requirements(plan_content, student_info)
        kp_count = image_requirements["total_kp_with_image"]
        ex_count = image_requirements["total_ex_with_image"]
        print(f"[本地模式] 配图需求: {kp_count} 个知识点配图, {ex_count} 个例题配图")

        if kp_count > 0 or ex_count > 0:
            save_image_requirements(image_requirements)

        # 生成 Word 文档
        print("正在生成 Word 文档...")
        try:
            word_file = tutoring_prep.create_teaching_plan(
                student_info, plan_content, output_dir=None, image_map={}
            )
            print(f"Word 文档已生成: {word_file}")
        except Exception as e:
            print(f"Word 文档生成失败: {e}")
            word_file = None

        # 生成 PPT
        ppt_file = None
        if PPT_GENERATOR_AVAILABLE:
            print("正在生成 PPT 演示文稿...")
            try:
                ppt_file = create_teaching_ppt(
                    student_info, plan_content, output_path=None, api_key=None, image_map={}
                )
                print(f"PPT 演示文稿已生成: {ppt_file}")
            except Exception as e:
                print(f"PPT 生成失败: {e}")

        # 保存生成报告
        generation_result = {
            "success": True,
            "student_info": student_info,
            "plan_content": plan_content,
            "word_file": word_file,
            "ppt_file": ppt_file,
            "performance": {
                "latency_ms": result.get("latency_ms", 0),
                "total_tokens": result.get("total_tokens", 0),
                "model": "local"
            }
        }
        save_generation_report(generation_result)

        print("\n" + "=" * 50)
        print("Generation SUCCESS!")
        print(f"Word file: {word_file}")
        print(f"PPT file: {ppt_file}")
        exit(0)
    else:
        # Gitee.AI API 模式
        result = generate_teaching_plan_with_ai(api_key, student_info, model="MiniMax-M2.7")

        if result["success"]:
            print("\n" + "=" * 50)
            print("Generation SUCCESS!")
            print(f"Word file: {result['word_file']}")
            print(f"PPT file: {result['ppt_file']}")
            print(f"Latency: {result['performance']['latency_ms']}ms, Tokens: {result['performance']['total_tokens']}")
            save_generation_report(result)
        else:
            print(f"\nGeneration FAILED: {result.get('error')}")

        print("\nCall Statistics:")
        stats = get_call_stats()
        print(f"Total calls: {stats['total_calls']}")
        print(f"Success: {stats['successful_calls']} | Failed: {stats['failed_calls']}")
        if stats['avg_latency_ms']:
            print(f"Avg latency: {stats['avg_latency_ms']}ms")
        print(f"Total tokens: {stats['total_tokens']}")