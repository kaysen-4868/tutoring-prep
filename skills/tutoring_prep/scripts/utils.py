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
    2. 智能检测：若 CWD 在 .claude/skills/ 内，自动扫描 Desktop 等项目位置
    3. 回退到当前工作目录

    Returns:
        str: 教案输出目录的绝对路径
    """
    # 1. 环境变量覆盖（AI 在调用 Python 时设置）
    env_dir = os.environ.get('TUTORING_OUTPUT_DIR')
    if env_dir:
        env_dir = env_dir.strip().rstrip('\\/')
        if env_dir and os.path.isdir(os.path.dirname(env_dir)):
            return os.path.join(env_dir, "教案")

    cwd = os.getcwd()

    # 2. 检测是否在 skill 基础设施目录内（.claude/skills/）
    home = os.path.expanduser('~')
    skills_dir = os.path.join(home, '.claude', 'skills')
    claude_dir = os.path.join(home, '.claude')

    if cwd.startswith(skills_dir) or cwd.startswith(os.path.join(claude_dir, 'plugins')):
        project_root = _find_project_root()
        if project_root:
            return os.path.join(project_root, "教案")

    # 3. 回退到当前工作目录
    return os.path.join(cwd, "教案")


def _find_project_root() -> str:
    """
    寻找真正的 Claude Code 项目根目录。
    扫描 Desktop 上包含 .claude/settings.json（含 permissions）的目录。
    结果缓存避免重复扫描。

    Returns:
        str: 项目根目录路径，未找到返回 None
    """
    global _cached_project_root
    if _cached_project_root:
        return _cached_project_root

    # 优先：检查 CWD 的父目录链中是否有 .claude 项目
    cwd = os.getcwd()
    parts = cwd.replace('\\', '/').split('/')
    for i in range(len(parts), 0, -1):
        parent = '/'.join(parts[:i]).replace('/', '\\')
        if not parent or len(parent) < 3:
            continue
        claude_settings = os.path.join(parent, '.claude', 'settings.json')
        if os.path.isfile(claude_settings):
            try:
                with open(claude_settings, 'r', encoding='utf-8', errors='replace') as f:
                    content = f.read(1024)
                if '"permissions"' in content and '"additionalDirectories"' in content:
                    _cached_project_root = parent
                    return parent
            except (IOError, OSError):
                continue

    # 其次：扫描 Desktop 上的项目文件夹
    desktop = os.path.join(os.path.expanduser('~'), 'Desktop')
    if os.path.isdir(desktop):
        try:
            best_path = None
            best_mtime = 0
            for item in os.listdir(desktop):
                item_path = os.path.join(desktop, item)
                if not os.path.isdir(item_path):
                    continue
                claude_settings = os.path.join(item_path, '.claude', 'settings.json')
                if not os.path.isfile(claude_settings):
                    continue
                try:
                    with open(claude_settings, 'r', encoding='utf-8', errors='replace') as f:
                        content = f.read(1024)
                    if '"permissions"' in content:
                        # 用项目目录下最新 .jsonl 文件的时间戳作为活跃度指标
                        projects_dir = os.path.join(
                            os.path.expanduser('~'), '.claude', 'projects'
                        )
                        slug = item_path.replace(':', '-').replace('\\', '-').replace('.', '-')
                        proj_data_dir = os.path.join(projects_dir, slug)
                        if os.path.isdir(proj_data_dir):
                            jsonl_files = [
                                os.path.join(proj_data_dir, f)
                                for f in os.listdir(proj_data_dir)
                                if f.endswith('.jsonl')
                            ]
                            if jsonl_files:
                                mtime = max(os.path.getmtime(f) for f in jsonl_files)
                            else:
                                mtime = os.path.getmtime(item_path)
                        else:
                            mtime = os.path.getmtime(item_path)

                        if mtime > best_mtime:
                            best_path = item_path
                            best_mtime = mtime
                except (IOError, OSError):
                    continue
            if best_path:
                _cached_project_root = best_path
                return best_path
        except (PermissionError, OSError):
            pass

    return None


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
