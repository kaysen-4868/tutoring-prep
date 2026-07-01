# -*- coding: utf-8 -*-
"""
本地模型服务工具函数
在本地模式下（无 API Key），主 AI（Claude Code）直接生成教案内容，
通过 --plan-content 参数将 JSON 传给 Python 生成文档。

本模块仅保留两个工具函数：
- build_prompt()         — 生成提示词模板（供主 AI 参考 JSON 格式）
- create_response_file() — 将 plan_content 写入 JSON 文件（供 --plan-content 使用）

不再包含轮询读取响应文件的 LocalModelService 类。
"""
import os
import json
from datetime import datetime


def build_prompt(student_info: dict) -> str:
    """
    构建教案生成提示词模板

    主 AI 在本地模式下调用此函数获得 JSON 格式参考，
    然后直接生成 plan_content，无需经过文件轮询通信。

    Args:
        student_info: 学生信息字典

    Returns:
        str: 提示词文本
    """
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


def create_response_file(student_info: dict, plan_content: dict, output_path: str = None) -> str:
    """
    将教案内容写入 JSON 文件（供 --plan-content 参数使用）

    主 AI 生成 plan_content 后调用此函数保存为文件，
    然后运行 python generate_with_ai.py --plan-content <文件路径>

    Args:
        student_info: 学生信息字典
        plan_content: 教案内容字典
        output_path: 自定义输出路径（可选，默认自动生成）

    Returns:
        str: 保存的文件路径
    """
    if output_path is None:
        request_dir = os.path.join(
            os.path.dirname(__file__), "local_requests"
        )
        student_name = student_info.get('name', 'unknown')
        topic = student_info.get('topic', 'unknown')
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_path = os.path.join(request_dir, f"{student_name}_{topic}_{timestamp}_plan.json")

    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    response_data = {
        "student_info": student_info,
        "plan_content": plan_content,
        "generated_at": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        "latency_ms": 0,
        "total_tokens": 0
    }

    # 原子写入：先写 .tmp 文件，再重命名为目标路径
    tmp_path = output_path + ".tmp"
    with open(tmp_path, 'w', encoding='utf-8') as f:
        json.dump(response_data, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.rename(tmp_path, output_path)

    return output_path
