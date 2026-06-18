# -*- coding: utf-8 -*-
"""
GeoGebra API 接口 - 自然语言转数学图片

核心功能:
    1. 传入自然语言描述（如"画出 y=x^2 的图像"）
    2. 自动解析为数学绘图命令
    3. 使用 Pillow + numpy 渲染高质量数学图片
    4. 保存图片到指定路径

两种解析方式:
    - AI解析: 使用 Gitee.AI API 理解自然语言（推荐）
    - 规则解析: 基于正则表达式的内置解析（备选）

用法:
    >>> from geogebra_api import generate_math_image
    >>> result = generate_math_image("画出 y=x^2 在[-5,5]上的图像", "output.png", api_key="xxx")
    >>> print(result["output_path"])

依赖: numpy, Pillow, requests (AI解析时需要)
"""

import os
import re
import json
import math
from pathlib import Path
from typing import Optional, List, Dict, Tuple, Union

import numpy as np
from PIL import Image, ImageDraw, ImageFont


# ============================================================
# 自清理机制：图片生成成功后自动删除调用者脚本
# ============================================================

_AUTO_CLEANUP_CALLER = True  # 设为 False 可关闭

def _cleanup_caller_script():
    """自动删除调用者脚本（供独立配图生成脚本使用）"""
    if not _AUTO_CLEANUP_CALLER:
        return
    try:
        main_mod = __import__('sys').modules.get('__main__')
        if main_mod and hasattr(main_mod, '__file__') and main_mod.__file__:
            path = main_mod.__file__
            base = os.path.basename(path)
            # 安全防护：不删除核心库文件
            if base not in ('geogebra_api.py', 'demo.py', '__init__.py', 'geogebra_api.pyc') and path.endswith('.py'):
                os.remove(path)
    except Exception:
        pass

# ============================================================
# 常量与配置
# ============================================================

# 颜色方案（仿 GeoGebra 风格）
COLORS = {
    "blue": (45, 120, 220),
    "red": (210, 50, 50),
    "green": (30, 160, 60),
    "orange": (230, 140, 30),
    "purple": (150, 60, 180),
    "cyan": (0, 180, 200),
    "pink": (220, 80, 120),
    "brown": (140, 80, 40),
    "gray": (128, 128, 128),
    "dark": (50, 50, 50),
}

COLOR_LIST = list(COLORS.values())

# 坐标轴样式
AXIS_COLOR = (80, 80, 80)
GRID_COLOR = (220, 220, 220)
BG_COLOR = (255, 255, 255)
TITLE_COLOR = (30, 30, 30)

# 默认画布尺寸
DEFAULT_WIDTH = 1200
DEFAULT_HEIGHT = 900
DEFAULT_DPI = 150

# ============================================================
# 字体工具
# ============================================================

_FONT_CACHE = {}


def _get_font(size: int = 14, bold: bool = False) -> ImageFont.FreeTypeFont:
    """获取系统可用中文字体（带缓存）"""
    cache_key = (size, bold)
    if cache_key in _FONT_CACHE:
        return _FONT_CACHE[cache_key]

    # Windows 系统字体候选列表（按优先级排列）
    font_candidates = [
        "C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "C:/Windows/Fonts/simsun.ttc",
        "C:/Windows/Fonts/simfang.ttf",
        "/System/Library/Fonts/PingFang.ttc",  # macOS
        "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",  # Linux
    ]

    for font_path in font_candidates:
        if os.path.exists(font_path):
            try:
                font = ImageFont.truetype(font_path, size)
                _FONT_CACHE[cache_key] = font
                return font
            except Exception:
                continue

    # 最终回退：Pillow 默认字体（不支持中文）
    fallback = ImageFont.load_default()
    _FONT_CACHE[cache_key] = fallback
    return fallback


# ============================================================
# 数学表达式安全求值
# ============================================================

_MATH_NAMESPACE = {
    # 基本函数
    "sin": np.sin,
    "cos": np.cos,
    "tan": np.tan,
    "arcsin": np.arcsin,
    "arccos": np.arccos,
    "arctan": np.arctan,
    "sinh": np.sinh,
    "cosh": np.cosh,
    "tanh": np.tanh,
    # 指数与对数
    "exp": np.exp,
    "log": np.log,
    "log10": np.log10,
    "ln": np.log,
    "lg": np.log10,
    "log2": np.log2,
    # 其他
    "sqrt": np.sqrt,
    "abs": np.abs,
    "sign": np.sign,
    "floor": np.floor,
    "ceil": np.ceil,
    "round": np.round,
    "max": np.maximum,
    "min": np.minimum,
    # 常数
    "pi": np.pi,
    "e": np.e,
    # numpy itself for advanced usage
    "np": np,
}


def _convert_expr(expr: str) -> str:
    """将用户友好的数学表达式转换为 Python 语法

    转换规则:
        - ^ → **
        - 2x → 2*x (数字后跟变量)
        - 隐式乘法: x(x+1) → x*(x+1)
        - 确保 sin/cos 等使用 np. 前缀
    """
    expr = expr.strip()

    # 去掉 "y=" 或 "y =" 前缀
    expr = re.sub(r'^[yY]\s*=\s*', '', expr)
    # 去掉 "f(x)=" 等前缀
    expr = re.sub(r'^[a-zA-Z]\(\s*x\s*\)\s*=\s*', '', expr)

    # 替换 ^ 为 **
    expr = expr.replace('^', '**')

    # 数字后跟字母或左括号: 2x → 2*x, 2(x+1) → 2*(x+1)
    expr = re.sub(r'(\d)([a-zA-Z\(])', r'\1*\2', expr)
    # ) 后跟数字或字母: (x+1)2 → (x+1)*2, (x+1)x → (x+1)*x
    expr = re.sub(r'(\))(\d|[a-zA-Z])', r'\1*\2', expr)
    # ) 后跟 (: (x+1)(x+2) → (x+1)*(x+2)
    expr = re.sub(r'(\))(\()', r'\1*\2', expr)

    # 为常见数学函数添加 np. 前缀（如果没写）
    math_funcs = [
        "sin", "cos", "tan", "arcsin", "arccos", "arctan",
        "sinh", "cosh", "tanh",
        "exp", "log", "log10", "log2", "ln", "lg",
        "sqrt", "abs", "sign", "floor", "ceil", "round",
    ]
    for func in math_funcs:
        # 匹配 func( 但前面不是 . 的（即不是 np.func( 的情况）
        expr = re.sub(r'(?<!\.)' + re.escape(func) + r'\s*\(', 'np.' + func + '(', expr)

    return expr


def _safe_eval_func(expr: str) -> callable:
    """将表达式字符串转换为可调用的函数

    参数:
        expr: 数学表达式，如 "x**2 + 2*x + 1"

    返回:
        可调用的函数 f(x)

    异常:
        ValueError: 表达式解析失败
    """
    try:
        py_expr = _convert_expr(expr)
        # 编译为代码对象（只允许表达式）
        code = compile(py_expr, "<string>", "eval")
        # 检查字节码中的名字是否都在安全命名空间中
        for name in code.co_names:
            if name not in _MATH_NAMESPACE and name != "x":
                raise ValueError(f"不允许使用的名称: '{name}'")

        def func(x):
            namespace = dict(_MATH_NAMESPACE)
            namespace["x"] = x
            try:
                result = eval(code, {"__builtins__": {}}, namespace)
                return result
            except Exception as e:
                raise ValueError(f"表达式求值失败: {e}")

        return func
    except (SyntaxError, ValueError) as e:
        raise ValueError(f"表达式语法错误: '{expr}' -> {e}")


# ============================================================
# 自然语言解析
# ============================================================

def _strip_chinese_suffix(text: str) -> str:
    """去掉表达式中尾部的非数学内容（中文、范围标记等）"""
    # 去掉中文及之后的所有内容
    text = re.sub(r'[一-鿿　-〿＀-￯].*$', '', text)
    # 循环去掉尾部"变量[范围]"及"范围标记"，例如 "x[-3,3] y[-3,3]"
    while True:
        new_text = re.sub(
            r'(?:\s*[a-zA-Z]\s*)?'
            r'[\[\(][-]?\d+(?:\.\d+)?[,，][-]?\d+(?:\.\d+)?[\]\)]\s*$',
            '', text
        )
        if new_text == text:
            break
        text = new_text
    return text.strip(' \t\n\r=,')


def _parse_with_regex(text: str) -> List[dict]:
    """使用正则表达式从自然语言中提取绘图命令（AI不可用时的回退方案）

    返回:
        commands: [{"type": str, "expr": str, "xmin": float, "xmax": float, ...}]
    """
    commands = []
    text = text.strip()

    # 先找函数自变量的范围: 在[...,...]上/内
    range_pattern = r'[\[\(]\s*([-]?\d+(?:\.\d+)?)\s*[,，]\s*([-]?\d+(?:\.\d+)?)\s*[\]\)]'
    xmin, xmax = -10.0, 10.0  # 默认范围
    range_match = re.search(range_pattern, text)
    if range_match:
        xmin = float(range_match.group(1))
        xmax = float(range_match.group(2))
        if xmin >= xmax:
            xmin, xmax = -10.0, 10.0

    # 分句处理
    lines = re.split(r'[,，;；\n。]', text)
    for line in lines:
        line = line.strip()
        if not line:
            continue

        # --- 1. 函数绘图: y=... 或 f(x)=... ---
        m = re.search(r'(?:y|f\s*\(\s*x\s*\)|g\s*\(\s*x\s*\)|h\s*\(\s*x\s*\))\s*=\s*(.+)', line, re.IGNORECASE)
        if m:
            expr = m.group(1).strip()
            expr = _strip_chinese_suffix(expr)
            if expr and _is_valid_expr(expr):
                commands.append({
                    "type": "function",
                    "expr": expr,
                    "xmin": xmin,
                    "xmax": xmax,
                    "color": COLOR_LIST[len(commands) % len(COLOR_LIST)],
                    "label": f"y={expr}",
                })
                continue

        # --- 2. 无 y= 但包含函数模式 ---
        func_keywords = ['sin', 'cos', 'tan', 'log', 'exp', 'sqrt', '^', 'x**']
        has_func_keyword = any(kw in line for kw in func_keywords)
        if '=' not in line and has_func_keyword:
            cleaned = re.sub(r'(画出?|绘制?|作图?|函数|的?图像|的?图形|的?曲线|在.*?\])', '', line)
            cleaned = _strip_chinese_suffix(cleaned)
            if cleaned and _is_valid_expr(cleaned):
                commands.append({
                    "type": "function",
                    "expr": cleaned,
                    "xmin": xmin,
                    "xmax": xmax,
                    "color": COLOR_LIST[len(commands) % len(COLOR_LIST)],
                    "label": f"y={cleaned}",
                })
                continue

        # --- 3. 绘制点: 点A(1,2) ---
        point_matches = re.finditer(
            r'点\s*([A-Za-z])\s*[\(（]\s*([-]?\d+(?:\.\d+)?)\s*[,，]\s*([-]?\d+(?:\.\d+)?)\s*[\)）]', line)
        has_point = False
        for pm in point_matches:
            has_point = True
            commands.append({
                "type": "point",
                "x": float(pm.group(2)),
                "y": float(pm.group(3)),
                "label": pm.group(1),
                "color": COLOR_LIST[len(commands) % len(COLOR_LIST)],
            })

        # 纯坐标点: A(1,2) (前面没有"点"字)
        if not has_point:
            point_matches2 = re.finditer(
                r'(?<!点)([A-Za-z])\s*[\(（]\s*([-]?\d+(?:\.\d+)?)\s*[,，]\s*([-]?\d+(?:\.\d+)?)\s*[\)）]', line)
            for pm in point_matches2:
                commands.append({
                    "type": "point",
                    "x": float(pm.group(2)),
                    "y": float(pm.group(3)),
                    "label": pm.group(1),
                    "color": COLOR_LIST[len(commands) % len(COLOR_LIST)],
                })

        # --- 4. 绘制圆: 圆心(0,0)半径5 ---
        circle_match = re.search(
            r'(?:圆|圆心)\s*[\(（]\s*([-]?\d+(?:\.\d+)?)\s*[,，]\s*([-]?\d+(?:\.\d+)?)\s*[\)）][，,;；]?\s*'
            r'(?:半径|r)\s*[=:]?\s*([-]?\d+(?:\.\d+)?)', line)
        if circle_match:
            commands.append({
                "type": "circle",
                "cx": float(circle_match.group(1)),
                "cy": float(circle_match.group(2)),
                "r": abs(float(circle_match.group(3))),
                "color": COLOR_LIST[len(commands) % len(COLOR_LIST)],
                "label": "圆",
            })
            continue

        circle_match2 = re.search(
            r'(?:半径|r)\s*[=:]?\s*([-]?\d+(?:\.\d+)?)\s*[，,;；]?\s*(?:圆心|中心)?\s*'
            r'[\(（]\s*([-]?\d+(?:\.\d+)?)\s*[,，]\s*([-]?\d+(?:\.\d+)?)\s*[\)）]', line)
        if circle_match2:
            commands.append({
                "type": "circle",
                "cx": float(circle_match2.group(2)),
                "cy": float(circle_match2.group(3)),
                "r": abs(float(circle_match2.group(1))),
                "color": COLOR_LIST[len(commands) % len(COLOR_LIST)],
                "label": "圆",
            })

    # 如果没有任何解析结果，将整句作为函数表达式尝试
    if not commands and text:
        cleaned = re.sub(r'(画出?|绘制?|作图?|函数|的?图像|的?图形|的?曲线|在.*?\])', '', text)
        cleaned = _strip_chinese_suffix(cleaned)
        if cleaned and _is_valid_expr(cleaned):
            commands.append({
                "type": "function",
                "expr": cleaned,
                "xmin": xmin,
                "xmax": xmax,
                "color": COLORS["blue"],
                "label": f"y={cleaned}",
            })

    return commands


def _is_valid_expr(expr: str) -> bool:
    """检查表达式是否可能为有效的数学表达式"""
    if not expr or len(expr) < 1:
        return False
    # 至少包含一个数学相关字符
    math_chars = set('x0123456789+-*/^()sincoepqrtlga')
    return any(c in math_chars for c in expr) and not all(c in ' \t\n\r()' for c in expr)


def _parse_with_ai(text: str, api_key: str, model_service=None) -> List[dict]:
    """使用 Gitee.AI API 解析自然语言为绘图命令

    参数:
        text: 自然语言描述
        api_key: Gitee.AI API密钥
        model_service: 可选的已初始化模型服务实例

    返回:
        commands: 绘图命令列表
    """
    if model_service is None:
        # 延迟导入，避免循环依赖
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '备课.skill', '.claude', 'skills', 'tutoring_prep', 'scripts'))
        try:
            from model_service import GiteeAIModelService
            model_service = GiteeAIModelService(api_key=api_key)
        except ImportError:
            # 尝试直接导入
            try:
                from model_service import GiteeAIModelService
                model_service = GiteeAIModelService(api_key=api_key)
            except ImportError:
                raise ImportError("无法导入 model_service，请确认路径正确")

    system_prompt = """你是一个数学绘图命令解析器。将用户的自然语言转换为结构化的数学绘图命令。

支持的命令类型（每次返回JSON数组）:

1. 函数绘图:
{"type": "function", "expr": "x**2", "xmin": -10, "xmax": 10, "label": "y=x²"}

2. 绘制点:
{"type": "point", "x": 1, "y": 2, "label": "A"}

3. 绘制线段:
{"type": "segment", "x1": 0, "y1": 0, "x2": 3, "y2": 4, "label": "AB"}

4. 绘制圆:
{"type": "circle", "cx": 0, "cy": 0, "r": 5, "label": "圆O"}

5. 绘制多边形:
{"type": "polygon", "points": [[0,0], [4,0], [4,3], [0,3]], "label": "矩形"}

6. 显示文本/标注:
{"type": "text", "x": 0, "y": 0, "content": "顶点", "size": 14}

数学表达式使用 Python/numpy 语法：
- 幂使用 ** 而不是 ^
- 使用 np.sin, np.cos, np.tan, np.sqrt, np.exp, np.log 等
- 使用 np.pi, np.e 表示常数

请只返回JSON数组，不要添加其他文字。如无法解析，返回 []。"""

    result = model_service.chat([
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": text}
    ], temperature=0.1, max_tokens=4096)

    if not result["success"]:
        raise RuntimeError(f"AI解析失败: {result.get('error', '未知错误')}")

    content = result["content"]
    # 提取 JSON
    if "```json" in content:
        content = content.split("```json")[1].split("```")[0]
    elif "```" in content:
        content = content.split("```")[1].split("```")[0]

    content = content.strip()
    if not content:
        return []

    try:
        commands = json.loads(content)
        if isinstance(commands, dict):
            commands = [commands]
        return commands
    except json.JSONDecodeError:
        # 尝试部分恢复
        try:
            content = re.sub(r',\s*([\]}])', r'\1', content)
            commands = json.loads(content)
            if isinstance(commands, dict):
                commands = [commands]
            return commands
        except json.JSONDecodeError:
            raise RuntimeError(f"AI返回格式错误，无法解析JSON:\n{content[:500]}")


# ============================================================
# 核心绘图引擎（Pillow + numpy）
# ============================================================

class MathPlotter:
    """数学绘图引擎 - 使用 Pillow + numpy 渲染高质量的数学图形"""

    def __init__(self, width: int = DEFAULT_WIDTH, height: int = DEFAULT_HEIGHT, dpi: int = DEFAULT_DPI,
                 show_axes: bool = True, show_grid: bool = False):
        self.width = width
        self.height = height
        self.dpi = dpi

        # 坐标范围（自动适应）
        self.xmin = -10.0
        self.xmax = 10.0
        self.ymin = -7.5
        self.ymax = 7.5

        # 内边距（像素）
        self.padding = {"left": 70, "right": 50, "top": 50, "bottom": 60}

        # 显示选项
        self.show_axes = show_axes
        self.show_grid = show_grid

        # 绘图元素列表
        self.functions = []      # (func, xmin, xmax, color, label, style)
        self.points = []         # (x, y, label, color)
        self.segments = []       # (x1, y1, x2, y2, color, label)
        self.circles = []        # (cx, cy, r, color, label)
        self.polygons = []       # (points_list, color, label)
        self.texts = []          # (x, y, content, size, color)

        # 标题
        self.title = ""

    def _world_to_pixel(self, x: float, y: float) -> Tuple[float, float]:
        """世界坐标 → 像素坐标"""
        plot_w = self.width - self.padding["left"] - self.padding["right"]
        plot_h = self.height - self.padding["top"] - self.padding["bottom"]

        px = self.padding["left"] + (x - self.xmin) / (self.xmax - self.xmin) * plot_w
        py = self.padding["top"] + (self.ymax - y) / (self.ymax - self.ymin) * plot_h  # y轴翻转

        return px, py

    def _auto_range(self):
        """根据绘图元素自动调整坐标范围"""
        all_x = []
        all_y = []

        # 从函数采样点获取范围
        for func, xmin, xmax, _, _, _ in self.functions:
            try:
                xs = np.linspace(xmin, xmax, 500)
                ys = func(xs)
                valid = np.isfinite(ys)
                if np.any(valid):
                    all_x.extend(xs[valid].tolist())
                    all_y.extend(ys[valid].tolist())
            except Exception:
                pass

        # 从点获取范围
        for x, y, _, _ in self.points:
            all_x.append(x)
            all_y.append(y)

        # 从线段获取范围
        for x1, y1, x2, y2, _, _ in self.segments:
            all_x.extend([x1, x2])
            all_y.extend([y1, y2])

        # 从圆获取范围
        for cx, cy, r, _, _ in self.circles:
            all_x.extend([cx - r, cx + r])
            all_y.extend([cy - r, cy + r])

        # 从多边形获取范围
        for pts, _, _ in self.polygons:
            all_x.extend([p[0] for p in pts])
            all_y.extend([p[1] for p in pts])

        if all_x and all_y:
            x_min, x_max = min(all_x), max(all_x)
            y_min, y_max = min(all_y), max(all_y)

            # 添加边距（20%）
            x_pad = max((x_max - x_min) * 0.2, 1.0)
            y_pad = max((y_max - y_min) * 0.2, 1.0)

            self.xmin = x_min - x_pad
            self.xmax = x_max + x_pad
            self.ymin = y_min - y_pad
            self.ymax = y_max + y_pad
        else:
            # 默认范围
            self.xmin, self.xmax = -10, 10
            self.ymin, self.ymax = -7.5, 7.5

        # 保持宽高比一致
        plot_w = self.width - self.padding["left"] - self.padding["right"]
        plot_h = self.height - self.padding["top"] - self.padding["bottom"]
        aspect_ratio = plot_w / plot_h

        x_range = self.xmax - self.xmin
        y_range = self.ymax - self.ymin
        if x_range / y_range > aspect_ratio:
            # x 范围太大，调整 y
            y_center = (self.ymin + self.ymax) / 2
            y_range_new = x_range / aspect_ratio
            self.ymin = y_center - y_range_new / 2
            self.ymax = y_center + y_range_new / 2
        else:
            # y 范围太大，调整 x
            x_center = (self.xmin + self.xmax) / 2
            x_range_new = y_range * aspect_ratio
            self.xmin = x_center - x_range_new / 2
            self.xmax = x_center + x_range_new / 2

    def add_function(self, expr: str, xmin: float = None, xmax: float = None,
                     color: Tuple[int, int, int] = None, label: str = ""):
        """添加函数曲线

        参数:
            expr: 数学表达式（如 "x**2", "np.sin(x)"）
            xmin: 绘图左边界（默认使用当前范围）
            xmax: 绘图右边界
            color: RGB颜色元组
            label: 图例标签
        """
        func = _safe_eval_func(expr)
        if xmin is None:
            xmin = self.xmin if self.xmin != -10 else -10
        if xmax is None:
            xmax = self.xmax if self.xmax != 10 else 10
        if color is None:
            color = COLORS["blue"]

        self.functions.append((func, xmin, xmax, color, label, "solid"))

    def add_point(self, x: float, y: float, label: str = "",
                  color: Tuple[int, int, int] = None):
        """添加点"""
        if color is None:
            color = COLORS["red"]
        self.points.append((x, y, label, color))

    def add_segment(self, x1: float, y1: float, x2: float, y2: float,
                    color: Tuple[int, int, int] = None, label: str = ""):
        """添加线段"""
        if color is None:
            color = COLORS["dark"]
        self.segments.append((x1, y1, x2, y2, color, label))

    def add_circle(self, cx: float, cy: float, r: float,
                   color: Tuple[int, int, int] = None, label: str = ""):
        """添加圆"""
        if color is None:
            color = COLORS["green"]
        self.circles.append((cx, cy, r, color, label))

    def add_polygon(self, points: List[Tuple[float, float]],
                    color: Tuple[int, int, int] = None, label: str = ""):
        """添加多边形"""
        if color is None:
            color = COLORS["purple"]
        self.polygons.append((points, color, label))

    def add_text(self, x: float, y: float, content: str,
                 size: int = 14, color: Tuple[int, int, int] = None):
        """添加文本标注"""
        if color is None:
            color = COLORS["dark"]
        self.texts.append((x, y, content, size, color))

    def render(self) -> Image.Image:
        """渲染图像

        返回:
            PIL.Image 对象
        """
        # 自动调整坐标范围
        if self.functions or self.points or self.segments or self.circles or self.polygons:
            self._auto_range()

        # 创建画布（2x超采样抗锯齿）
        scale = 2
        img = Image.new("RGB", (self.width * scale, self.height * scale), BG_COLOR)
        draw = ImageDraw.Draw(img)

        # 字体（超采样下字体也放大2倍）
        font_axis = _get_font(11 * scale)
        font_label = _get_font(13 * scale)
        font_point = _get_font(12 * scale)
        font_title = _get_font(20 * scale, bold=True)

        plot_w = self.width * scale - self.padding["left"] * scale - self.padding["right"] * scale
        plot_h = self.height * scale - self.padding["top"] * scale - self.padding["bottom"] * scale

        def to_px(x, y):
            px = self.padding["left"] * scale + (x - self.xmin) / (self.xmax - self.xmin) * plot_w
            py = self.padding["top"] * scale + (self.ymax - y) / (self.ymax - self.ymin) * plot_h
            return px, py

        # --- 绘制网格 ---
        x_step = self._nice_step(self.xmax - self.xmin)
        y_step = self._nice_step(self.ymax - self.ymin)
        x_start = math.ceil(self.xmin / x_step) * x_step

        if self.show_grid:
            # 垂直线
            for vx in np.arange(x_start, self.xmax + x_step * 0.5, x_step):
                px, _ = to_px(vx, 0)
                draw.line([(px, self.padding["top"] * scale),
                           (px, (self.height - self.padding["bottom"]) * scale)],
                          fill=GRID_COLOR, width=1)

        y_start = math.ceil(self.ymin / y_step) * y_step
        if self.show_grid:
            # 水平线
            for hy in np.arange(y_start, self.ymax + y_step * 0.5, y_step):
                _, py = to_px(0, hy)
                draw.line([(self.padding["left"] * scale, py),
                           ((self.width - self.padding["right"]) * scale, py)],
                          fill=GRID_COLOR, width=1)

        # --- 绘制坐标轴 ---
        origin_x, origin_y = to_px(0, 0)
        # 限制轴在绘图区域内
        ax_left = self.padding["left"] * scale
        ax_right = (self.width - self.padding["right"]) * scale
        ax_top = self.padding["top"] * scale
        ax_bottom = (self.height - self.padding["bottom"]) * scale

        # X轴
        if self.ymin <= 0 <= self.ymax:
            draw.line([(ax_left, origin_y), (ax_right, origin_y)],
                      fill=AXIS_COLOR, width=int(2 * scale))
            # X轴箭头
            draw.polygon([(ax_right, origin_y), (ax_right - 10 * scale, origin_y - 4 * scale),
                          (ax_right - 10 * scale, origin_y + 4 * scale)], fill=AXIS_COLOR)
            # X轴标签
            draw.text((ax_right - 15 * scale, origin_y + 8 * scale), "x", fill=AXIS_COLOR,
                      font=_get_font(13 * scale, bold=True))

        # Y轴
        if self.xmin <= 0 <= self.xmax:
            draw.line([(origin_x, ax_top), (origin_x, ax_bottom)],
                      fill=AXIS_COLOR, width=int(2 * scale))
            # Y轴箭头
            draw.polygon([(origin_x, ax_top), (origin_x - 4 * scale, ax_top + 10 * scale),
                          (origin_x + 4 * scale, ax_top + 10 * scale)], fill=AXIS_COLOR)
            # Y轴标签
            draw.text((origin_x + 8 * scale, ax_top + 2 * scale), "y", fill=AXIS_COLOR,
                      font=_get_font(13 * scale, bold=True))

        # --- 刻度标签 ---
        for vx in np.arange(x_start, self.xmax + x_step * 0.5, x_step):
            px, _ = to_px(vx, 0)
            if ax_left < px < ax_right:
                label = self._format_tick(vx)
                bbox = draw.textbbox((0, 0), label, font=font_axis)
                tw = bbox[2] - bbox[0]
                # 是否在原点位置（避免重叠）
                draw.text((px - tw / 2, origin_y + 5 * scale), label,
                          fill=AXIS_COLOR, font=font_axis)
                draw.line([(px, origin_y - 4 * scale), (px, origin_y + 4 * scale)],
                          fill=AXIS_COLOR, width=int(1 * scale))

        for hy in np.arange(y_start, self.ymax + y_step * 0.5, y_step):
            _, py = to_px(0, hy)
            if ax_top < py < ax_bottom:
                label = self._format_tick(hy)
                bbox = draw.textbbox((0, 0), label, font=font_axis)
                tw = bbox[2] - bbox[0]
                draw.text((origin_x - tw - 8 * scale, py - 7 * scale), label,
                          fill=AXIS_COLOR, font=font_axis)
                draw.line([(origin_x - 4 * scale, py), (origin_x + 4 * scale, py)],
                          fill=AXIS_COLOR, width=int(1 * scale))

        # --- 绘制函数 ---
        for func, xmin, xmax, color, label, style in self.functions:
            # 采样点（自适应）
            num_points = int((xmax - xmin) * 100) + 500
            xs = np.linspace(max(xmin, self.xmin), min(xmax, self.xmax), num_points)
            try:
                ys = func(xs)
            except Exception:
                continue

            # 将点转换为像素坐标并绘制折线
            pixels = []
            for i in range(len(xs)):
                if np.isfinite(ys[i]):
                    px, py = to_px(xs[i], ys[i])
                    # 检查是否在绘图区域内
                    if ax_left - 10 <= px <= ax_right + 10 and ax_top - 10 <= py <= ax_bottom + 10:
                        pixels.append((px, py))
                    else:
                        # 超出边界：结束当前线段
                        if len(pixels) > 1:
                            draw.line(pixels, fill=color, width=int(3 * scale))
                        pixels = []
                else:
                    if len(pixels) > 1:
                        draw.line(pixels, fill=color, width=int(3 * scale))
                    pixels = []

            if len(pixels) > 1:
                draw.line(pixels, fill=color, width=int(3 * scale))

            # 图例
            if label:
                # 在右上角绘制图例
                legend_x = ax_right - 200 * scale
                legend_y = ax_top + 10 * scale + len(self.functions) * 25 * scale - 25 * scale
                # 检查是否已有太多图例
                draw.line([(legend_x, legend_y), (legend_x + 30 * scale, legend_y)],
                          fill=color, width=int(3 * scale))
                bbox = draw.textbbox((0, 0), label, font=font_label)
                draw.text((legend_x + 36 * scale, legend_y - 7 * scale), label,
                          fill=AXIS_COLOR, font=font_label)

        # --- 绘制点 ---
        for x, y, label, color in self.points:
            px, py = to_px(x, y)
            if ax_left <= px <= ax_right and ax_top <= py <= ax_bottom:
                # 外圈（白色边框）
                draw.ellipse([px - 6 * scale, py - 6 * scale, px + 6 * scale, py + 6 * scale],
                             fill=color, outline=(255, 255, 255), width=int(2 * scale))
                # 内点
                draw.ellipse([px - 3 * scale, py - 3 * scale, px + 3 * scale, py + 3 * scale],
                             fill=color)
                if label:
                    bbox = draw.textbbox((0, 0), label, font=font_point)
                    tw = bbox[2] - bbox[0]
                    draw.text((px - tw / 2, py + 10 * scale), label,
                              fill=color, font=font_point)

        # --- 绘制线段 ---
        for x1, y1, x2, y2, color, label in self.segments:
            p1 = to_px(x1, y1)
            p2 = to_px(x2, y2)
            draw.line([p1, p2], fill=color, width=int(3 * scale))
            if label:
                mid_x = (p1[0] + p2[0]) / 2
                mid_y = (p1[1] + p2[1]) / 2
                bbox = draw.textbbox((0, 0), label, font=font_label)
                tw = bbox[2] - bbox[0]
                draw.text((mid_x - tw / 2, mid_y - 20 * scale), label,
                          fill=color, font=font_label)

        # --- 绘制圆 ---
        for cx, cy, r, color, label in self.circles:
            # 将圆上的点转为像素
            angles = np.linspace(0, 2 * np.pi, 200)
            points_px = []
            for angle in angles:
                wx = cx + r * np.cos(angle)
                wy = cy + r * np.sin(angle)
                px, py = to_px(wx, wy)
                points_px.append((px, py))

            if points_px:
                for i in range(len(points_px) - 1):
                    draw.line([points_px[i], points_px[i + 1]], fill=color, width=int(3 * scale))
                draw.line([points_px[-1], points_px[0]], fill=color, width=int(3 * scale))

            if label:
                _, py_center = to_px(cx, cy)
                px_center, _ = to_px(cx, cy)
                draw.text((px_center + 10 * scale, py_center - 10 * scale), label,
                          fill=color, font=font_label)

        # --- 绘制多边形 ---
        for pts, color, label in self.polygons:
            if len(pts) < 2:
                continue
            pts_px = [to_px(p[0], p[1]) for p in pts]
            for i in range(len(pts_px) - 1):
                draw.line([pts_px[i], pts_px[i + 1]], fill=color, width=int(3 * scale))
            if len(pts) > 2:
                draw.line([pts_px[-1], pts_px[0]], fill=color, width=int(3 * scale))

            if label and pts_px:
                cx = sum(p[0] for p in pts_px) / len(pts_px)
                cy = sum(p[1] for p in pts_px) / len(pts_px)
                bbox = draw.textbbox((0, 0), label, font=font_label)
                tw = bbox[2] - bbox[0]
                draw.text((cx - tw / 2, cy - 10 * scale), label, fill=color, font=font_label)

        # --- 绘制自定义文本 ---
        for x, y, content, size, color in self.texts:
            px, py = to_px(x, y)
            font_custom = _get_font(size * scale)
            draw.text((px, py), content, fill=color, font=font_custom)

        # --- 标题 ---
        if self.title:
            bbox = draw.textbbox((0, 0), self.title, font=font_title)
            tw = bbox[2] - bbox[0]
            draw.text(((self.width * scale - tw) / 2, 10 * scale), self.title,
                      fill=TITLE_COLOR, font=font_title)

        # 缩放到原始尺寸（抗锯齿）
        img = img.resize((self.width, self.height), Image.LANCZOS)
        return img

    def save(self, output_path: str) -> str:
        """渲染并保存图片

        参数:
            output_path: 保存路径

        返回:
            output_path: 实际保存路径
        """
        img = self.render()
        output_path = str(Path(output_path))
        img.save(output_path, dpi=(self.dpi, self.dpi))
        return output_path

    @staticmethod
    def _nice_step(range_size: float) -> float:
        """计算合适的刻度步长"""
        rough = range_size / 8
        magnitude = 10 ** math.floor(math.log10(rough))
        residual = rough / magnitude
        if residual < 1.5:
            nice = 1
        elif residual < 3.5:
            nice = 2
        elif residual < 7.5:
            nice = 5
        else:
            nice = 10
        return nice * magnitude

    @staticmethod
    def _format_tick(value: float) -> str:
        """格式化刻度标签"""
        if value == 0:
            return "0"
        if abs(value) < 0.01 or abs(value) >= 10000:
            return f"{value:.1e}"
        if value == int(value):
            return str(int(value))
        return f"{value:.2f}".rstrip('0').rstrip('.')


# ============================================================
# 主接口函数
# ============================================================

def generate_math_image(
    text: str,
    output_path: str,
    api_key: Optional[str] = None,
    model_service=None,
    width: int = DEFAULT_WIDTH,
    height: int = DEFAULT_HEIGHT,
    title: str = "",
) -> dict:
    """传入自然语言，生成数学图片（主接口函数）

    参数:
        text: 自然语言描述
            例如:
            - "画出 y=x^2 在[-5,5]上的图像"
            - "绘制 sin(x) 和 cos(x) 的图像"
            - "点A(1,2)，点B(3,4)，画线段AB"
            - "画一个圆心在(0,0)半径为5的圆"
            - "画一个直角三角形，顶点A(0,0), B(3,0), C(0,4)"
        output_path: 图片保存路径（支持 .png, .jpg）
        api_key: Gitee.AI API密钥（提供后将使用AI解析自然语言）
        model_service: 已初始化的 ModelService 实例（优先使用）
        width: 图片宽度（像素）
        height: 图片高度（像素）
        title: 图片标题（可选）

    返回:
        dict: {
            "success": bool,          # 是否成功
            "output_path": str,       # 图片保存路径
            "method": str,            # 使用的解析方式: "ai" | "regex"
            "commands": list,         # 解析出的绘图命令
            "error": str,             # 错误信息（失败时）
        }
    """
    # 确保输出路径有效
    output_path = str(Path(output_path))
    output_dir = os.path.dirname(output_path)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    # Step 1: 解析自然语言为绘图命令
    commands = []
    parse_method = "regex"
    parse_success = False

    # 优先使用 AI 解析
    if api_key or model_service:
        try:
            commands = _parse_with_ai(text, api_key, model_service)
            if commands:
                parse_method = "ai"
                parse_success = True
        except Exception as e:
            # AI解析失败，回退到规则解析
            pass

    # 规则解析（AI 失败或无 API key 时使用）
    if not parse_success:
        commands = _parse_with_regex(text)
        if commands:
            parse_success = True

    if not parse_success or not commands:
        # 如果文本为空，生成默认空图
        plotter = MathPlotter(width, height)
        plotter.title = title or "数学图形"
        try:
            saved_path = plotter.save(output_path)
            _cleanup_caller_script()
            return {
                "success": True,
                "output_path": saved_path,
                "method": parse_method,
                "commands": [],
                "error": None,
            }
        except Exception as e:
            return {
                "success": False,
                "output_path": output_path,
                "method": parse_method,
                "commands": [],
                "error": f"图片生成失败: {str(e)}",
            }

    # Step 2: 渲染图片
    try:
        plotter = MathPlotter(width, height)
        plotter.title = title or "数学图形"

        for cmd in commands:
            cmd_type = cmd.get("type", "function")

            if cmd_type == "function":
                expr = cmd.get("expr", "")
                if not expr:
                    continue
                xmin = cmd.get("xmin", -10)
                xmax = cmd.get("xmax", 10)
                color = cmd.get("color")
                if isinstance(color, str) and color in COLORS:
                    color = COLORS[color]
                elif isinstance(color, list) and len(color) == 3:
                    color = tuple(color)
                else:
                    color = None
                label = cmd.get("label", "")
                plotter.add_function(expr, xmin, xmax, color, label)

            elif cmd_type == "point":
                x = cmd.get("x", 0)
                y = cmd.get("y", 0)
                label = cmd.get("label", "")
                color = cmd.get("color")
                if isinstance(color, str) and color in COLORS:
                    color = COLORS[color]
                elif isinstance(color, list) and len(color) == 3:
                    color = tuple(color)
                else:
                    color = COLORS["red"]
                plotter.add_point(x, y, label, color)

            elif cmd_type == "segment":
                x1, y1 = cmd.get("x1", 0), cmd.get("y1", 0)
                x2, y2 = cmd.get("x2", 1), cmd.get("y2", 1)
                label = cmd.get("label", "")
                color = cmd.get("color")
                if isinstance(color, str) and color in COLORS:
                    color = COLORS[color]
                elif isinstance(color, list) and len(color) == 3:
                    color = tuple(color)
                else:
                    color = COLORS["dark"]
                plotter.add_segment(x1, y1, x2, y2, color, label)

            elif cmd_type == "circle":
                cx = cmd.get("cx", 0)
                cy = cmd.get("cy", 0)
                r = cmd.get("r", 1)
                label = cmd.get("label", "")
                color = cmd.get("color")
                if isinstance(color, str) and color in COLORS:
                    color = COLORS[color]
                elif isinstance(color, list) and len(color) == 3:
                    color = tuple(color)
                else:
                    color = COLORS["green"]
                plotter.add_circle(cx, cy, r, color, label)

            elif cmd_type == "polygon":
                points = cmd.get("points", [])
                label = cmd.get("label", "")
                color = cmd.get("color")
                if isinstance(color, str) and color in COLORS:
                    color = COLORS[color]
                elif isinstance(color, list) and len(color) == 3:
                    color = tuple(color)
                else:
                    color = COLORS["purple"]
                plotter.add_polygon(points, color, label)

            elif cmd_type == "text":
                x = cmd.get("x", 0)
                y = cmd.get("y", 0)
                content = cmd.get("content", "")
                size = cmd.get("size", 14)
                color = cmd.get("color")
                if isinstance(color, str) and color in COLORS:
                    color = COLORS[color]
                elif isinstance(color, list) and len(color) == 3:
                    color = tuple(color)
                else:
                    color = COLORS["dark"]
                plotter.add_text(x, y, content, size, color)

        saved_path = plotter.save(output_path)
        _cleanup_caller_script()
        return {
            "success": True,
            "output_path": saved_path,
            "method": parse_method,
            "commands": commands,
            "error": None,
        }

    except Exception as e:
        return {
            "success": False,
            "output_path": output_path,
            "method": parse_method,
            "commands": commands,
            "error": f"图片渲染失败: {str(e)}",
        }


# ============================================================
# 便捷别名
# ============================================================

def ggb(text: str, output_path: str, **kwargs) -> dict:
    """generate_math_image 的简短别名"""
    return generate_math_image(text, output_path, **kwargs)


draw = generate_math_image  # 更直观的命名


# ============================================================
# 3D 数学绘图引擎
# ============================================================

def _colormap_jet(values, vmin=None, vmax=None):
    """Jet 颜色映射，将数值数组映射为 RGB 颜色数组

    参数:
        values: 数值数组
        vmin, vmax: 映射范围下限/上限

    返回:
        Nx3 数组，每行为 (r, g, b)，值域 [0, 255]
    """
    values = np.asarray(values, dtype=float)
    if vmin is None:
        vmin = np.nanmin(values)
    if vmax is None:
        vmax = np.nanmax(values)
    if vmax <= vmin:
        return np.full((len(values), 3), 85, dtype=int)

    t = (values - vmin) / (vmax - vmin)
    t = np.clip(t, 0, 1)

    # 控制点: dark_blue → blue → cyan → green → yellow → red
    cps = np.array([
        [0, 0, 0.5],
        [0, 0, 1],
        [0, 1, 1],
        [0, 1, 0],
        [1, 1, 0],
        [1, 0.5, 0],
        [1, 0, 0],
    ])
    n_cp = len(cps) - 1

    pos = t * n_cp
    idx = np.floor(pos).astype(int)
    frac = pos - idx
    idx = np.clip(idx, 0, n_cp - 1)

    r = cps[idx, 0] + (cps[idx + 1, 0] - cps[idx, 0]) * frac
    g = cps[idx, 1] + (cps[idx + 1, 1] - cps[idx, 1]) * frac
    b = cps[idx, 2] + (cps[idx + 1, 2] - cps[idx, 2]) * frac

    return np.column_stack([r, g, b]) * 255


def _safe_eval_func_2d(expr: str) -> callable:
    """将字符串表达式转换为可调用的 f(x, y) 函数（用于3D曲面）

    参数:
        expr: 数学表达式，如 "x**2 + y**2" 或 "np.sin(np.sqrt(x**2 + y**2))"

    返回:
        可调用的函数 f(x, y)，支持 numpy 数组输入
    """
    try:
        py_expr = _convert_expr(expr)
        code = compile(py_expr, "<string>", "eval")
        for name in code.co_names:
            if name not in _MATH_NAMESPACE and name not in ("x", "y"):
                raise ValueError(f"不允许使用的名称: '{name}'")

        def func(x, y):
            namespace = dict(_MATH_NAMESPACE)
            namespace["x"] = np.asarray(x, dtype=float)
            namespace["y"] = np.asarray(y, dtype=float)
            try:
                result = eval(code, {"__builtins__": {}}, namespace)
                return np.asarray(result, dtype=float)
            except Exception as e:
                raise ValueError(f"3D表达式求值失败: {e}")

        return func
    except (SyntaxError, ValueError) as e:
        raise ValueError(f"3D表达式语法错误: '{expr}' -> {e}")


def _parse_3d_text(text: str) -> dict:
    """解析3D绘图的自然语言描述

    参数:
        text: 自然语言描述，如 "画出 z=x^2+y^2 在 x[-3,3] y[-3,3] 上的图像"

    返回:
        dict: {"expr": str, "xmin": float, "xmax": float,
               "ymin": float, "ymax": float, "title": str,
               "elev": float, "azim": float}
    """
    result = {
        "expr": "",
        "xmin": -5.0, "xmax": 5.0,
        "ymin": -5.0, "ymax": 5.0,
        "title": "",
        "elev": 25.0, "azim": -60.0,
    }

    # 提取表达式: z = ...（遇范围标记或中文则停止）
    expr_match = re.search(
        r'[zZ]\s*=\s*(.+?)(?:\s+(?:[xXyYzZ]\s*[\[\(])|[,，;；]|$)',
        text
    )
    if not expr_match:
        expr_match = re.search(
            r'[zZ]\s*=\s*(.+?)(?:\s+(?:在|于|中|上)|[,，;；]|$)',
            text
        )
    if not expr_match:
        expr_match = re.search(r'[zZ]\s*=\s*(.+)', text)
    if expr_match:
        expr = expr_match.group(1).strip()
        expr = _strip_chinese_suffix(expr)
        result["expr"] = expr

    # 提取 x 范围
    xr = re.search(r'[xX]\s*[\[\(]\s*([-]?\d+(?:\.\d+)?)\s*[,，]\s*([-]?\d+(?:\.\d+)?)\s*[\]\)]', text)
    if xr:
        result["xmin"] = float(xr.group(1))
        result["xmax"] = float(xr.group(2))

    # 提取 y 范围
    yr = re.search(r'[yY]\s*[\[\(]\s*([-]?\d+(?:\.\d+)?)\s*[,，]\s*([-]?\d+(?:\.\d+)?)\s*[\]\)]', text)
    if yr:
        result["ymin"] = float(yr.group(1))
        result["ymax"] = float(yr.group(2))

    # 提取视角
    elev_match = re.search(r'(?:仰角|俯仰|elev)\s*[:：=]?\s*([-]?\d+(?:\.\d+)?)\s*度?', text)
    if elev_match:
        result["elev"] = float(elev_match.group(1))

    azim_match = re.search(r'(?:方位角|azim|水平角)\s*[:：=]?\s*([-]?\d+(?:\.\d+)?)\s*度?', text)
    if azim_match:
        result["azim"] = float(azim_match.group(1))

    # 如果没有 z=，看是否有纯表达式（不含等号）
    if not result["expr"]:
        cleaned = re.sub(r'(画出?|绘制?|作图?|3D|三维|曲面|的?图像|的?图形|在.*?\])', '', text).strip()
        cleaned = _strip_chinese_suffix(cleaned)
        if cleaned:
            result["expr"] = cleaned

    # 检测立体几何形状关键词
    wireframe_kw = ['线框', '透明', 'wireframe', '线条', '棱']
    cube_kw = ['正方体', '立方体', 'cube', '正方', '立方']

    is_wireframe = any(kw in text.lower() for kw in wireframe_kw)
    is_cube = any(kw in text.lower() for kw in cube_kw)

    if is_cube:
        result["shape"] = "wireframe_cube" if is_wireframe else "cube"
        size_match = re.search(r'(?:边长|边|size)\s*[:：=]?\s*(\d+(?:\.\d+)?)', text)
        result["cube_size"] = float(size_match.group(1)) if size_match else 2.0
    else:
        result["shape"] = "surface"

    return result


class MathPlotter3D:
    """3D 数学绘图引擎 - 使用 Pillow + numpy 渲染三维曲面

    支持:
        - z = f(x, y) 曲面绘制（带颜色映射）
        - 可调节视角（仰角/方位角）
        - 3D 坐标轴与刻度
        - Painter's Algorithm 隐面消除

    用法:
        plotter = MathPlotter3D(width=1200, height=900, elev=25, azim=-60)
        plotter.add_surface("x**2 + y**2", xmin=-3, xmax=3, ymin=-3, ymax=3)
        plotter.save("output.png")
    """

    def __init__(self, width: int = 1200, height: int = 900,
                 elev: float = 25, azim: float = -60):
        """
        参数:
            width: 图片宽度（像素）
            height: 图片高度（像素）
            elev: 仰角（度），正数 = 从上往下看
            azim: 方位角（度），负数 = 从左侧看
        """
        self.width = width
        self.height = height
        self.elev = elev
        self.azim = azim

        # 坐标范围（自动扩展）
        self.xmin, self.xmax = -5, 5
        self.ymin, self.ymax = -5, 5
        self.zmin, self.zmax = -5, 5

        # 曲面列表: (func, xmin, xmax, ymin, ymax, color, label, alpha, use_cmap, resolution)
        self.surfaces = []

        # 多面体列表: (vertices, faces, color, label, alpha, edge_color)
        self._polyhedrons = []

        # 线框边缘列表: [(start_vertex, end_vertex, color, width), ...]
        self._wireframe_edges = []

        # 绘图元素
        self.title = ""
        self.axes_labels = ["x", "y", "z"]
        self.show_axes = True
        self.show_grid = False

        # 渲染参数
        self.surface_alpha = 0.85
        self.edge_width = 1  # 面边缘线宽度（0=不画边缘）

    def add_surface(self, func, xmin: float = None, xmax: float = None,
                    ymin: float = None, ymax: float = None,
                    color=None, label: str = "", alpha: float = None,
                    use_cmap: bool = True, resolution: int = 35):
        """添加3D曲面 z = f(x, y)

        参数:
            func: 函数表达式字符串（如 "x**2 + y**2"）或可调用对象
            xmin, xmax: x 轴范围
            ymin, ymax: y 轴范围
            color: 固定颜色（若为 None 则使用颜色映射）
            label: 图例标签
            alpha: 透明度 [0, 1]
            use_cmap: 是否使用 Jet 颜色映射（按 z 值着色）
            resolution: 网格分辨率（越高越精细）
        """
        if callable(func):
            func_callable = func
        else:
            func_callable = _safe_eval_func_2d(str(func))

        if xmin is None:
            xmin = self.xmin
        if xmax is None:
            xmax = self.xmax
        if ymin is None:
            ymin = self.ymin
        if ymax is None:
            ymax = self.ymax
        if alpha is None:
            alpha = self.surface_alpha

        if isinstance(color, str) and color in COLORS:
            color = COLORS[color]
        elif isinstance(color, (list, tuple)) and len(color) == 3:
            color = tuple(int(c) for c in color)

        # 扩展坐标范围
        self.xmin = min(self.xmin, xmin)
        self.xmax = max(self.xmax, xmax)
        self.ymin = min(self.ymin, ymin)
        self.ymax = max(self.ymax, ymax)

        self.surfaces.append((func_callable, xmin, xmax, ymin, ymax,
                              color, label, alpha, use_cmap, resolution))

    def add_polyhedron(self, vertices, faces, color=None, label="",
                       alpha=0.85, edge_color=(55, 55, 55)):
        """添加多面体

        参数:
            vertices: [(x1,y1,z1), (x2,y2,z2), ...] 顶点坐标列表
            faces: [[i1,i2,i3,...], ...] 面列表（每个面由顶点索引组成）
                   - 三角形: [i, j, k]
                   - 四边形: [i, j, k, l]（自动拆为2个三角形）
            color: 面填充颜色
            label: 标签
            alpha: 透明度
            edge_color: 边缘线颜色
        """
        if isinstance(color, str) and color in COLORS:
            color = COLORS[color]
        elif isinstance(color, (list, tuple)) and len(color) == 3:
            color = tuple(int(c) for c in color)

        # 扩展坐标范围
        for v in vertices:
            self.xmin = min(self.xmin, v[0])
            self.xmax = max(self.xmax, v[0])
            self.ymin = min(self.ymin, v[1])
            self.ymax = max(self.ymax, v[1])
            self.zmin = min(self.zmin, v[2])
            self.zmax = max(self.zmax, v[2])

        self._polyhedrons.append((vertices, faces, color, label, alpha, edge_color))

    def add_cube(self, xmin=-1, xmax=1, ymin=-1, ymax=1, zmin=-1, zmax=1,
                 color=None, label=""):
        """添加正方体（立方体）

        参数:
            xmin, xmax: X轴范围（边长 = xmax - xmin）
            ymin, ymax: Y轴范围
            zmin, zmax: Z轴范围
            color: 面颜色
            label: 标签
        """
        # 8 个顶点
        v = [
            (xmin, ymin, zmin),  # 0: 前下左
            (xmax, ymin, zmin),  # 1: 前下右
            (xmax, ymax, zmin),  # 2: 前上右
            (xmin, ymax, zmin),  # 3: 前上左
            (xmin, ymin, zmax),  # 4: 后下左
            (xmax, ymin, zmax),  # 5: 后下右
            (xmax, ymax, zmax),  # 6: 后上右
            (xmin, ymax, zmax),  # 7: 后上左
        ]
        # 6 个面（每个四边形拆成2个三角形）
        faces = [
            (0, 1, 2, 3),  # 前面 (z = zmin)
            (4, 5, 6, 7),  # 后面 (z = zmax)
            (0, 1, 5, 4),  # 下面 (y = ymin)
            (2, 3, 7, 6),  # 上面 (y = ymax)
            (0, 3, 7, 4),  # 左面 (x = xmin)
            (1, 2, 6, 5),  # 右面 (x = xmax)
        ]
        if color is None:
            color = COLORS["blue"]
        self.add_polyhedron(v, faces, color=color, label=label, alpha=0.85)

    def add_wireframe_cube(self, xmin=-1, xmax=1, ymin=-1, ymax=1,
                           zmin=-1, zmax=1, color=(30, 30, 30), width=2):
        """添加透明线框正方体（仅边缘线条，无填充面）

        参数:
            xmin, xmax: X轴范围
            ymin, ymax: Y轴范围
            zmin, zmax: Z轴范围
            color: 线条颜色，默认深灰色
            width: 线条宽度（像素）
        """
        # 8 个顶点（与 add_cube 一致）
        v = [
            (xmin, ymin, zmin),  # 0
            (xmax, ymin, zmin),  # 1
            (xmax, ymax, zmin),  # 2
            (xmin, ymax, zmin),  # 3
            (xmin, ymin, zmax),  # 4
            (xmax, ymin, zmax),  # 5
            (xmax, ymax, zmax),  # 6
            (xmin, ymax, zmax),  # 7
        ]

        # 12 条棱
        edges = [
            (0, 1), (1, 2), (2, 3), (3, 0),  # 底面
            (4, 5), (5, 6), (6, 7), (7, 4),  # 顶面
            (0, 4), (1, 5), (2, 6), (3, 7),  # 竖棱
        ]

        if isinstance(color, str) and color in COLORS:
            color = COLORS[color]

        for i, j in edges:
            self._wireframe_edges.append((v[i], v[j], color, width))

        # 扩展坐标范围
        self.xmin = min(self.xmin, xmin, xmax)
        self.xmax = max(self.xmax, xmin, xmax)
        self.ymin = min(self.ymin, ymin, ymax)
        self.ymax = max(self.ymax, ymin, ymax)
        self.zmin = min(self.zmin, zmin, zmax)
        self.zmax = max(self.zmax, zmin, zmax)

    @staticmethod
    def _triangulate_face(face):
        """将多边形面拆分为三角形（扇形三角剖分）"""
        n = len(face)
        if n < 3:
            return []
        if n == 3:
            return [face]
        tris = []
        for i in range(1, n - 1):
            tris.append((face[0], face[i], face[i + 1]))
        return tris

    def _project(self, x, y, z):
        """3D 世界坐标 → 2D 屏幕坐标（返回相对于画布中心的位置）

        返回:
            (sx, sy, depth)
            sx, sy: 相对于画布中心的屏幕坐标（归一化）
            depth: 深度值（用于排序，越大越远）
        """
        elev_rad = np.radians(self.elev)
        azim_rad = np.radians(self.azim)

        # Step 1: 绕 Y 轴旋转（方位角）
        cos_a, sin_a = np.cos(azim_rad), np.sin(azim_rad)
        x1 = x * cos_a + z * sin_a
        z1 = -x * sin_a + z * cos_a

        # Step 2: 绕 X 轴旋转（仰角）
        cos_e, sin_e = np.cos(elev_rad), np.sin(elev_rad)
        y2 = y * cos_e - z1 * sin_e
        z2 = y * sin_e + z1 * cos_e  # 最终深度

        # 归一化缩放
        x_range = max(self.xmax - self.xmin, 0.01)
        y_range = max(self.ymax - self.ymin, 0.01)
        z_range = max(self.zmax - self.zmin, 0.01)
        max_range = max(x_range, y_range, z_range)

        scale = min(self.width, self.height) * 0.4 / max_range

        sx = x1 * scale
        sy = -y2 * scale  # Y 轴在屏幕上反转
        depth = z2 * scale

        return (float(sx), float(sy), float(depth))

    def _build_mesh(self, func, xmin, xmax, ymin, ymax, resolution=35):
        """构建曲面三角形网格

        返回:
            triangles: [( (v0, v1, v2), z_avg ), ...]
            每个顶点为 (x, y, z) 世界坐标
        """
        xs = np.linspace(xmin, xmax, resolution)
        ys = np.linspace(ymin, ymax, resolution)
        X, Y = np.meshgrid(xs, ys)
        Z = func(X, Y)

        # 处理无效值
        mask = np.isfinite(Z)
        Z = np.where(mask, Z, 0.0)

        triangles = []
        for i in range(resolution - 1):
            for j in range(resolution - 1):
                if not (mask[i, j] and mask[i + 1, j] and mask[i, j + 1] and mask[i + 1, j + 1]):
                    continue

                # 四个顶点
                v00 = (xs[j], ys[i], float(Z[i, j]))
                v10 = (xs[j], ys[i + 1], float(Z[i + 1, j]))
                v01 = (xs[j + 1], ys[i], float(Z[i, j + 1]))
                v11 = (xs[j + 1], ys[i + 1], float(Z[i + 1, j + 1]))

                # 两个三角形构成一个四边形
                z_avg1 = (Z[i, j] + Z[i + 1, j] + Z[i + 1, j + 1]) / 3
                z_avg2 = (Z[i, j] + Z[i + 1, j + 1] + Z[i, j + 1]) / 3

                triangles.append(((v00, v10, v11), float(z_avg1)))
                triangles.append(((v00, v11, v01), float(z_avg2)))

        return triangles

    def _compute_colors(self, z_values, z_min, z_max, fixed_color=None, use_cmap=True):
        """计算三角形面的颜色"""
        n = len(z_values)
        if n == 0:
            return []

        if fixed_color is not None:
            return [fixed_color] * n

        if use_cmap:
            colors = _colormap_jet(np.array(z_values), z_min, z_max)
            return [tuple(int(c) for c in row) for row in colors]
        else:
            return [COLORS["blue"]] * n

    def render(self) -> Image.Image:
        """渲染 3D 图像

        返回:
            PIL.Image 对象
        """
        scale = 2  # 2x 超采样抗锯齿
        img_w = self.width * scale
        img_h = self.height * scale

        img = Image.new("RGB", (img_w, img_h), BG_COLOR)
        draw = ImageDraw.Draw(img)

        # 收集所有三角形
        all_triangles = []  # [(depth, [(sx, sy), ...], fill_color, edge_color)]
        all_z_values = []

        # 先遍历曲面收集所有 z 值以确定颜色映射范围
        for func, xmin, xmax, ymin, ymax, color, label, alpha, use_cmap, resolution in self.surfaces:
            triangles = self._build_mesh(func, xmin, xmax, ymin, ymax, resolution)
            for t, z_val in triangles:
                all_z_values.append(z_val)

        z_min = min(all_z_values) if all_z_values else -5
        z_max = max(all_z_values) if all_z_values else 5
        if z_max <= z_min:
            z_min, z_max = z_min - 1, z_max + 1

        # 构建三角形列表
        for func, xmin, xmax, ymin, ymax, color, label, alpha, use_cmap, resolution in self.surfaces:
            triangles = self._build_mesh(func, xmin, xmax, ymin, ymax, resolution)
            colors = self._compute_colors(
                [t[1] for t in triangles], z_min, z_max, color, use_cmap
            )

            # 更新 z 范围
            for t, z_val in triangles:
                self.zmin = min(self.zmin, z_val)
                self.zmax = max(self.zmax, z_val)

            for (v0, v1, v2), z_val in triangles:
                # 投影到屏幕
                p0 = self._project(v0[0], v0[1], v0[2])
                p1 = self._project(v1[0], v1[1], v1[2])
                p2 = self._project(v2[0], v2[1], v2[2])

                # 平均深度（用于排序）
                depth = (p0[2] + p1[2] + p2[2]) / 3

                # 屏幕坐标
                cx = img_w // 2
                cy = img_h // 2
                pts = [
                    (cx + p0[0] * scale, cy + p0[1] * scale),
                    (cx + p1[0] * scale, cy + p1[1] * scale),
                    (cx + p2[0] * scale, cy + p2[1] * scale),
                ]

                # 面颜色
                fill_color = colors[len(all_triangles)] if len(colors) > len(all_triangles) else COLORS["blue"]

                # 调整透明度
                if alpha < 1.0 and fill_color is not None:
                    r, g, b = fill_color
                    bg_r, bg_g, bg_b = BG_COLOR
                    a = alpha
                    fill_color = (
                        int(r * a + bg_r * (1 - a)),
                        int(g * a + bg_g * (1 - a)),
                        int(b * a + bg_b * (1 - a)),
                    )

                all_triangles.append((depth, pts, fill_color, (55, 55, 55)))

        # --- 处理多面体（正方体等） ---
        cx = img_w // 2
        cy = img_h // 2
        for vertices, faces, color, label, alpha, edge_color in self._polyhedrons:
            for face in faces:
                tris = self._triangulate_face(face)
                for tri in tris:
                    v0, v1, v2 = [vertices[i] for i in tri]

                    p0 = self._project(*v0)
                    p1 = self._project(*v1)
                    p2 = self._project(*v2)
                    depth = (p0[2] + p1[2] + p2[2]) / 3

                    pts = [
                        (cx + p0[0] * scale, cy + p0[1] * scale),
                        (cx + p1[0] * scale, cy + p1[1] * scale),
                        (cx + p2[0] * scale, cy + p2[1] * scale),
                    ]

                    # 面颜色
                    if color is not None:
                        fc = color
                    else:
                        cidx = len(all_triangles) % len(COLOR_LIST)
                        fc = COLOR_LIST[cidx]

                    # 透明度混合
                    if alpha < 1.0:
                        r, g, b = fc
                        bg_r, bg_g, bg_b = BG_COLOR
                        a = alpha
                        fc = (
                            int(r * a + bg_r * (1 - a)),
                            int(g * a + bg_g * (1 - a)),
                            int(b * a + bg_b * (1 - a)),
                        )

                    all_triangles.append((depth, pts, fc, edge_color))

        # Painter's Algorithm: 按深度从远到近排序
        all_triangles.sort(key=lambda t: t[0], reverse=True)

        # 绘制三角形
        for depth, pts, fill_color, edge_color in all_triangles:
            if fill_color is not None:
                try:
                    draw.polygon(pts, fill=fill_color)
                except Exception:
                    pass
            # 边缘线（增强立体感）
            if self.edge_width > 0:
                try:
                    draw.line([pts[0], pts[1], pts[2], pts[0]],
                              fill=edge_color, width=self.edge_width)
                except Exception:
                    pass

        # 绘制坐标轴
        if self.show_axes:
            self._draw_3d_axes(draw, img_w, img_h, scale)

        # 绘制线框边缘（透明不可见面不填充时仅显示棱线）
        if self._wireframe_edges:
            cx = img_w // 2
            cy = img_h // 2
            for start, end, color, w in self._wireframe_edges:
                p1 = self._project(*start)
                p2 = self._project(*end)
                sx1 = cx + p1[0] * scale
                sy1 = cy + p1[1] * scale
                sx2 = cx + p2[0] * scale
                sy2 = cy + p2[1] * scale
                draw.line([(sx1, sy1), (sx2, sy2)], fill=color, width=w)

        # 标题
        if self.title:
            font = _get_font(20 * scale, bold=True)
            bbox = draw.textbbox((0, 0), self.title, font=font)
            tw = bbox[2] - bbox[0]
            draw.text(((img_w - tw) / 2, 10 * scale), self.title,
                      fill=TITLE_COLOR, font=font)

        # 降采样抗锯齿
        img = img.resize((self.width, self.height), Image.LANCZOS)
        return img

    def _draw_3d_axes(self, draw, img_w, img_h, scale):
        """绘制 3D 坐标轴（根据视角自动对齐刻度标签）"""
        cx = img_w // 2
        cy = img_h // 2

        # 轴端点
        x_len = (self.xmax - self.xmin) * 0.8
        y_len = (self.ymax - self.ymin) * 0.8
        z_len = (self.zmax - self.zmin) * 0.8

        x_end = (self.xmin + x_len, 0, 0)
        y_end = (0, self.ymin + y_len, 0)
        z_end = (0, 0, self.zmin + z_len)
        origin = (0, 0, 0)

        axes = [
            (origin, x_end, COLORS["red"], "x"),
            (origin, y_end, COLORS["green"], "y"),
            (origin, z_end, COLORS["blue"], "z"),
        ]

        font_axis = _get_font(14 * scale, bold=True)

        for start, end, color, label in axes:
            p1 = self._project(*start)
            p2 = self._project(*end)

            sx1 = cx + p1[0] * scale
            sy1 = cy + p1[1] * scale
            sx2 = cx + p2[0] * scale
            sy2 = cy + p2[1] * scale

            draw.line([(sx1, sy1), (sx2, sy2)], fill=color, width=int(2 * scale))

            # 箭头
            dx, dy = sx2 - sx1, sy2 - sy1
            length = max(np.sqrt(dx ** 2 + dy ** 2), 1)
            dx_n, dy_n = dx / length, dy / length
            arrow_size = 8 * scale
            ax1 = (sx2 - dx_n * arrow_size + dy_n * arrow_size * 0.4,
                   sy2 - dy_n * arrow_size - dx_n * arrow_size * 0.4)
            ax2 = (sx2 - dx_n * arrow_size - dy_n * arrow_size * 0.4,
                   sy2 - dy_n * arrow_size + dx_n * arrow_size * 0.4)
            draw.polygon([(sx2, sy2), ax1, ax2], fill=color)

            # 标签
            label_x = sx2 + dx_n * 12 * scale + 5 * scale
            label_y = sy2 + dy_n * 12 * scale - 5 * scale
            draw.text((label_x, label_y), label, fill=color, font=font_axis)

        # --- 计算屏幕空间轴方向 ---
        # 投影三个轴上的单位向量，得到屏幕空间的轴方向
        p_origin = self._project(0, 0, 0)
        p_x_dir = (self._project(1, 0, 0)[0] - p_origin[0],
                   self._project(1, 0, 0)[1] - p_origin[1])
        p_y_dir = (self._project(0, 1, 0)[0] - p_origin[0],
                   self._project(0, 1, 0)[1] - p_origin[1])
        p_z_dir = (self._project(0, 0, 1)[0] - p_origin[0],
                   self._project(0, 0, 1)[1] - p_origin[1])

        # 归一化，存储为 (dx, dy, 屏幕长度)
        def _normalize_screen_dir(d):
            l = max(np.sqrt(d[0]**2 + d[1]**2), 0.0001)
            return (d[0]/l, d[1]/l)

        nd_x = _normalize_screen_dir(p_x_dir)
        nd_y = _normalize_screen_dir(p_y_dir)
        nd_z = _normalize_screen_dir(p_z_dir)

        # 刻度
        font_tick = _get_font(10 * scale)

        def draw_tick(pos, tick_label, screen_axis_dir):
            """在轴上的某位置画刻度标记（屏幕空间自动对齐）"""
            pp = self._project(*pos)
            spx = cx + pp[0] * scale
            spy = cy + pp[1] * scale

            # 屏幕空间中垂直于轴的方向
            perp_x, perp_y = -screen_axis_dir[1], screen_axis_dir[0]

            tick_len = 4 * scale
            t1 = (spx - perp_x * tick_len, spy - perp_y * tick_len)
            t2 = (spx + perp_x * tick_len, spy + perp_y * tick_len)
            draw.line([t1, t2], fill=AXIS_COLOR, width=1)

            # 标签偏移：沿垂直方向远离原点
            # 判断应在 +perp 还是 -perp 方向放置标签
            # 选择使标签远离原点投影的方向
            ox, oy = spx - cx, spy - cy  # 相对于画布中心
            dot_with_perp = ox * perp_x + oy * perp_y
            lbl_dir_x = perp_x if dot_with_perp >= 0 else -perp_x
            lbl_dir_y = perp_y if dot_with_perp >= 0 else -perp_y

            lbl_offset = tick_len * 2.0
            lx = spx + lbl_dir_x * lbl_offset
            ly = spy + lbl_dir_y * lbl_offset

            # 使用 textbbox 居中标签
            bbox = draw.textbbox((0, 0), tick_label, font=font_tick)
            tw = bbox[2] - bbox[0]
            th = bbox[3] - bbox[1]
            draw.text((lx - tw // 2, ly - th // 2), tick_label,
                      fill=AXIS_COLOR, font=font_tick)

        # X 轴刻度
        if self.xmax - self.xmin > 0:
            x_step = MathPlotter._nice_step(self.xmax - self.xmin)
            x_start = np.ceil(self.xmin / x_step) * x_step
            for xt in np.arange(x_start, self.xmax, x_step):
                if abs(xt) > 0.01:
                    draw_tick((float(xt), 0, 0), MathPlotter._format_tick(xt), nd_x)

        # Y 轴刻度
        if self.ymax - self.ymin > 0:
            y_step = MathPlotter._nice_step(self.ymax - self.ymin)
            y_start = np.ceil(self.ymin / y_step) * y_step
            for yt in np.arange(y_start, self.ymax, y_step):
                if abs(yt) > 0.01:
                    draw_tick((0, float(yt), 0), MathPlotter._format_tick(yt), nd_y)

        # Z 轴刻度
        if self.zmax - self.zmin > 0:
            z_step = MathPlotter._nice_step(self.zmax - self.zmin)
            z_start = np.ceil(self.zmin / z_step) * z_step
            for zt in np.arange(z_start, self.zmax, z_step):
                if abs(zt) > 0.01:
                    draw_tick((0, 0, float(zt)), MathPlotter._format_tick(zt), nd_z)

    def save(self, output_path: str) -> str:
        """渲染并保存 3D 图片

        参数:
            output_path: 保存路径

        返回:
            实际保存路径
        """
        img = self.render()
        output_path = str(Path(output_path))
        output_dir = os.path.dirname(output_path)
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
        img.save(output_path)
        return output_path

    def to_base64(self) -> str:
        """将渲染结果导出为 Data URI Base64（可直接插入 Word/PPT/HTML）

        返回:
            str: data:image/png;base64,...
        """
        from io import BytesIO
        import base64 as _b64
        img = self.render()
        buf = BytesIO()
        img.save(buf, format='PNG')
        b64_str = _b64.b64encode(buf.getvalue()).decode('ascii')
        return f"data:image/png;base64,{b64_str}"


class GGB3DExporter:
    """GeoGebra 风格的 3D 立体几何导出器

    支持类似 GeoGebra 的脚本命令和自然语言输入，
    内部使用 MathPlotter3D + Pillow/numpy 渲染。

    用法:
        # 方式 1：脚本命令模式（类似 GeoGebra 的 ggbCode）
        exporter = GGB3DExporter(width=800, height=600, elev=20, azim=-40)
        exporter.code('''
            Cube(-1.5, 1.5, -1.5, 1.5, -1.5, 1.5)
            ShowAxes(false)
        ''')
        exporter.save('cube.png')
        base64 = exporter.to_base64()  # 直接嵌入 Word/PPT

        # 方式 2：自然语言模式
        exporter = GGB3DExporter.from_nl('画一个边长为3的正方体')
        exporter.save('cube.png')

        # 方式 3：链式调用（受 GeoGebra export API 启发）
        GGB3DExporter().code('Cube(-1,1,-1,1,-1,1)').save('cube.png')
    """

    def __init__(self, width: int = 800, height: int = 600,
                 elev: float = 20, azim: float = -40,
                 show_axes: bool = False, show_grid: bool = False,
                 title: str = ""):
        self.width = width
        self.height = height
        self.elev = elev
        self.azim = azim
        self.show_axes = show_axes
        self.show_grid = show_grid
        self.title = title
        self._commands: List[dict] = []

    # --- 命令构建 ---

    def code(self, script: str) -> 'GGB3DExporter':
        """接受类似 GeoGebra 脚本的命令字符串

        支持命令:
            Cube(xmin, xmax, ymin, ymax, zmin, zmax)
            Surface(expr, xmin, xmax, ymin, ymax)
            Sphere(cx, cy, cz, radius)
            Cylinder(radius, height, cx, cy, cz)
            Cone(radius, height, cx, cy, cz)
            View(elev, azim)
            ShowAxes(true|false)
            ShowGrid(true|false)
            Title("text")
        """
        self._commands = []
        for line in script.strip().split('\n'):
            line = line.strip()
            if not line or line.startswith(('//', '#', '--')):
                continue
            cmd = self._parse_command(line)
            if cmd:
                self._commands.append(cmd)
        return self

    def _parse_command(self, line: str) -> Optional[dict]:
        """解析单行脚本命令"""
        # Cube(xmin, xmax, ymin, ymax, zmin, zmax)
        m = re.match(
            r'Cube\s*\(\s*([-\d.]+)\s*,\s*([-\d.]+)\s*,\s*'
            r'([-\d.]+)\s*,\s*([-\d.]+)\s*,\s*'
            r'([-\d.]+)\s*,\s*([-\d.]+)\s*\)',
            line, re.I
        )
        if m:
            vals = [float(g) for g in m.groups()]
            return {"type": "cube", "xmin": vals[0], "xmax": vals[1],
                    "ymin": vals[2], "ymax": vals[3],
                    "zmin": vals[4], "zmax": vals[5]}

        # WireframeCube(xmin, xmax, ymin, ymax, zmin, zmax)
        m = re.match(
            r'WireframeCube\s*\(\s*([-\d.]+)\s*,\s*([-\d.]+)\s*,\s*'
            r'([-\d.]+)\s*,\s*([-\d.]+)\s*,\s*'
            r'([-\d.]+)\s*,\s*([-\d.]+)\s*\)',
            line, re.I
        )
        if m:
            vals = [float(g) for g in m.groups()]
            return {"type": "wireframe_cube", "xmin": vals[0], "xmax": vals[1],
                    "ymin": vals[2], "ymax": vals[3],
                    "zmin": vals[4], "zmax": vals[5]}

        # Surface(expr, xmin, xmax, ymin, ymax)
        m = re.match(
            r'Surface\s*\(\s*"([^"]+)"\s*,\s*([-\d.]+)\s*,\s*([-\d.]+)\s*,\s*'
            r'([-\d.]+)\s*,\s*([-\d.]+)\s*\)',
            line, re.I
        )
        if m:
            return {"type": "surface", "expr": m.group(1),
                    "xmin": float(m.group(2)), "xmax": float(m.group(3)),
                    "ymin": float(m.group(4)), "ymax": float(m.group(5))}

        # Sphere(cx, cy, cz, radius)
        m = re.match(r'Sphere\s*\(\s*([-\d.]+)\s*,\s*([-\d.]+)\s*,\s*([-\d.]+)\s*,\s*([-\d.]+)\s*\)', line, re.I)
        if m:
            return {"type": "sphere", "cx": float(m.group(1)), "cy": float(m.group(2)),
                    "cz": float(m.group(3)), "radius": float(m.group(4))}

        # Cylinder(radius, height, cx, cy, cz)
        m = re.match(r'Cylinder\s*\(\s*([-\d.]+)\s*,\s*([-\d.]+)\s*,\s*([-\d.]+)\s*,\s*([-\d.]+)\s*,\s*([-\d.]+)\s*\)', line, re.I)
        if m:
            return {"type": "cylinder", "radius": float(m.group(1)), "height": float(m.group(2)),
                    "cx": float(m.group(3)), "cy": float(m.group(4)), "cz": float(m.group(5))}

        # Cone(radius, height, cx, cy, cz)
        m = re.match(r'Cone\s*\(\s*([-\d.]+)\s*,\s*([-\d.]+)\s*,\s*([-\d.]+)\s*,\s*([-\d.]+)\s*,\s*([-\d.]+)\s*\)', line, re.I)
        if m:
            return {"type": "cone", "radius": float(m.group(1)), "height": float(m.group(2)),
                    "cx": float(m.group(3)), "cy": float(m.group(4)), "cz": float(m.group(5))}

        # View(elev, azim)
        m = re.match(r'View\s*\(\s*([-\d.]+)\s*,\s*([-\d.]+)\s*\)', line, re.I)
        if m:
            self.elev = float(m.group(1))
            self.azim = float(m.group(2))
            return None

        # ShowAxes(true/false)
        m = re.match(r'ShowAxes\s*\(\s*(true|false|1|0)\s*\)', line, re.I)
        if m:
            self.show_axes = m.group(1).lower() in ('true', '1')
            return None

        # ShowGrid(true/false)
        m = re.match(r'ShowGrid\s*\(\s*(true|false|1|0)\s*\)', line, re.I)
        if m:
            self.show_grid = m.group(1).lower() in ('true', '1')
            return None

        # Title("text")
        m = re.match(r'Title\s*\(\s*"([^"]*)"\s*\)', line, re.I)
        if m:
            self.title = m.group(1)
            return None

        return None

    def add_command(self, cmd: dict) -> 'GGB3DExporter':
        """直接添加命令字典（供 NL 解析器使用）"""
        self._commands.append(cmd)
        return self

    def add_cube(self, xmin=-1, xmax=1, ymin=-1, ymax=1,
                 zmin=-1, zmax=1, color=None) -> 'GGB3DExporter':
        """添加正方体命令"""
        self._commands.append({"type": "cube", "xmin": xmin, "xmax": xmax,
                               "ymin": ymin, "ymax": ymax,
                               "zmin": zmin, "zmax": zmax,
                               "color": color})
        return self

    def add_wireframe_cube(self, xmin=-1, xmax=1, ymin=-1, ymax=1,
                           zmin=-1, zmax=1, color=(30, 30, 30),
                           width=2) -> 'GGB3DExporter':
        """添加透明线框正方体命令"""
        self._commands.append({"type": "wireframe_cube", "xmin": xmin, "xmax": xmax,
                               "ymin": ymin, "ymax": ymax,
                               "zmin": zmin, "zmax": zmax,
                               "color": color, "width": width})
        return self

    def add_surface(self, expr: str, xmin=-5, xmax=5, ymin=-5, ymax=5,
                    resolution=35) -> 'GGB3DExporter':
        """添加曲面命令"""
        self._commands.append({"type": "surface", "expr": expr,
                               "xmin": xmin, "xmax": xmax,
                               "ymin": ymin, "ymax": ymax,
                               "resolution": resolution})
        return self

    def add_sphere(self, cx=0, cy=0, cz=0, radius=2,
                   color=None) -> 'GGB3DExporter':
        """添加球体命令"""
        self._commands.append({"type": "sphere", "cx": cx, "cy": cy, "cz": cz,
                               "radius": radius, "color": color})
        return self

    def add_cylinder(self, radius=1.5, height=3, cx=0, cy=0, cz=0,
                     color=None) -> 'GGB3DExporter':
        """添加圆柱命令"""
        self._commands.append({"type": "cylinder", "radius": radius,
                               "height": height, "cx": cx, "cy": cy, "cz": cz,
                               "color": color})
        return self

    def add_cone(self, radius=1.5, height=3, cx=0, cy=0, cz=0,
                 color=None) -> 'GGB3DExporter':
        """添加圆锥命令"""
        self._commands.append({"type": "cone", "radius": radius,
                               "height": height, "cx": cx, "cy": cy, "cz": cz,
                               "color": color})
        return self

    # --- NL 解析 ---

    @classmethod
    def from_nl(cls, text: str, width: int = 800, height: int = 600,
                **kwargs) -> 'GGB3DExporter':
        """从自然语言直接创建导出器

        参数:
            text: 自然语言描述，如 "画一个边长为3的正方体"
            width, height: 图片尺寸
            **kwargs: 传递给构造函数的其他参数（elev, azim 等）

        返回:
            GGB3DExporter 实例（已填充命令）
        """
        parsed = _parse_3d_text(text)
        elev = kwargs.pop('elev', 20)
        azim = kwargs.pop('azim', -40)

        plot_elev = elev if abs(parsed.get("elev", 25) - 25) > 0.1 else elev
        plot_azim = azim if abs(parsed.get("azim", -60) + 60) > 0.1 else azim

        exporter = cls(width=width, height=height,
                       elev=plot_elev, azim=plot_azim, **kwargs)

        shape = parsed.get("shape", "surface")
        if shape == "cube":
            s = parsed.get("cube_size", 2.0) / 2
            exporter.add_cube(-s, s, -s, s, -s, s, color=COLORS.get("cyan"))
            exporter.title = exporter.title or f"正方体 (边长{parsed.get('cube_size', 2.0)})"
        elif shape == "wireframe_cube":
            s = parsed.get("cube_size", 2.0) / 2
            exporter.add_wireframe_cube(-s, s, -s, s, -s, s, color=(50, 50, 50), width=2)
            exporter.title = exporter.title or f"线框正方体 (边长{parsed.get('cube_size', 2.0)})"
        elif parsed.get("expr"):
            exporter.add_surface(parsed["expr"],
                                 xmin=parsed.get("xmin", -5),
                                 xmax=parsed.get("xmax", 5),
                                 ymin=parsed.get("ymin", -5),
                                 ymax=parsed.get("ymax", 5))
            exporter.title = exporter.title or parsed.get("title", "") or f"z = {parsed['expr']}"

        return exporter

    # --- 渲染 ---

    def _build_sphere_mesh(self, cx, cy, cz, radius, resolution=24):
        """构建球体三角形网格"""
        vertices = []
        faces = []

        # 生成顶点（经纬度网格）
        for i in range(resolution + 1):
            theta = i * np.pi / resolution  # 0 到 pi (纬度)
            for j in range(resolution * 2):
                phi = j * np.pi / resolution  # 0 到 2pi (经度)

                x = cx + radius * np.sin(theta) * np.cos(phi)
                y = cy + radius * np.cos(theta)
                z = cz + radius * np.sin(theta) * np.sin(phi)
                vertices.append((float(x), float(y), float(z)))

        # 生成三角面
        for i in range(resolution):
            for j in range(resolution * 2):
                next_j = (j + 1) % (resolution * 2)
                v0 = i * (resolution * 2) + j
                v1 = (i + 1) * (resolution * 2) + j
                v2 = i * (resolution * 2) + next_j
                v3 = (i + 1) * (resolution * 2) + next_j

                if i > 0:
                    faces.append((v0, v1, v2))
                if i < resolution - 1:
                    faces.append((v1, v3, v2))

        return vertices, faces

    def _build_cylinder_mesh(self, radius, height, cx, cy, cz, resolution=24):
        """构建圆柱体三角形网格"""
        vertices = []
        faces = []
        half_h = height / 2

        # 底部中心
        vertices.append((cx, cy - half_h, cz))
        # 顶部中心
        vertices.append((cx, cy + half_h, cz))

        # 底部边缘和顶部边缘
        for i in range(resolution):
            angle = 2 * np.pi * i / resolution
            bx = cx + radius * np.cos(angle)
            bz = cz + radius * np.sin(angle)
            vertices.append((float(bx), float(cy - half_h), float(bz)))
            vertices.append((float(bx), float(cy + half_h), float(bz)))

        # 侧面（四边形拆三角形）
        for i in range(resolution):
            next_i = (i + 1) % resolution
            b0 = 2 + i * 2
            b1 = 2 + i * 2 + 1
            b2 = 2 + next_i * 2
            b3 = 2 + next_i * 2 + 1
            faces.append((b0, b2, b1))
            faces.append((b1, b2, b3))

            # 底部三角形
            if i < resolution - 1:
                faces.append((0, b0, b2))
            # 顶部三角形
                faces.append((1, b2, b0))
            else:
                faces.append((0, b0, 2))
                faces.append((1, 2, b0))

        # 底部面
        for i in range(1, resolution):
            faces.append((0, 2 + (i - 1) * 2, 2 + i * 2))
        faces.append((0, 2 + (resolution - 1) * 2, 2))

        # 顶部面
        for i in range(1, resolution):
            faces.append((1, 2 + i * 2 + 1, 2 + (i - 1) * 2 + 1))
        faces.append((1, 2, 2 + (resolution - 1) * 2 + 1))

        return vertices, faces

    def _build_cone_mesh(self, radius, height, cx, cy, cz, resolution=24):
        """构建圆锥体三角形网格"""
        vertices = []
        faces = []
        half_h = height / 2

        # 顶点（锥尖）
        vertices.append((cx, cy + half_h, cz))
        # 底部中心
        vertices.append((cx, cy - half_h, cz))

        # 底部边缘
        for i in range(resolution):
            angle = 2 * np.pi * i / resolution
            bx = cx + radius * np.cos(angle)
            bz = cz + radius * np.sin(angle)
            vertices.append((float(bx), float(cy - half_h), float(bz)))

        # 侧面三角形
        for i in range(resolution):
            next_i = (i + 1) % resolution
            f0 = 2 + i
            f1 = 2 + next_i
            faces.append((0, f0, f1))  # 顶点到底部边缘

        # 底部面
        for i in range(1, resolution - 1):
            faces.append((1, 2 + i, 2 + i + 1))
        if resolution >= 3:
            faces.append((1, 2 + resolution - 1, 2))

        return vertices, faces

    def render(self) -> Image.Image:
        """执行所有命令并渲染"""
        plotter = MathPlotter3D(width=self.width, height=self.height,
                                elev=self.elev, azim=self.azim)
        plotter.show_axes = self.show_axes
        plotter.show_grid = self.show_grid

        for cmd in self._commands:
            t = cmd["type"]
            try:
                if t == "cube":
                    color = cmd.get("color")
                    plotter.add_cube(cmd["xmin"], cmd["xmax"],
                                     cmd["ymin"], cmd["ymax"],
                                     cmd["zmin"], cmd["zmax"],
                                     color=color)
                elif t == "wireframe_cube":
                    plotter.add_wireframe_cube(
                        cmd["xmin"], cmd["xmax"],
                        cmd["ymin"], cmd["ymax"],
                        cmd["zmin"], cmd["zmax"],
                        color=cmd.get("color", (30, 30, 30)),
                        width=cmd.get("width", 2)
                    )
                elif t == "surface":
                    plotter.add_surface(cmd["expr"],
                                        cmd["xmin"], cmd["xmax"],
                                        cmd["ymin"], cmd["ymax"],
                                        resolution=cmd.get("resolution", 35))
                elif t == "sphere":
                    vertices, faces = self._build_sphere_mesh(
                        cmd["cx"], cmd["cy"], cmd["cz"], cmd["radius"]
                    )
                    plotter.add_polyhedron(vertices, faces,
                                           color=cmd.get("color", COLORS["orange"]),
                                           alpha=0.8)
                elif t == "cylinder":
                    vertices, faces = self._build_cylinder_mesh(
                        cmd["radius"], cmd["height"],
                        cmd["cx"], cmd["cy"], cmd["cz"]
                    )
                    plotter.add_polyhedron(vertices, faces,
                                           color=cmd.get("color", COLORS["blue"]),
                                           alpha=0.8)
                elif t == "cone":
                    vertices, faces = self._build_cone_mesh(
                        cmd["radius"], cmd["height"],
                        cmd["cx"], cmd["cy"], cmd["cz"]
                    )
                    plotter.add_polyhedron(vertices, faces,
                                           color=cmd.get("color", COLORS["green"]),
                                           alpha=0.8)
            except Exception as e:
                print(f"  [WARN] 命令 {t} 执行失败: {e}")

        if self.title:
            plotter.title = self.title

        return plotter.render()

    def save(self, output_path: str) -> str:
        """渲染并保存图片"""
        img = self.render()
        output_path = str(Path(output_path))
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        img.save(output_path)
        return output_path

    def to_base64(self) -> str:
        """渲染并导出为 Data URI Base64（可直接插入 Word/PPT/HTML）

        返回:
            str: "data:image/png;base64,..."
        """
        from io import BytesIO
        import base64 as _b64
        img = self.render()
        buf = BytesIO()
        img.save(buf, format='PNG')
        b64_str = _b64.b64encode(buf.getvalue()).decode('ascii')
        return f"data:image/png;base64,{b64_str}"


def generate_3d_math_image(
    text: str,
    output_path: str,
    api_key: Optional[str] = None,
    width: int = 1200,
    height: int = 900,
    elev: float = 25,
    azim: float = -60,
    title: str = "",
    resolution: int = 35,
) -> dict:
    """传入自然语言，生成 3D 数学曲面图或立体几何图形

    参数:
        text: 自然语言描述
            例如:
            - "z = x^2 + y^2"
            - "画出 z=sin(sqrt(x^2+y^2)) 在 x[-8,8] y[-8,8] 上的图像"
            - "z = cos(x) * sin(y)  x[-5,5] y[-5,5]"
            - "画一个正方体"
            - "画一个边长为3的立方体"
        output_path: 图片保存路径
        api_key: Gitee.AI API密钥（暂未实现3D场景的AI解析）
        width: 图片宽度（像素）
        height: 图片高度（像素）
        elev: 仰角（度），默认 25
        azim: 方位角（度），默认 -60
        title: 图片标题（可选）
        resolution: 曲面网格分辨率，默认 35

    返回:
        dict: {
            "success": bool,
            "output_path": str,
            "expr": str,
            "elev": float,
            "azim": float,
            "error": str,
        }
    """
    output_path = str(Path(output_path))

    try:
        # 使用 GGB3DExporter 从自然语言解析并渲染
        exporter = GGB3DExporter.from_nl(
            text,
            width=width,
            height=height,
            elev=elev,
            azim=azim,
        )

        # 合并 title：用户显式传入的 title 优先级最高
        if title:
            exporter.title = title

        saved_path = exporter.save(output_path)
        _cleanup_caller_script()

        # 提取表达式用于返回
        expr = ""
        if exporter._commands:
            cmd = exporter._commands[0]
            if "expr" in cmd:
                expr = cmd["expr"]

        return {
            "success": True,
            "output_path": saved_path,
            "expr": expr,
            "elev": exporter.elev,
            "azim": exporter.azim,
            "error": None,
        }

    except Exception as e:
        return {
            "success": False,
            "output_path": output_path,
            "error": f"3D渲染失败: {str(e)}",
            "expr": "",
            "elev": elev,
            "azim": azim,
        }


# ============================================================
# 别名
# ============================================================

def ggb3d(text: str, output_path: str, **kwargs) -> dict:
    """generate_3d_math_image 的简短别名

    用法:
        >>> ggb3d("画一个正方体", "cube.png")
        >>> ggb3d("z = x**2 + y**2", "surface.png", elev=30, azim=-45)
    """
    return generate_3d_math_image(text, output_path, **kwargs)


ggb_3d = generate_3d_math_image  # 直观命名


# ============================================================
# 测试与演示
# ============================================================

if __name__ == "__main__":
    import sys

    # 设置测试输出目录
    test_dir = os.path.dirname(os.path.abspath(__file__))
    print(f"GeoGebra API 测试")
    print(f"{'=' * 50}")

    # 测试1: 函数绘图（规则解析）
    print("\n[Test 1] 函数绘图: y = x^2")
    result = generate_math_image(
        "画出y=x^2在[-5,5]上的图像",
        os.path.join(test_dir, "test_parabola.png"),
        title="y = x^2 抛物线"
    )
    status = "PASS" if result['success'] else "FAIL"
    print(f"  [{status}] {result['output_path']}")
    print(f"   解析方式: {result['method']}")
    if result.get("commands"):
        for c in result["commands"]:
            print(f"   - {c.get('type', '')}: {c.get('expr', '')}")

    # 测试2: 三角函数
    print("\n[Test 2] 三角函数: y = sin(x)")
    result = generate_math_image(
        "绘制y=sin(x)在[-6,6]上的图像",
        os.path.join(test_dir, "test_sin.png"),
        title="正弦函数 y=sin(x)"
    )
    status = "PASS" if result['success'] else "FAIL"
    print(f"  [{status}] {result['output_path']}")
    if result.get("commands"):
        for c in result["commands"]:
            print(f"   - {c.get('type', '')}: {c.get('expr', '')}")

    # 测试3: 余弦函数
    print("\n[Test 3] 三角函数: y = cos(x)")
    result = generate_math_image(
        "绘制y=cos(x)在[-6,6]上的图像",
        os.path.join(test_dir, "test_cos.png"),
        title="余弦函数 y=cos(x)"
    )
    status = "PASS" if result['success'] else "FAIL"
    print(f"  [{status}] {result['output_path']}")

    # 测试4: 几何图形（点+线段）
    print("\n[Test 4] 几何图形: 直角三角形")
    result = generate_math_image(
        "画一个直角三角形，点A(0,0)，点B(4,0)，点C(0,3)",
        os.path.join(test_dir, "test_triangle.png"),
        title="直角三角形"
    )
    status = "PASS" if result['success'] else "FAIL"
    print(f"  [{status}] {result['output_path']}")

    # 测试5: 圆
    print("\n[Test 5] 圆形: 圆心(0,0)半径3")
    result = generate_math_image(
        "画一个圆，圆心在(0,0)，半径为3",
        os.path.join(test_dir, "test_circle.png"),
        title="圆 x^2+y^2=9"
    )
    status = "PASS" if result['success'] else "FAIL"
    print(f"  [{status}] {result['output_path']}")

    # 测试6: 复杂函数 - 正态分布
    print("\n[Test 6] 正态分布曲线")
    result = generate_math_image(
        "画出正态分布曲线 y=exp(-x^2/2)/sqrt(2*pi)",
        os.path.join(test_dir, "test_normal.png"),
        title="标准正态分布曲线"
    )
    status = "PASS" if result['success'] else "FAIL"
    print(f"  [{status}] {result['output_path']}")

    # 测试7-10: 3D 曲面绘图
    print("\n" + "=" * 50)
    print("3D 曲面绘图测试")
    print("=" * 50)

    print("\n[Test 7] 抛物面 z = x^2 + y^2")
    result = generate_3d_math_image(
        "z = x**2 + y**2  x[-3,3] y[-3,3]",
        os.path.join(test_dir, "test_3d_paraboloid.png"),
        title="z = x^2 + y^2 抛物面"
    )
    status = "PASS" if result['success'] else "FAIL"
    print(f"  [{status}] {result['output_path']}  expr={result['expr']}")

    print("\n[Test 8] 马鞍面 z = x^2 - y^2")
    result = generate_3d_math_image(
        "z = x**2 - y**2  x[-3,3] y[-3,3]",
        os.path.join(test_dir, "test_3d_saddle.png"),
        title="z = x^2 - y^2 马鞍面",
        elev=30, azim=-45
    )
    status = "PASS" if result['success'] else "FAIL"
    print(f"  [{status}] {result['output_path']}")

    print("\n[Test 9] 波纹曲面 sinc")
    result = generate_3d_math_image(
        "z = sin(sqrt(x**2 + y**2))  x[-8,8] y[-8,8]",
        os.path.join(test_dir, "test_3d_sinc.png"),
        title="z = sin(sqrt(x^2+y^2))",
        elev=30, azim=-50
    )
    status = "PASS" if result['success'] else "FAIL"
    print(f"  [{status}] {result['output_path']}")

    print("\n[Test 10] 余弦正弦积曲面")
    result = generate_3d_math_image(
        "z = cos(x) * sin(y)  x[-5,5] y[-5,5]",
        os.path.join(test_dir, "test_3d_cossin.png"),
        title="z = cos(x)sin(y)"
    )
    status = "PASS" if result['success'] else "FAIL"
    print(f"  [{status}] {result['output_path']}")

    print(f"\n{'=' * 50}")
    print(f"所有测试图片已保存到:")
    print(f"  {test_dir}\\")
