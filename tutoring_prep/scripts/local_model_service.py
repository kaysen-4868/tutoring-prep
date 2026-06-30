# -*- coding: utf-8 -*-
"""
本地模型服务封装
当没有 API Key 时，由主 AI（Claude Code）生成教案内容
通过文件进行通信：
- 写入请求文件：{学生姓名}_{课题}_local_request.json
- 读取响应文件：{学生姓名}_{课题}_local_response.json
"""
import os
import sys
import json
import time
from datetime import datetime
from typing import Optional

# ===== 编码设置（Windows 终端乱码解决方案） =====
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        os.environ['PYTHONIOENCODING'] = 'utf-8'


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
        return path.encode('utf-8').decode('gbk')
    except Exception:
        return path


class LocalModelService:
    """本地模型服务封装类 - 由主 AI 直接生成教案内容"""

    def __init__(self, model: str = "local"):
        self.model = model
        self.request_dir = os.path.join(
            os.path.dirname(__file__), "local_requests"
        )
        if not os.path.exists(self.request_dir):
            os.makedirs(self.request_dir)

    def _get_request_response_paths(self, student_info: dict) -> tuple:
        """获取请求和响应文件路径"""
        student_name = student_info.get('name', 'unknown')
        topic = student_info.get('topic', 'unknown')
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        basename = f"{student_name}_{topic}_{timestamp}"
        request_file = os.path.join(self.request_dir, f"{basename}_request.json")
        response_file = os.path.join(self.request_dir, f"{basename}_response.json")
        return request_file, response_file

    def generate_teaching_plan(self, student_info: dict) -> dict:
        """
        生成家教备课教案内容（由主 AI 提供）

        工作流程：
        1. 将学生信息写入请求文件
        2. 等待主 AI 生成教案并写入响应文件
        3. 读取响应文件返回结果

        参数:
            student_info: 学生信息字典

        返回:
            dict: 包含教案内容的字典
        """
        request_file, response_file = self._get_request_response_paths(student_info)

        # 构建提示词（与 GiteeAIModelService 一致）
        prompt = self._build_prompt(student_info)

        # 写入请求文件
        request_data = {
            "student_info": student_info,
            "prompt": prompt,
            "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            "status": "pending"
        }
        with open(request_file, 'w', encoding='utf-8') as f:
            json.dump(request_data, f, ensure_ascii=False, indent=2)

        print(f"\n[本地模式] 请主 AI 根据请求文件生成教案")
        print(f"[本地模式] 请求文件: {request_file}")
        print(f"[本地模式] 等待响应文件: {response_file}")
        print(f"[本地模式] 提示：主 AI 需要将生成的教案写入响应文件")

        # 等待响应文件（轮询机制）
        timeout = 300  # 5分钟超时
        check_interval = 2  # 每2秒检查一次
        elapsed = 0

        while elapsed < timeout:
            if os.path.exists(response_file):
                try:
                    with open(response_file, 'r', encoding='utf-8') as f:
                        response_data = json.load(f)

                    # 标记请求完成
                    request_data["status"] = "completed"
                    with open(request_file, 'w', encoding='utf-8') as f:
                        json.dump(request_data, f, ensure_ascii=False, indent=2)

                    # 清理响应文件（避免累积）
                    os.remove(response_file)

                    plan_content = response_data.get("plan_content")
                    if plan_content:
                        return {
                            "success": True,
                            "plan_content": plan_content,
                            "latency_ms": response_data.get("latency_ms", 0),
                            "total_tokens": response_data.get("total_tokens", 0),
                            "mode": "local"
                        }
                    else:
                        return {
                            "success": False,
                            "error": "响应文件中没有 plan_content 字段",
                            "latency_ms": 0,
                            "total_tokens": 0
                        }
                except json.JSONDecodeError as e:
                    return {
                        "success": False,
                        "error": f"响应文件 JSON 解析失败: {str(e)}",
                        "latency_ms": 0,
                        "total_tokens": 0
                    }

            time.sleep(check_interval)
            elapsed += check_interval
            if elapsed % 10 == 0:
                print(f"[本地模式] 等待中... ({elapsed}s/{timeout}s)")

        # 超时处理
        request_data["status"] = "timeout"
        with open(request_file, 'w', encoding='utf-8') as f:
            json.dump(request_data, f, ensure_ascii=False, indent=2)

        return {
            "success": False,
            "error": f"等待主 AI 生成教案超时（{timeout}秒）",
            "latency_ms": 0,
            "total_tokens": 0
        }

    def _build_prompt(self, student_info: dict) -> str:
        """构建教案生成提示词"""
        return f"""你是一位专业的家教老师备课助手。请根据以下学生信息，生成一份详细的家教备课教案。

学生信息：
- 学生姓名：{student_info['name']}
- 科目：{student_info['subject']}
- 年级：{student_info['grade']}
- 课题：{student_info['topic']}
- 教材版本：{student_info.get('textbook', '人教版')}
- 学校类型：{student_info.get('school_type', '普通')}
- 考试类型：{student_info.get('exam_type', '单元测')}
- 薄弱点：{student_info.get('weak_points', '待补充')}
- 学习风格：{student_info.get('learning_style', '视觉型')}
- 教学风格：{student_info.get('teaching_style', '鼓励型')}
- 课时长：{student_info.get('duration', 60)}分钟
- 日期：{student_info.get('date', datetime.now().strftime('%Y-%m-%d'))}

配图规则：数学/物理/化学等理科知识点必须配图（need_image: true, image_type 选择 function_plot/geometry/3d_surface），语文/英语等文科知识点不需要配图（need_image: false, image_type: "none"）。description 字段用自然语言描述配图内容供绘图引擎解析，function 字段提供精确函数表达式。

请以JSON格式返回教案内容，包含以下字段：
{{
    "teaching_objectives": {{
        "knowledge": ["知识点1", "知识点2"],
        "method": "过程与方法目标描述"
    }},
    "key_points": "教学重点",
    "difficult_points": "教学难点",
    "common_mistakes": "常见误区预警",
    "time_allocation": [
        {{"环节": "环节名", "时长": 数字, "要点": "内容要点"}}
    ],
    "knowledge_points": [
        {{
            "名称": "知识点名",
            "定义": "定义",
            "解释": "通俗解释",
            "考法": "常见考法",
            "易错": "易错提示",
            "illustration": {{
                "need_image": true,
                "image_type": "function_plot | geometry | 3d_surface | chart | none",
                "description": "用自然语言描述配图内容",
                "function": "精确数学表达式（如 y=x^2）",
                "x_range": [-5, 5],
                "y_range": [-5, 5],
                "annotations": [
                    {{"type": "point", "pos": [0, 0], "label": "顶点"}},
                    {{"type": "line", "from": [0, -5], "to": [0, 5], "label": "对称轴", "style": "dashed"}}
                ]
            }}
        }}
    ],
    "examples": [
        {{
            "题": "题目",
            "考点": "考点分析",
            "解析": "完整解析",
            "点拨": "点拨语",
            "变式": "变式拓展",
            "illustration": {{
                "need_image": true,
                "image_type": "function_plot | geometry | 3d_surface | chart | none",
                "description": "用自然语言描述配图内容",
                "function": "精确数学表达式",
                "x_range": [-5, 5],
                "y_range": [-5, 5]
            }}
        }}
    ],
    "exercises": [
        {{"题": "题目", "答案": "答案", "解析": "简析"}}
    ],
    "homework_basic": [
        {{"题": "题目", "用时": 数字, "批改重点": "批改重点"}}
    ],
    "homework_advanced": [
        {{"题": "题目", "用时": 数字, "批改重点": "批改重点"}}
    ],
    "knowledge_summary": ["知识清单1", "知识清单2"],
    "key_questions": ["关键问题1", "关键问题2", "关键问题3"],
    "mistake_quick_ref": ["易错点1", "易错点2"],
    "parent_communication": "家长沟通要点"
}}

请直接返回JSON，不要添加其他说明文字。"""

    @staticmethod
    def create_response_file(student_info: dict, plan_content: dict, output_path: str = None) -> str:
        """
        辅助函数：主 AI 生成教案后调用此函数写入响应文件
        （供 Claude Code 等主 AI 调用）

        参数:
            student_info: 学生信息字典
            plan_content: 生成的教案内容
            output_path: 自定义输出路径（可选）

        返回:
            str: 响应文件路径
        """
        if output_path is None:
            request_dir = os.path.join(
                os.path.dirname(__file__), "local_requests"
            )
            student_name = student_info.get('name', 'unknown')
            topic = student_info.get('topic', 'unknown')
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_path = os.path.join(request_dir, f"{student_name}_{topic}_{timestamp}_response.json")

        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        response_data = {
            "student_info": student_info,
            "plan_content": plan_content,
            "generated_at": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            "latency_ms": 0,
            "total_tokens": 0
        }

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(response_data, f, ensure_ascii=False, indent=2)

        return output_path


def get_pending_requests() -> list:
    """
    获取所有待处理的本地请求（供主 AI 检查）

    返回:
        list: 待处理请求列表
    """
    request_dir = os.path.join(os.path.dirname(__file__), "local_requests")
    if not os.path.exists(request_dir):
        return []

    pending = []
    for filename in os.listdir(request_dir):
        if filename.endswith('_request.json'):
            filepath = os.path.join(request_dir, filename)
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if data.get('status') == 'pending':
                        pending.append({
                            'file': filepath,
                            'data': data
                        })
            except (json.JSONDecodeError, IOError):
                continue
    return pending


if __name__ == '__main__':
    # 测试代码
    print("本地模型服务测试")
    print("=" * 50)

    # 检查是否有待处理请求
    pending = get_pending_requests()
    print(f"待处理请求数量: {len(pending)}")
    for p in pending:
        print(f"  - {p['data']['student_info']['name']} | {p['data']['student_info']['topic']}")
        print(f"    请求文件: {p['file']}")
        print(f"    时间: {p['data']['timestamp']}")