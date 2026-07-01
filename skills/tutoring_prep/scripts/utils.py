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


def get_output_dir() -> str:
    """
    获取教案输出目录（当前工作目录下的 '教案' 文件夹）

    使用 os.getcwd() 确保教案生成在当前工作目录（即用户打开 Claude Code 的文件夹），
    而非 skill 的内部目录。这样用户在任意空白文件夹运行 skill，教案都会输出到该文件夹中。

    Returns:
        str: 教案输出目录的绝对路径
    """
    return os.path.join(os.getcwd(), "教案")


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
