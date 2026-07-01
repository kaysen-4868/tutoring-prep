# -*- coding: utf-8 -*-
"""
公共工具模块
集中管理项目中反复出现的公共功能：
- Windows 编码设置
- 项目根路径/输出目录计算
- JSON 文件安全读写
- 路径显示规范化

所有其他模块应当从此模块导入这些功能，而非自行实现。
"""
import os
import sys
import json


# ===== 编码设置 =====

def setup_windows_encoding():
    """
    Windows 终端 UTF-8 编码设置
    解决 Windows 终端 GBK 编码与 UTF-8 输出冲突
    项目中所有入口脚本应当最先调用此函数。
    """
    if sys.platform == 'win32':
        try:
            sys.stdout.reconfigure(encoding='utf-8')
            sys.stderr.reconfigure(encoding='utf-8')
        except Exception:
            os.environ['PYTHONIOENCODING'] = 'utf-8'


# ===== 路径计算 =====

def get_scripts_dir() -> str:
    """
    获取 scripts 目录的绝对路径
    根据此文件 (utils.py) 的位置推断：
        utils.py → tutoring_prep/scripts/utils.py
        取其 dirname → tutoring_prep/scripts/

    Returns:
        str: scripts 目录的绝对路径
    """
    return os.path.dirname(os.path.abspath(__file__))


def get_project_root() -> str:
    """
    获取项目根目录的绝对路径
    根据 scripts 目录向上两级计算：
        tutoring_prep/scripts/ → tutoring_prep/ → 项目根目录

    Returns:
        str: 项目根目录的绝对路径
    """
    scripts_dir = get_scripts_dir()
    # tutoring_prep/scripts/ → tutoring_prep/ → 项目根目录
    return os.path.dirname(os.path.dirname(scripts_dir))


_cached_project_root = None


def get_output_dir() -> str:
    """
    获取教案输出目录

    路径解析优先级：
    1. TUTORING_OUTPUT_DIR 环境变量（最高优先级，由 AI 在调用时设置）
    2. 默认：当前工作目录（Claude Code 终端打开的文件夹）

    不再扫描 Desktop 找项目根目录，避免输出位置与终端工作目录不一致。
    如需自定义输出路径，设环境变量 TUTORING_OUTPUT_DIR。

    Returns:
        str: 教案输出目录的绝对路径
    """
    # 1. 环境变量覆盖（AI 在调用 Python 时设置）
    env_dir = os.environ.get('TUTORING_OUTPUT_DIR')
    if env_dir:
        env_dir = env_dir.strip().rstrip('\\/')
        if env_dir and os.path.isdir(os.path.dirname(env_dir)):
            return os.path.join(env_dir, "教案")

    # 2. 始终以当前工作目录（Claude Code 打开的文件夹）为准
    cwd = os.getcwd()
    return os.path.join(cwd, "教案")


# _find_project_root 已移除（原 Desktop 扫描逻辑会导致输出目录与终端工作目录不一致）
# 输出目录现在直接用 os.getcwd()，保持与 Claude Code 终端打开文件夹一致
_cached_project_root = None


# ===== JSON 文件操作 =====

def safe_json_write(filepath: str, data: dict, encoding: str = 'utf-8') -> None:
    """
    安全写入 JSON 文件，确保中文等特殊字符正确转义

    Args:
        filepath: 保存路径
        data: 要写入的数据
        encoding: 文件编码，默认 utf-8
    """
    parent = os.path.dirname(filepath)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(filepath, 'w', encoding=encoding) as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.flush()


# 中文引号 → ASCII 引号的翻译表（用于 JSON 解析防御性替换）
_CN_QUOTE_TABLE = str.maketrans({
    '“': '"',   # " → "
    '”': '"',   # " → "
    '‘': "'",   # ' → '
    '’': "'",   # ' → '
})


def safe_json_read(filepath: str, encoding: str = 'utf-8-sig') -> dict:
    """
    安全读取 JSON 文件

    当首次解析失败时，自动尝试替换中文引号为 ASCII 引号后重试，
    防御性修复 AI 手写 JSON 时可能混入的中文引号定界符问题。

    Args:
        filepath: 文件路径
        encoding: 文件编码，默认 utf-8

    Returns:
        dict: 解析后的数据

    Raises:
        FileNotFoundError: 文件不存在
        json.JSONDecodeError: JSON 格式错误
    """
    with open(filepath, 'r', encoding=encoding) as f:
        content = f.read()

    try:
        return json.loads(content)
    except json.JSONDecodeError:
        # 防御性替换：AI 手写 JSON 时可能误用中文引号（" "）替代 ASCII 引号
        cleaned = content.translate(_CN_QUOTE_TABLE)
        print(f"  [警告] JSON 解析失败，已替换中文引号为 ASCII 引号后重试: "
              f"{os.path.basename(filepath)}")
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            raise json.JSONDecodeError(
                f"JSON 解析失败（已尝试修复中文引号但仍有错误）: {e.msg}",
                e.doc, e.pos
            )


# ===== 教案 JSON 字段名自动修复 =====

# 拼音/英文缩写 → 正确中文键名的映射表
# 用于修复本地模式中主 AI 可能生成的错误键名
_FIELD_NAME_MAP = {
    # time_allocation → 环节/时长/要点
    "huanjie": "环节", "step": "环节", "section": "环节",
    "shichang": "时长", "duration": "时长", "time": "时长", "length": "时长",
    "yaodian": "要点", "content": "要点", "points": "要点",
    # knowledge_points → 名称/定义/解释/考法/易错
    "mingcheng": "名称", "name": "名称", "title": "名称",
    "dingyi": "定义", "definition": "定义",
    "jieshi": "解释", "explanation": "解释",
    "kaofa": "考法", "exam_method": "考法", "exam_methods": "考法",
    "yicuo": "易错",  # "yicuo" 是明确的拼音，通用映射
    # examples → 题/考点/解析/点拨/变式
    "ti": "题", "question": "题", "problem": "题", "timu": "题",
    "kaodian": "考点", "exam_point": "考点", "exam_points": "考点",
    "jiexi": "解析", "solution": "解析", "analysis": "解析",
    "dianbo": "点拨", "tip": "点拨", "hint": "点拨",
    "bianshi": "变式", "variation": "变式", "variant": "变式",
    # exercises → 题/答案/解析
    "daan": "答案", "answer": "答案",
    # homework → 题/用时/批改重点
    "yongshi": "用时", "minutes": "用时",
    "pigai": "批改重点", "grading_focus": "批改重点", "grading_key": "批改重点",
    "review_focus": "批改重点",
    # 其他顶层字段
    "jiaoxuemubiao": "teaching_objectives",
    "zhongdian": "key_points", "nandian": "difficult_points",
    "zhishidian": "knowledge_points", "liti": "examples",
    "gongyangti": "homework_basic", "tigaoti": "homework_advanced",
}


# 上下文相关字段映射：仅在特定父层级下生效
# "common_mistakes" 在顶层是英文名（app.py 在第 217 行读取 plan_content['common_mistakes']），
# 但在 knowledge_points[] 子层中应映射为 "易错"（app.py 第 283 行读取 kp['易错']）
_PARENT_CONTEXT_MAP = {
    "knowledge_points": {
        "common_mistake": "易错",
        "common_mistakes": "易错",
        "mistake": "易错",
    },
}


def _is_likely_pinyin_key(key: str) -> bool:
    """判断一个键名是否可能是拼音/英文缩写（而非已成标准的中文键名）"""
    # 英文单词或疑似拼音（仅含小写字母，无中文）
    if not key:
        return False
    # 已经是中文 → 不管
    if any('一' <= c <= '鿿' for c in key):
        return False
    return True


def repair_field_name(key: str) -> str:
    """
    尝试将拼音/英文缩写键名映射为正确的中文键名

    Args:
        key: 原始键名

    Returns:
        str: 修复后的键名（匹配到映射表则修复，否则原样返回）
    """
    lower_key = key.strip().lower()
    return _FIELD_NAME_MAP.get(lower_key, key)


def repair_plan_content(obj, parent_context: str = None):
    """
    递归修复教案 JSON 中的字段名，将拼音/英文缩写替换为 app.py 预期的中文键名

    遍历整个教案结构，对于已知的教案字段，自动映射拼音缩写到正确的中文键名。
    支持层级上下文感知——不同父层级下的同名键可能映射到不同中文名：

        plan_content['common_mistakes']    → 顶层，保持原样（app.py 读取）
        knowledge_points[i]['common_mistakes'] → 子层，映射为 "易错"（app.py 读取 kp['易错']）

    Args:
        obj: 教案内容（dict 或 list），通常来自 json.load 的返回值
        parent_context: 父层级上下文键名（如 "knowledge_points"），由递归自动传递

    Returns:
        dict: 修复后的教案内容
    """
    if isinstance(obj, dict):
        repaired = {}
        fix_count = 0
        for k, v in obj.items():
            original_k = k
            if _is_likely_pinyin_key(k):
                lower_key = k.strip().lower()
                # 1) 先检查上下文相关映射（仅在特定父层级下生效）
                if parent_context and lower_key in _PARENT_CONTEXT_MAP.get(parent_context, {}):
                    new_k = _PARENT_CONTEXT_MAP[parent_context][lower_key]
                else:
                    # 2) 回退到通用映射
                    new_k = _FIELD_NAME_MAP.get(lower_key, k)
            else:
                new_k = k

            if new_k != original_k:
                fix_count += 1
                print(f"  [字段修复] '{original_k}' → '{new_k}'")

            # 确定子层级的上下文：若当前键名对应特定的父层级，向下传递
            child_context = parent_context
            if new_k in _PARENT_CONTEXT_MAP:
                child_context = new_k

            repaired[new_k] = repair_plan_content(v, child_context)

        if fix_count:
            print(f"  [字段修复] 共修复 {fix_count} 个字段名")
        return repaired
    elif isinstance(obj, list):
        return [repair_plan_content(item, parent_context) for item in obj]
    else:
        return obj


# ===== 路径显示 =====

def normalize_path_display(path: str) -> str:
    """
    规范化路径显示，解决 Windows 控制台中文路径乱码问题

    Args:
        path: 原始路径

    Returns:
        str: 适应 Windows 控制台编码的路径字符串
    """
    if not path:
        return ""
    try:
        return path.encode('utf-8').decode('gbk')
    except Exception:
        return path
