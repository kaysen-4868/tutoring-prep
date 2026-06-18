# -*- coding: utf-8 -*-
"""
AI Lesson Plan Generator
Calls Gitee.AI minimax_2.7 model to generate lesson plans and app.py to create Word documents
"""
import os
import sys
import json
import importlib.util
from datetime import datetime


def import_tutoring_prep():
    """Dynamically import app.py (filename contains hyphen, cannot use direct import)"""
    module_path = os.path.join(os.path.dirname(__file__), "app.py")
    spec = importlib.util.spec_from_file_location("tutoring_prep", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

tutoring_prep = import_tutoring_prep()

from model_service import GiteeAIModelService, get_call_stats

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
        output_dir = os.path.abspath(os.path.join(
            os.path.dirname(__file__), '..', '..', '..', '..', '教案'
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


if __name__ == "__main__":
    student_info = {
        "name": "小明",
        "subject": "英语",
        "grade": "六年级",
        "topic": "定语从句",
        "textbook": "人教版",
        "school_type": "普通",
        "exam_type": "单元测",
        "weak_points": "关系代词选用规律",
        "duration": 60,
        "date": datetime.now().strftime("%Y-%m-%d"),
    }

    # 从环境变量加载 API Key
    from dotenv import load_dotenv
    import os
    load_dotenv()
    api_key = os.getenv("GITEE_AI_API_KEY")
    if not api_key:
        print("错误：请设置 GITEE_AI_API_KEY 环境变量，或在 .env 文件中配置")
        exit(1)
    print("AI Lesson Plan Generator Test")
    print("=" * 50)

    result = generate_teaching_plan_with_ai(api_key, student_info, model="MiniMax-M2.7")

    if result["success"]:
        print("\n" + "=" * 50)
        print("Generation SUCCESS!")
        print(f"Word file: {result['word_file']}")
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