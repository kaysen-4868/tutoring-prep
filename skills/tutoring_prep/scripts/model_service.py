# -*- coding: utf-8 -*-
"""
Gitee.AI 模型服务封装
调用沐曦GPU算力上的 minimax_2.7 模型
"""
import time
import json
import os
from datetime import datetime
from typing import Optional
import requests


class GiteeAIModelService:
    """Gitee.AI 模型服务封装类"""

    def __init__(self, api_key: str, model: str = "MiniMax-M2.7"):
        self.api_key = api_key
        self.model = model
        self.base_url = "https://ai.gitee.com/v1"
        self.call_log_path = os.path.join(
            os.path.dirname(__file__), "call_logs"
        )
        if not os.path.exists(self.call_log_path):
            os.makedirs(self.call_log_path)

    def chat(self, messages: list, temperature: float = 0.7, max_tokens: int = 4096) -> dict:
        """
        调用Gitee.AI模型进行对话

        参数:
            messages: 对话消息列表，格式如 [{"role": "user", "content": "..."}]
            temperature: 温度参数，控制随机性
            max_tokens: 最大生成token数

        返回:
            dict: 包含响应内容、延迟、token使用量等
        """
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }

        start_time = time.time()
        start_datetime = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]

        try:
            response = requests.post(url, headers=headers, json=payload, timeout=300)
            response.raise_for_status()
            result = response.json()

            end_time = time.time()
            end_datetime = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
            latency_ms = round((end_time - start_time) * 1000, 2)

            # 提取token使用量
            usage = result.get("usage", {})
            prompt_tokens = usage.get("prompt_tokens", 0)
            completion_tokens = usage.get("completion_tokens", 0)
            total_tokens = usage.get("total_tokens", 0)

            response_content = result["choices"][0]["message"]["content"]

            # 记录调用日志
            self._save_call_log({
                "start_time": start_datetime,
                "end_time": end_datetime,
                "latency_ms": latency_ms,
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": total_tokens,
                "model": self.model,
                "temperature": temperature,
                "prompt": messages[-1]["content"][:200] + "..." if len(messages[-1]["content"]) > 200 else messages[-1]["content"],
            })

            return {
                "success": True,
                "content": response_content,
                "latency_ms": latency_ms,
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": total_tokens,
                "raw_response": result
            }

        except requests.exceptions.Timeout:
            return self._error_result("请求超时（超过300秒）", start_datetime)
        except requests.exceptions.RequestException as e:
            return self._error_result(f"请求错误: {str(e)}", start_datetime)
        except (KeyError, IndexError, json.JSONDecodeError) as e:
            return self._error_result(f"响应解析错误: {str(e)}", start_datetime)

    def _error_result(self, error_msg: str, start_datetime: str) -> dict:
        end_datetime = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        self._save_call_log({
            "start_time": start_datetime,
            "end_time": end_datetime,
            "latency_ms": 0,
            "error": error_msg,
            "model": self.model,
        })
        return {
            "success": False,
            "error": error_msg,
            "latency_ms": 0,
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0
        }

    def _save_call_log(self, log_data: dict):
        """保存调用日志到文件"""
        log_file = os.path.join(
            self.call_log_path,
            f"call_log_{datetime.now().strftime('%Y%m%d')}.jsonl"
        )
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(log_data, ensure_ascii=False) + "\n")

    def generate_image(self, prompt: str, size: str = "1024x1024", n: int = 1) -> dict:
        """
        调用Gitee.AI图像生成API

        参数:
            prompt: 图像描述提示词
            size: 图像尺寸，支持 1024x1024, 512x512, 256x256 等
            n: 生成数量（目前支持1）

        返回:
            dict: 包含图像URL或base64数据
        """
        url = f"{self.base_url}/images/generations"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        payload = {
            "model": "minimax-image-01",
            "prompt": prompt,
            "size": size,
            "n": n
        }

        start_time = time.time()
        start_datetime = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]

        try:
            response = requests.post(url, headers=headers, json=payload, timeout=180)
            response.raise_for_status()
            result = response.json()

            end_time = time.time()
            end_datetime = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
            latency_ms = round((end_time - start_time) * 1000, 2)

            # 记录调用日志
            self._save_call_log({
                "start_time": start_datetime,
                "end_time": end_datetime,
                "latency_ms": latency_ms,
                "type": "image_generation",
                "model": "minimax-image-01",
                "prompt": prompt[:200] + "..." if len(prompt) > 200 else prompt,
            })

            # 解析返回的图像数据
            image_data = result.get("data", [])
            if image_data:
                return {
                    "success": True,
                    "images": [img.get("url") or img.get("b64_json") for img in image_data],
                    "latency_ms": latency_ms,
                    "raw_response": result
                }
            else:
                return {
                    "success": False,
                    "error": "未获取到图像数据",
                    "latency_ms": latency_ms
                }

        except requests.exceptions.Timeout:
            return self._error_result("图像生成请求超时（超过180秒）", start_datetime)
        except requests.exceptions.RequestException as e:
            return self._error_result(f"图像生成请求错误: {str(e)}", start_datetime)
        except (KeyError, IndexError, json.JSONDecodeError) as e:
            return self._error_result(f"图像生成响应解析错误: {str(e)}", start_datetime)

    @staticmethod
    def _fix_json(raw: str) -> str:
        """修复 LLM 生成 JSON 的常见格式问题"""
        import re

        # 1. 修复尾随逗号: [1, 2,] -> [1, 2],  {"a": 1,} -> {"a": 1}
        raw = re.sub(r",\s*([}\]])", r"\1", raw)

        # 2. 修复字符串值中未转义的双引号
        #    逐字符扫描，在字符串值内部将未转义的 " 替换为 '
        chars = []
        in_str = False
        i = 0
        while i < len(raw):
            ch = raw[i]
            if ch == '"':
                # 如果前一个是反斜杠，说明是转义引号，保留
                if i > 0 and raw[i-1] == '\\':
                    chars.append(ch)
                    i += 1
                    continue
                if not in_str:
                    in_str = True
                    chars.append(ch)
                else:
                    # 在字符串内部遇到引号，判断是否是值的结束
                    # 安全规则：如果后面紧跟着 , ] } : 或空白+逗号/括号，则是结束引号
                    rest = raw[i+1:].lstrip()
                    if rest and rest[0] in ',:]}':
                        in_str = False
                        chars.append(ch)
                    else:
                        # 否则是字符串内部的未转义引号，替换为 '
                        chars.append("'")
                i += 1
            elif ch == '\\' and in_str and i + 1 < len(raw):
                chars.append(ch)
                chars.append(raw[i + 1])
                i += 2
            else:
                chars.append(ch)
                i += 1

        return "".join(chars)

    def generate_teaching_plan(self, student_info: dict) -> dict:
        """
        生成家教备课教案内容

        参数:
            student_info: 学生信息字典，包含:
                - name: 学生姓名
                - subject: 科目
                - grade: 年级
                - topic: 课题
                - textbook: 教材版本
                - school_type: 学校类型
                - exam_type: 考试类型
                - weak_points: 薄弱点
                - duration: 课时长（分钟）
                - date: 日期

        返回:
            dict: 包含教案内容的字典
        """
        prompt = self._build_prompt(student_info)
        messages = [{"role": "user", "content": prompt}]

        result = self.chat(messages, temperature=0.7, max_tokens=8192)

        if result["success"]:
            try:
                content = result["content"]
                # 处理thinking标签，保留thinking之后的内容
                if "<think>" in content:
                    parts = content.split("<think>")
                    content = parts[-1] if len(parts) > 1 else content
                    # 去掉可能的</think>标签
                    if "</think>" in content:
                        content = content.split("</think>")[-1]
                # 尝试解析JSON
                if "```json" in content:
                    content = content.split("```json")[1].split("```")[0]
                elif "```" in content:
                    content = content.split("```")[1].split("```")[0]

                content = self._fix_json(content.strip())
                plan_content = json.loads(content)
                return {
                    "success": True,
                    "plan_content": plan_content,
                    "latency_ms": result["latency_ms"],
                    "total_tokens": result["total_tokens"]
                }
            except json.JSONDecodeError as e:
                return {
                    "success": False,
                    "error": f"JSON解析失败: {str(e)}\n原始内容: {result['content'][:1000]}",
                    "latency_ms": result["latency_ms"],
                    "total_tokens": result["total_tokens"]
                }
        else:
            return {
                "success": False,
                "error": result["error"],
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
                "function": "精确数学表达式（如 y=x^2）",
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


def get_call_stats(log_dir: Optional[str] = None) -> dict:
    """
    获取调用统计数据

    参数:
        log_dir: 日志目录路径，默认为 model_service.py 所在目录下的 call_logs

    返回:
        dict: 包含调用统计信息的字典
    """
    if log_dir is None:
        log_dir = os.path.join(os.path.dirname(__file__), "call_logs")

    stats = {
        "total_calls": 0,
        "successful_calls": 0,
        "failed_calls": 0,
        "total_latency_ms": 0,
        "avg_latency_ms": 0,
        "total_tokens": 0,
        "date_range": {"start": None, "end": None}
    }

    if not os.path.exists(log_dir):
        return stats

    all_logs = []
    for log_file in os.listdir(log_dir):
        if log_file.endswith(".jsonl"):
            with open(os.path.join(log_dir, log_file), "r", encoding="utf-8") as f:
                for line in f:
                    try:
                        all_logs.append(json.loads(line.strip()))
                    except json.JSONDecodeError:
                        continue

    if not all_logs:
        return stats

    stats["total_calls"] = len(all_logs)
    stats["successful_calls"] = sum(1 for log in all_logs if "error" not in log)
    stats["failed_calls"] = sum(1 for log in all_logs if "error" in log)

    latencies = [log["latency_ms"] for log in all_logs if "latency_ms" in log and log["latency_ms"] > 0]
    if latencies:
        stats["total_latency_ms"] = round(sum(latencies), 2)
        stats["avg_latency_ms"] = round(sum(latencies) / len(latencies), 2)

    stats["total_tokens"] = sum(log.get("total_tokens", 0) for log in all_logs)

    dates = [log.get("start_time", "") for log in all_logs if log.get("start_time")]
    if dates:
        stats["date_range"]["start"] = min(dates)
        stats["date_range"]["end"] = max(dates)

    return stats


if __name__ == "__main__":
    # 测试代码
    from dotenv import load_dotenv
    import os
    load_dotenv()
    api_key = os.getenv("GITEE_AI_API_KEY")
    if not api_key:
        print("错误：请设置 GITEE_AI_API_KEY 环境变量，或在 .env 文件中配置")
        exit(1)

    print("Gitee.AI 模型服务封装测试")
    print("=" * 50)

    service = GiteeAIModelService(api_key=api_key)

    print("正在调用模型...")
    result = service.chat([
        {"role": "user", "content": "你好，请介绍一下自己。"}
    ])

    if result["success"]:
        print(f"调用成功！")
        print(f"延迟: {result['latency_ms']}ms")
        print(f"Token使用: {result['total_tokens']}")
        print(f"响应: {result['content'][:200]}...")
    else:
        print(f"调用失败: {result['error']}")

    print("\n调用统计:")
    print(get_call_stats())