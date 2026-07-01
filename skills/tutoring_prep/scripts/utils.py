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


def safe_json_read(filepath: str, encoding: str = 'utf-8') -> dict:
    """
    安全读取 JSON 文件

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
        return json.load(f)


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
