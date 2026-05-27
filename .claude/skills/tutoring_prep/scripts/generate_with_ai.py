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


def generate_teaching_plan_with_ai(
    api_key: str,
    student_info: dict,
    model: str = "MiniMax-M2.7",
    output_dir: str = None
) -> dict:
    """
    Generate lesson plan using AI and save as Word document

    Args:
        api_key: Gitee.AI API key
        student_info: Student info dict
        model: Model name to use
        output_dir: Output directory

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
            "word_file": None
        }

    plan_content = result["plan_content"]

    print(f"[{datetime.now().strftime('%H:%M:%S')}] Content generated successfully")
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Latency: {result['latency_ms']}ms | Tokens: {result['total_tokens']}")

    print(f"[{datetime.now().strftime('%H:%M:%S')}] Generating Word document...")

    try:
        word_file = tutoring_prep.create_teaching_plan(student_info, plan_content, output_dir)
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Word saved: {word_file}")

        return {
            "success": True,
            "student_info": student_info,
            "plan_content": plan_content,
            "word_file": word_file,
            "performance": {
                "latency_ms": result["latency_ms"],
                "total_tokens": result["total_tokens"],
                "model": model
            }
        }

    except Exception as e:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Word generation failed: {str(e)}")
        return {
            "success": False,
            "error": f"Word generation failed: {str(e)}",
            "student_info": student_info,
            "plan_content": plan_content,
            "word_file": None,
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
        "grade": "六年���",
        "topic": "定语从句",
        "textbook": "人教版",
        "school_type": "普通",
        "exam_type": "单元测",
        "weak_points": "关系代词选用规律",
        "duration": 60,
        "date": datetime.now().strftime("%Y-%m-%d"),
    }

    # 从环境变量读取API密钥
    api_key = os.environ.get("GITEE_AI_API_KEY")
    if not api_key:
        print("错误：请设置环境变量 GITEE_AI_API_KEY")
        print("在Windows上运行: set GITEE_AI_API_KEY=你的密钥")
        print("在Linux/Mac上运行: export GITEE_AI_API_KEY=你的密钥")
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