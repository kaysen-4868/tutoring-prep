# -*- coding: utf-8 -*-
"""
参数验证器 - 提供安全的参数验证功能

包含：
- ExpressionValidator：数学表达式安全验证
- PathValidator：路径安全验证
"""
import os
import re
from typing import Optional, Tuple


class ExpressionValidator:
    """数学表达式安全验证器"""

    # 允许的函数名（基于 math 模块）
    ALLOWED_NAMES = frozenset({
        'sin', 'cos', 'tan', 'asin', 'acos', 'atan', 'atan2',
        'sinh', 'cosh', 'tanh',
        'exp', 'log', 'log10', 'log2',
        'sqrt', 'pow', 'hypot',
        'abs', 'fabs', 'floor', 'ceil', 'round', 'trunc',
        'degrees', 'radians',
        'pi', 'e', 'tau', 'inf',
        'max', 'min',
    })

    # 禁止的模式（正则表达式）
    BLOCKED_PATTERNS = [
        r'__',           # 双下划线（特殊属性/方法）
        r'\[',           # 方括号（索引/切片）
        r'\{',           # 花括号（字典/集合）
        r'\}',
        r'"',            # 双引号（字符串）
        r"'",            # 单引号（字符串）
        r'import',       # 导入语句
        r'from\s+',      # from...import
        r'exec',         # 执行代码
        r'eval',         # 评估代码
        r'compile',      # 编译代码
        r'open',         # 文件操作
        r'file',         # 文件操作
        r'input',        # 输入
        r'print',        # 打印
        r'format',       # 格式化
        r'getattr',      # 属性访问
        r'setattr',      # 属性设置
        r'delattr',      # 属性删除
        r'vars',         # 变量字典
        r'globals',      # 全局变量
        r'locals',       # 局部变量
        r'callable',     # 可调用检查
        r'type',         # 类型检查
        r'isinstance',   # 实例检查
        r'issubclass',   # 子类检查
        r'mro',          # 方法解析顺序
        r'subclasses',   # 子类列表
        r'_',            # 单下划线（特殊用途）
        # 命名空间访问模式
        r'np\.',         # numpy 命名空间
        r'os\.',         # os 命名空间
        r'sys\.',        # sys 命名空间
        r'subprocess\.', # subprocess 命名空间
        r'builtins\.',   # 内置命名空间
        r'\.\.\.',       # 省略号（可能被滥用）
    ]

    # 允许的字符（除了白名单字符外全部禁止）
    ALLOWED_CHARS = frozenset(
        'abcdefghijklmnopqrstuvwxyz'
        'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
        '0123456789'
        '+-*/^(),. '
    )

    @classmethod
    def validate_expr(cls, expr: str) -> Tuple[bool, str]:
        """
        验证数学表达式安全性

        参数:
            expr: 表达式字符串

        返回:
            (是否安全, 错误信息)
        """
        if not expr or not isinstance(expr, str):
            return False, "表达式不能为空"

        expr = expr.strip()

        if len(expr) > 500:
            return False, "表达式过长（最大500字符）"

        # 1. 检查是否包含禁止字符
        for char in expr:
            if char not in cls.ALLOWED_CHARS:
                # 允许 x 作为变量名（但前后要有边界）
                if char == 'x':
                    continue
                return False, f"表达式包含不允许的字符: {char!r}"

        # 2. 检查禁止的模式
        expr_lower = expr.lower()
        for pattern in cls.BLOCKED_PATTERNS:
            if re.search(pattern, expr_lower):
                return False, f"表达式包含禁止的模式: {pattern}"

        # 3. 检查函数调用格式（防止绕过）
        # 匹配危险函数调用如 os.system(), subprocess.run() 等
        danger_funcs = [
            r'\bos\b', r'\bsubprocess\b', r'\bsys\b', r'\bbuiltins\b',
            r'\b__import__\b', r'\bproperty\b', r'\bclass\b',
            r'\bself\b', r'\blambda\b', r'\byield\b', r'\bassert\b',
        ]
        for func in danger_funcs:
            if re.search(func, expr_lower):
                return False, f"表达式包含禁止的函数: {func}"

        # 4. 检查括号匹配
        open_count = expr.count('(')
        close_count = expr.count(')')
        if open_count != close_count:
            return False, "括号不匹配"

        # 5. 检查连续运算符（但允许 ** 作为幂运算符）
        # 匹配两个及以上运算符，但排除 ** (幂运算)
        if re.search(r'[+\-*/^]{2,}', expr):
            # 排除 ** 的情况（这是合法的幂运算符）
            if '**' not in expr:
                return False, "表达式包含连续运算符"

        # 6. 检查开头/结尾运算符（末尾的点和逗号除外）
        if re.match(r'^[+*/^]', expr) or re.search(r'[+\-*/^]$', expr.rstrip(')')):
            return False, "表达式以运算符开头或结尾"

        # 7. 检查连续变量名（防止关键字伪装）
        # 禁止连续字母数字组合如 abc123 可能是变量
        if re.search(r'[a-zA-Z]{4,}', expr):
            # 如果是连续超过3个字母，检查是否是允许的函数名
            matches = re.findall(r'[a-zA-Z]{4,}', expr)
            for match in matches:
                if match.lower() not in cls.ALLOWED_NAMES:
                    return False, f"表达式包含未知的标识符: {match}"

        return True, ""

    @classmethod
    def validate_range(
        cls,
        value: float,
        min_val: float,
        max_val: float,
        param_name: str = "值"
    ) -> Tuple[bool, str]:
        """验证数值是否在指定范围内"""
        try:
            value = float(value)
        except (TypeError, ValueError):
            return False, f"{param_name}必须是有效的数字"

        if not (min_val <= value <= max_val):
            return False, f"{param_name}必须在 {min_val} 到 {max_val} 之间"

        return True, ""

    @classmethod
    def validate_expr_range(cls, xmin: float, xmax: float) -> Tuple[bool, str]:
        """验证表达式范围（xmin < xmax，且在允许范围内）"""
        # 类型检查
        try:
            xmin = float(xmin)
            xmax = float(xmax)
        except (TypeError, ValueError):
            return False, "范围值必须是有效的数字"

        # 范围大小检查
        if xmin >= xmax:
            return False, f"范围无效：xmin({xmin}) >= xmax({xmax})"

        # 绝对值范围检查
        for name, val in [("xmin", xmin), ("xmax", xmax)]:
            if not (-10000 <= val <= 10000):
                return False, f"{name}({val}) 超出允许范围 (-10000 ~ 10000)"

        return True, ""


class PathValidator:
    """路径安全验证器"""

    # 允许的文件扩展名
    ALLOWED_EXTENSIONS = frozenset({'.png', '.jpg', '.jpeg', '.bmp'})

    # Windows 保留设备名
    RESERVED_NAMES = frozenset({
        'CON', 'PRN', 'AUX', 'NUL',
        'COM1', 'COM2', 'COM3', 'COM4', 'COM5', 'COM6', 'COM7', 'COM8', 'COM9',
        'LPT1', 'LPT2', 'LPT3', 'LPT4', 'LPT5', 'LPT6', 'LPT7', 'LPT8', 'LPT9',
    })

    # Windows 保留字符
    INVALID_FILENAME_CHARS = frozenset(r'<>:"/\|?*')
    INVALID_PATH_CHARS = frozenset(r'<>"|?*')

    # 最大路径长度（Windows MAX_PATH）
    MAX_PATH_LENGTH = 260

    @classmethod
    def validate_output_path(
        cls,
        filename: str,
        output_dir: str
    ) -> Tuple[bool, str]:
        """
        验证输出文件路径安全性

        参数:
            filename: 文件名
            output_dir: 允许的输出目录

        返回:
            (是否安全, 错误信息)
        """
        if not filename:
            return False, "文件名不能为空"

        # 1. 规范化目录路径
        try:
            output_dir = os.path.abspath(os.path.normpath(output_dir))
        except Exception:
            return False, "输出目录路径无效"

        # 2. 检查文件名长度
        if len(filename) > 200:
            return False, "文件名过长（最大200字符）"

        # 3. 检查 Windows 保留设备名（在净化之前）
        name_without_ext = os.path.splitext(filename)[0].upper()
        if name_without_ext in cls.RESERVED_NAMES:
            return False, f"禁止使用 Windows 保留设备名: {name_without_ext}"

        # 4. 净化文件名
        sanitized = cls.sanitize_filename(filename)

        # 4. 检查是否是绝对路径（禁止）
        if os.path.isabs(sanitized):
            return False, "禁止使用绝对路径"

        # 5. 检查路径遍历攻击（禁止 ../ 等）
        if '..' in sanitized:
            return False, "禁止路径遍历"

        # 6. 构建完整路径并验证
        try:
            full_path = os.path.abspath(os.path.join(output_dir, sanitized))
        except Exception:
            return False, "路径构建失败"

        # 7. 验证最终路径在允许目录内
        # 使用 commonpath 检查是否在允许目录下
        try:
            common = os.path.commonpath([output_dir, full_path])
            if not common.startswith(output_dir):
                return False, "禁止写入允许目录外的位置"
        except ValueError:
            # 不同驱动器情况
            return False, "禁止跨驱动器操作"

        return True, ""

    @classmethod
    def sanitize_filename(cls, filename: str) -> str:
        """
        净化文件名，移除危险字符

        参数:
            filename: 原始文件名

        返回:
            净化后的文件名
        """
        if not filename:
            return "unnamed"

        # 移除空白字符
        filename = filename.strip()

        # 替换路径分隔符
        filename = filename.replace('/', '_').replace('\\', '_')

        # 移除危险字符
        result = []
        for char in filename:
            if char in cls.INVALID_FILENAME_CHARS:
                result.append('_')
            else:
                result.append(char)

        filename = ''.join(result)

        # 移除开头和结尾的点（Windows 特殊处理）
        filename = filename.strip('.')

        # 注意：不要在 sanitize_filename 中修改保留名
        # validate_output_path 会单独检查原始文件名

        # 确保不为空
        if not filename:
            filename = "unnamed"

        # 限制长度
        if len(filename) > 200:
            name, ext = os.path.splitext(filename)
            filename = name[:200 - len(ext)] + ext

        return filename

    @classmethod
    def validate_dimensions(
        cls,
        width: int,
        height: int
    ) -> Tuple[bool, str]:
        """验证图片尺寸"""
        try:
            width = int(width)
            height = int(height)
        except (TypeError, ValueError):
            return False, "尺寸必须是整数"

        if not (100 <= width <= 4000):
            return False, f"宽度必须在 100-4000 之间，当前: {width}"

        if not (100 <= height <= 4000):
            return False, f"高度必须在 100-4000 之间，当前: {height}"

        return True, ""

    @classmethod
    def validate_view_angle(
        cls,
        elev: float,
        azim: float
    ) -> Tuple[bool, str]:
        """验证3D视角参数"""
        # 仰角检查
        if not (-90 <= elev <= 90):
            return False, f"仰角必须在 -90° 到 90° 之间，当前: {elev}"

        # 方位角检查
        if not (-180 <= azim <= 180):
            return False, f"方位角必须在 -180° 到 180° 之间，当前: {azim}"

        return True, ""

    @classmethod
    def validate_resolution(cls, resolution: int) -> Tuple[bool, str]:
        """验证3D网格分辨率"""
        try:
            resolution = int(resolution)
        except (TypeError, ValueError):
            return False, "分辨率必须是整数"

        if not (10 <= resolution <= 150):
            return False, f"分辨率必须在 10-150 之间，当前: {resolution}"

        return True, ""


def mask_api_key(api_key: str) -> str:
    """
    掩码 API Key，仅显示后4位

    参数:
        api_key: 原始 API Key

    返回:
        掩码后的字符串，如 "sk-xxxx...abcd"
    """
    if not api_key or len(api_key) < 8:
        return "***"

    return f"{api_key[:4]}...{api_key[-4:]}"


if __name__ == "__main__":
    # 简单测试
    print("=== ExpressionValidator 测试 ===")

    tests = [
        ("x**2 + 2*x + 1", True),
        ("sin(x) + cos(x)", True),
        ("np.sin(x)", False),  # 包含 np
        ("__import__('os')", False),  # 导入
        ("x[0]", False),  # 索引
        ("os.system('ls')", False),  # 系统调用
        ("x" * 200, False),  # 过长
    ]

    for expr, expected_safe in tests:
        safe, msg = ExpressionValidator.validate_expr(expr)
        status = "PASS" if safe == expected_safe else "FAIL"
        print(f"  [{status}] {expr!r}: safe={safe}, msg={msg!r}")

    print("\n=== PathValidator 测试 ===")

    tests = [
        ("image.png", True),
        ("../../../etc/passwd", False),  # 路径遍历
        ("<script>alert(1)</script>.png", False),  # XSS
        ("CON.png", False),  # 保留名
        ("normal_file.png", True),
    ]

    for filename, expected_safe in tests:
        safe, msg = PathValidator.validate_output_path(filename, "output")
        status = "PASS" if safe == expected_safe else "FAIL"
        print(f"  [{status}] {filename!r}: safe={safe}, msg={msg!r}")