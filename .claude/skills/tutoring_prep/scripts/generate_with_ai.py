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

# 导入数学图片服务
GGB_AVAILABLE = False
try:
    from math_image_service import MathImageService
    GGB_AVAILABLE = True
except ImportError:
    pass

# 导入 PPT 生成器
try:
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "ppt_generator"))
    from ppt_generator import create_teaching_ppt
    PPT_GENERATOR_AVAILABLE = True
except Exception:
    PPT_GENERATOR_AVAILABLE = False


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

    # ===== Step B: GeoGebra 配图生成 =====
    image_map = {}
    is_math_science = student_info.get('subject', '') in ['数学', '物理', '化学', '生物', '地理']
    if is_math_science and GGB_AVAILABLE:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Generating GeoGebra illustrations...")
        try:
            output_dir_images = output_dir if output_dir else os.path.join(
                os.path.dirname(__file__), '..', '..', '..', '..', '教案'
            )
            image_service = MathImageService(api_key=api_key, output_dir=output_dir_images)
            image_map = image_service.generate_image_for_plan(plan_content, student_info, output_dir_images)
            if image_map:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] Generated {len(image_map)} illustrations")
            else:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] No illustrations needed")
        except Exception as e:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Illustration generation warning: {e}")
    else:
        if not is_math_science:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Subject '{student_info.get('subject', '')}' — skipping GeoGebra illustrations")
        if not GGB_AVAILABLE:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] GeoGebra not available — skipping illustrations")

    # ===== Step C: 生成 Word 文档 =====
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Generating Word document...")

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