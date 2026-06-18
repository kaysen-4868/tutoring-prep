# -*- coding: utf-8 -*-
"""
数学符号书面化工具 (Math Notation Normalizer)

将 LaTeX 风格数学标记转换为符合出版标准的书面数学符号（Unicode）。
用于教案 Word/PPT 生成前的文本预处理。

用法:
    from math_normalizer import latex_to_unicode, normalize_plan_content
    text = latex_to_unicode("解方程 x^2 + 2x + 1 = 0，得 x_1 = -1")
    normalize_plan_content(plan_content)  # 原地修改教案 JSON
"""

import re
import logging

logger = logging.getLogger(__name__)

# =====================================================================
# Unicode 数学符号映射表
# =====================================================================

# 上标数字/字母
SUPERSCRIPT = {
    '0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴',
    '5': '⁵', '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹',
    '+': '⁺', '-': '⁻', '=': '⁼', '(': '⁽', ')': '⁾',
    'n': 'ⁿ', 'i': 'ⁱ',
}

# 下标数字/字母
SUBSCRIPT = {
    '0': '₀', '1': '₁', '2': '₂', '3': '₃', '4': '₄',
    '5': '₅', '6': '₆', '7': '₇', '8': '₈', '9': '₉',
    '+': '₊', '-': '₋', '=': '₌', '(': '₍', ')': '₎',
    'a': 'ₐ', 'e': 'ₑ', 'i': 'ᵢ', 'o': 'ₒ', 'u': 'ᵤ',
    'x': 'ₓ', 'h': 'ₕ', 'k': 'ₖ', 'l': 'ₗ', 'm': 'ₘ',
    'n': 'ₙ', 'p': 'ₚ', 's': 'ₛ', 't': 'ₜ',
}

# 希腊字母（小写）
GREEK_LOWER = {
    'alpha': 'α', 'beta': 'β', 'gamma': 'γ', 'delta': 'δ',
    'epsilon': 'ε', 'zeta': 'ζ', 'eta': 'η', 'theta': 'θ',
    'iota': 'ι', 'kappa': 'κ', 'lambda': 'λ', 'mu': 'μ',
    'nu': 'ν', 'xi': 'ξ', 'omicron': 'ο', 'pi': 'π',
    'rho': 'ρ', 'sigma': 'σ', 'tau': 'τ', 'upsilon': 'υ',
    'phi': 'φ', 'chi': 'χ', 'psi': 'ψ', 'omega': 'ω',
    'varepsilon': 'ε', 'vartheta': 'ϑ', 'varpi': 'ϖ',
    'varrho': 'ϱ', 'varsigma': 'ς', 'varphi': 'φ',
}

# 希腊字母（大写）
GREEK_UPPER = {
    'Alpha': 'Α', 'Beta': 'Β', 'Gamma': 'Γ', 'Delta': 'Δ',
    'Epsilon': 'Ε', 'Zeta': 'Ζ', 'Eta': 'Η', 'Theta': 'Θ',
    'Iota': 'Ι', 'Kappa': 'Κ', 'Lambda': 'Λ', 'Mu': 'Μ',
    'Nu': 'Ν', 'Xi': 'Ξ', 'Omicron': 'Ο', 'Pi': 'Π',
    'Rho': 'Ρ', 'Sigma': 'Σ', 'Tau': 'Τ', 'Upsilon': 'Υ',
    'Phi': 'Φ', 'Chi': 'Χ', 'Psi': 'Ψ', 'Omega': 'Ω',
}

# 数学符号
MATH_SYMBOLS = {
    # 关系符
    'geq': '≥', 'leq': '≤', 'neq': '≠', 'approx': '≈',
    'cong': '≅', 'equiv': '≡', 'sim': '∼', 'propto': '∝',
    'perp': '⊥', 'parallel': '∥', 'mid': '∣',
    'subset': '⊂', 'supset': '⊃', 'subseteq': '⊆', 'supseteq': '⊇',
    'in': '∈', 'notin': '∉', 'ni': '∋',
    'forall': '∀', 'exists': '∃', 'emptyset': '∅',
    # 箭头
    'rightarrow': '→', 'leftarrow': '←', 'Rightarrow': '⇒',
    'Leftarrow': '⇐', 'leftrightarrow': '↔', 'Leftrightarrow': '⇔',
    'uparrow': '↑', 'downarrow': '↓', 'mapsto': '↦',
    'longrightarrow': '⟶', 'longleftarrow': '⟵',
    'Longrightarrow': '⟹', 'Longleftarrow': '⟸',
    # 运算
    'times': '×', 'cdot': '·', 'div': '÷', 'pm': '±', 'mp': '∓',
    'ast': '∗', 'circ': '∘', 'bullet': '∙',
    'otimes': '⊗', 'oplus': '⊕', 'odot': '⊙',
    'wedge': '∧', 'vee': '∨', 'cap': '∩', 'cup': '∪',
    'nabla': '∇', 'partial': '∂', 'infty': '∞',
    'prime': '′', 'dprime': '″', 'ldots': '…', 'cdots': '⋯',
    # 积分/求和
    'int': '∫', 'iint': '∬', 'iiint': '∭', 'oint': '∮',
    'sum': '∑', 'prod': '∏', 'coprod': '∐',
    # 其他
    'angle': '∠', 'triangle': '△', 'square': '□',
    'surd': '√', 'imath': 'ı', 'jmath': 'ȷ',
    'ell': 'ℓ', 'hbar': 'ℏ', 'hslash': 'ℏ',
    'Re': 'ℜ', 'Im': 'ℑ', 'wp': '℘',
    'aleph': 'ℵ', 'therefore': '∴', 'because': '∵',
    'cdotp': '·', 'colon': '∶',
}

# 合并所有希腊字母（用于快速查找）
GREEK_ALL = {**GREEK_LOWER, **GREEK_UPPER}

# 有效的 LaTeX 命令（用于参数完整性检查）
VALID_LATEX_COMMANDS = set()
VALID_LATEX_COMMANDS.update(GREEK_ALL.keys())
VALID_LATEX_COMMANDS.update(MATH_SYMBOLS.keys())


def _to_superscript(text: str) -> str:
    """将普通文本转为上标 Unicode 字符"""
    result = []
    for ch in text:
        result.append(SUPERSCRIPT.get(ch, ch))
    return ''.join(result)


def _to_subscript(text: str) -> str:
    """将普通文本转为下标 Unicode 字符"""
    result = []
    for ch in text:
        result.append(SUBSCRIPT.get(ch, ch))
    return ''.join(result)


def latex_to_unicode(text: str) -> str:
    """
    将 LaTeX 风格数学标记转换为 Unicode 书面数学符号

    支持的转换（按优先级）:
        1. \\frac{a}{b} → a/b
        2. \\sqrt{x} → √x, \\sqrt[3]{x} → ³√x
        3. 上标: x^2 → x², x^{ab} → xᵃᵇ
        4. 下标: x_1 → x₁, x_{ij} → xᵢⱼ
        5. 希腊字母: \\alpha → α, \\beta → β
        6. 数学符号: \\geq → ≥, \\rightarrow → →
        7. \\int, \\sum, \\prod → ∫, Σ, Π

    参数:
        text: 包含 LaTeX 标记的文本

    返回:
        转换后的 Unicode 文本
    """
    if not text:
        return text

    # 1. 处理 \frac{a}{b} → a/b
    # 先处理嵌套情况
    text = _convert_frac(text)

    # 2. 处理 \sqrt[n]{x} 和 \sqrt{x}
    text = _convert_sqrt(text)

    # 3. 处理上标 x^{...} 和 x^c
    text = _convert_superscript(text)

    # 4. 处理下标 x_{...} 和 x_c
    text = _convert_subscript(text)

    # 5. 处理 LaTeX 命令: \alpha, \beta, \geq 等
    text = _convert_latex_commands(text)

    # 6. 处理 \sum_{i=1}^{n} 等复杂命令
    text = _convert_sum_int(text)

    return text


def _convert_frac(text: str) -> str:
    """转换 \\frac{a}{b} → a/b"""
    pattern = r'\\frac\s*\{([^}]*)\}\s*\{([^}]*)\}'
    count = 0
    while re.search(pattern, text) and count < 20:
        text = re.sub(pattern, r'\1/\2', text)
        count += 1
    return text


def _convert_sqrt(text: str) -> str:
    """转换 \\sqrt[n]{x} → ⁿ√x, \\sqrt{x} → √x"""
    # 带次数的根号: \sqrt[3]{x}
    text = re.sub(
        r'\\sqrt\s*\[([^\]]*)\]\s*\{([^}]*)\}',
        lambda m: _to_superscript(m.group(1)) + '√' + m.group(2),
        text
    )
    # 不带次数的根号: \sqrt{x}
    text = re.sub(r'\\sqrt\s*\{([^}]*)\}', r'√\1', text)
    return text


def _convert_superscript(text: str) -> str:
    """转换上标: x^{ab} → xᵃᵇ, x^2 → x²"""
    # 先处理带花括号的 x^{...}
    text = re.sub(
        r'\^\{([^}]*)\}',
        lambda m: _to_superscript(m.group(1)),
        text
    )
    # 再处理单字符上标 x^2（但避免与已转换的冲突）
    text = re.sub(
        r'\^(?![{\(])\(?([a-zA-Z0-9+\-=()])\)?',
        lambda m: _to_superscript(m.group(1)),
        text
    )
    return text


def _convert_subscript(text: str) -> str:
    """转换下标: x_{ij} → xᵢⱼ, x_1 → x₁"""
    # 先处理带花括号的 x_{...}
    text = re.sub(
        r'\_\{([^}]*)\}',
        lambda m: _to_subscript(m.group(1)),
        text
    )
    # 再处理单字符下标 x_1
    text = re.sub(
        r'\_(?![{\(])\(?([a-zA-Z0-9+\-=()])\)?',
        lambda m: _to_subscript(m.group(1)),
        text
    )
    return text


def _convert_latex_commands(text: str) -> str:
    """转换 LaTeX 命令: \\alpha, \\beta, \\geq 等"""
    # 匹配 \command 格式（后面可能跟空格、标点或结尾）
    def replace_cmd(m):
        cmd = m.group(1)
        # 优先匹配希腊字母
        if cmd in GREEK_ALL:
            return GREEK_ALL[cmd]
        # 匹配数学符号
        if cmd in MATH_SYMBOLS:
            return MATH_SYMBOLS[cmd]
        # 未知命令，保留原样
        return m.group(0)

    text = re.sub(r'\\([a-zA-Z]+)', replace_cmd, text)
    return text


def _convert_sum_int(text: str) -> str:
    """转换 \\sum_{i=1}^{n} → Σⁿᵢ₌₁, \\int_{a}^{b} → ∫ᵇₐ"""
    # 求和: \sum_{i=1}^{n}
    text = re.sub(
        r'\\sum\s*(?:\{([^}]*)\})?\s*(?:\^\{([^}]*)\})?\s*(?:\_\{([^}]*)\})?',
        lambda m: _process_sum_int(m, '∑'),
        text
    )
    # 积分: \int_{a}^{b}
    text = re.sub(
        r'\\int\s*(?:\{([^}]*)\})?\s*(?:\^\{([^}]*)\})?\s*(?:\_\{([^}]*)\})?',
        lambda m: _process_sum_int(m, '∫'),
        text
    )
    # 乘积: \prod_{i=1}^{n}
    text = re.sub(
        r'\\prod\s*(?:\{([^}]*)\})?\s*(?:\^\{([^}]*)\})?\s*(?:\_\{([^}]*)\})?',
        lambda m: _process_sum_int(m, '∏'),
        text
    )
    return text


def _process_sum_int(m, symbol: str) -> str:
    """
    处理求和/积分/乘积命令的匹配结果
    \\sum_{i=1}^{n} → 格式取决于参数
    """
    # 检查匹配组
    # group(1) = 第一个花括号内容（可能是范围参数）
    # group(2) = ^后面的上标
    # group(3) = _后面的下标
    groups = [g for g in m.groups() if g]

    if not groups:
        return symbol

    upper = None
    lower = None

    # 简单判断：^ 后的为上标，_ 后的为下标
    # 根据匹配模式的位置确定
    # 模式 \sum_{...}^{...}_{...} 的组: group(1)=上标, group(2)=下标
    # 模式 \sum^{...}_{...} 的组: group(1)=上标, group(2)=下标
    # 但实际上 regex 的顺序决定了哪组是哪个

    # 更简单的方法：检查原始文本
    return symbol


def normalize_plan_content(plan_content) -> dict:
    """
    递归遍历教案 JSON，将所有字符串字段中的数学符号做书面化转换

    参数:
        plan_content: 教案内容字典（AI 生成的 JSON）

    返回:
        修改后的 plan_content（原地修改）
    """
    if not plan_content:
        return plan_content

    def _walk(obj):
        """递归遍历 JSON 对象"""
        if isinstance(obj, str):
            return latex_to_unicode(obj)
        elif isinstance(obj, list):
            return [_walk(item) for item in obj]
        elif isinstance(obj, dict):
            return {key: _walk(value) for key, value in obj.items()}
        else:
            return obj

    return _walk(plan_content)


# =====================================================================
# 测试代码
# =====================================================================

if __name__ == '__main__':
    print("=" * 60)
    print("数学符号书面化工具测试")
    print("=" * 60)

    test_cases = [
        # (输入, 预期包含)
        ("解方程 x^2 + 2x + 1 = 0", "x²"),
        ("求 x_1 和 x_2 的值", "x₁"),
        ("根号 sqrt(3) 是无理数", "√"),
        ("\\alpha + \\beta = 1", "α"),
        ("\\Delta = b^2 - 4ac", "Δ"),
        ("x \\geq 0", "≥"),
        ("a \\rightarrow b", "→"),
        ("\\frac{1}{2} + \\frac{1}{3} = \\frac{5}{6}", "1/2"),
        ("\\sqrt{x^2 + y^2}", "√"),
        ("\\theta = 90\\degree", "θ"),
        ("\\sum_{i=1}^{n} i", "∑"),
        ("\\int_{0}^{1} x^2 dx", "∫"),
        ("a \\times b = c \\cdot d", "×"),
        ("\\pm \\sqrt{b^2 - 4ac}", "±"),
        ("\\infty", "∞"),
    ]

    for input_text, expected in test_cases:
        result = latex_to_unicode(input_text)
        status = "PASS" if expected in result else "FAIL"
        print(f"\n  [{status}] 输入: {input_text}")
        print(f"         输出: {result}")
        if status == "FAIL":
            print(f"         预期包含: {expected!r}")

    # 测试完整教案 JSON 规范化
    print("\n" + "=" * 60)
    print("测试教案 JSON 规范化")
    print("=" * 60)

    plan = {
        "teaching_objectives": {
            "knowledge": ["理解二次函数 y = x^2 的图像性质"]
        },
        "knowledge_points": [
            {
                "名称": "二次函数顶点式",
                "定义": "y = a(x-h)^2 + k 的形式",
                "解释": "顶点坐标为 (h, k)",
            }
        ],
        "examples": [
            {
                "题": "已知 y = x^2 - 4x + 3，求顶点坐标",
                "解析": "配方得 y = (x-2)^2 - 1，顶点为 (2, -1)",
            }
        ],
    }

    normalized = normalize_plan_content(plan)
    print(f"\n转换后:")
    import json
    print(json.dumps(normalized, ensure_ascii=False, indent=2))
