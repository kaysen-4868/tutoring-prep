# -*- coding: utf-8 -*-
"""
学生数据与学习计划统一管理模块

职责分工：
- students.json: 只存储学生基础信息（name / grade / subject / 等）
- learning_plans.json: 只存储学习计划数据（chapters 章节进度），
  不再重复存储学生基础字段，通过 student_name 关联到 students.json

新旧格式兼容：
  - 读取旧版 learning_plans.json（含重复的 student 字段）时自动迁移
  - 写入时始终使用新格式
"""
import os
from datetime import datetime
from typing import Optional

from utils import get_scripts_dir, safe_json_read, safe_json_write


# ===== 路径常量 =====

_MEMORY_DIR = os.path.join(get_scripts_dir(), "memory")
_STUDENTS_FILE = os.path.join(_MEMORY_DIR, "students.json")
_PLANS_FILE = os.path.join(_MEMORY_DIR, "learning_plans.json")

# 学习计划新格式中保留的必要字段（仅计划特有，不包含学生基础信息）
_PLAN_ONLY_FIELDS = {"student_name", "created_at", "last_updated", "chapters"}

# 旧版 learning_plans.json 中重复的学生基础字段列表（迁移时用于剥离）
_OLD_DUPLICATE_FIELDS = {
    "grade", "subject", "textbook", "school_type", "exam_type",
    "weak_points", "learning_style", "teaching_style", "duration",
}


def _ensure_memory_dir():
    """确保 memory 目录存在"""
    os.makedirs(_MEMORY_DIR, exist_ok=True)


# ===== students.json 操作 =====

def load_students_data() -> dict:
    """
    加载 students.json 全部数据

    Returns:
        dict: 包含 _metadata 和 students 字段的字典
    """
    _ensure_memory_dir()
    if not os.path.exists(_STUDENTS_FILE):
        return {
            "_metadata": {
                "description": "学生信息记忆索引",
                "version": "1.0",
            },
            "students": {},
        }
    try:
        return safe_json_read(_STUDENTS_FILE)
    except (FileNotFoundError, ValueError):
        return {"_metadata": {}, "students": {}}


def save_students_data(data: dict) -> bool:
    """
    保存 students.json 全部数据

    Args:
        data: 包含 _metadata 和 students 字段的字典

    Returns:
        bool: 是否保存成功
    """
    _ensure_memory_dir()
    try:
        safe_json_write(_STUDENTS_FILE, data)
        return True
    except IOError:
        return False


def load_student_info(name: str) -> Optional[dict]:
    """
    按姓名加载单个学生信息

    Args:
        name: 学生姓名

    Returns:
        Optional[dict]: 学生信息字典，不存在则返回 None
    """
    data = load_students_data()
    return data.get("students", {}).get(name)


def save_student_info(student_info: dict) -> bool:
    """
    保存/更新单个学生信息到 students.json

    Args:
        student_info: 学生信息字典，至少包含 'name' 字段

    Returns:
        bool: 是否保存成功
    """
    data = load_students_data()
    if "students" not in data:
        data["students"] = {}

    student_name = student_info.get("name", "未知学生")
    data["students"][student_name] = {
        "name": student_info.get("name", ""),
        "grade": student_info.get("grade", ""),
        "subject": student_info.get("subject", ""),
        "textbook": student_info.get("textbook", ""),
        "topic": student_info.get("topic", ""),
        "school_type": student_info.get("school_type", ""),
        "exam_type": student_info.get("exam_type", ""),
        "weak_points": student_info.get("weak_points", ""),
        "learning_style": student_info.get("learning_style", ""),
        "teaching_style": student_info.get("teaching_style", ""),
        "duration": student_info.get("duration", 60),
        "last_updated": datetime.now().strftime("%Y-%m-%d"),
    }
    data["_metadata"]["last_updated"] = datetime.now().strftime("%Y-%m-%d")
    return save_students_data(data)


def list_students() -> list:
    """
    列出所有已存储的学生姓名

    Returns:
        list: 学生姓名列表
    """
    data = load_students_data()
    return list(data.get("students", {}).keys())


# ===== learning_plans.json 操作 =====

def _load_plans_raw() -> dict:
    """
    加载 learning_plans.json 原始数据（含新旧格式兼容）

    Returns:
        dict: 包含 _metadata 和 plans 字段
    """
    _ensure_memory_dir()
    if not os.path.exists(_PLANS_FILE):
        return {
            "_metadata": {
                "description": "学生学习计划索引",
                "version": "2.0",
            },
            "plans": {},
        }
    try:
        return safe_json_read(_PLANS_FILE)
    except (FileNotFoundError, ValueError):
        return {"_metadata": {"version": "2.0"}, "plans": {}}


def _migrate_plan_entry(entry: dict) -> dict:
    """
    将旧版学习计划条目迁移为新格式（删除重复的学生基础字段）

    旧版格式在 learning_plans 中完整保存了 grade / subject / 等字段，
    新版只保留 plan 特有字段，学生基础信息统一从 students.json 获取。

    Args:
        entry: 旧版或新版的学习计划条目

    Returns:
        dict: 整洁的新版学习计划条目
    """
    if not isinstance(entry, dict):
        return entry

    # 检测是否旧版（含有重复字段）
    has_old_fields = bool(_OLD_DUPLICATE_FIELDS & set(entry.keys()))

    if has_old_fields:
        # 保留 plan-only 字段，剥离重复字段
        new_entry = {}
        for key in _PLAN_ONLY_FIELDS:
            if key in entry:
                new_entry[key] = entry[key]
        # 确保必要字段存在
        if "created_at" not in new_entry:
            new_entry["created_at"] = entry.get("last_updated", datetime.now().strftime("%Y-%m-%d"))
        if "chapters" not in new_entry:
            new_entry["chapters"] = []
        return new_entry

    return entry


def load_learning_plan(name: str) -> Optional[dict]:
    """
    按学生姓名加载学习计划

    自动处理新旧格式迁移，返回的条目只包含 plan-only 字段，
    学生基础信息需要调用 load_student_info() 获取。

    Args:
        name: 学生姓名

    Returns:
        Optional[dict]: 学习计划条目（含 chapters），不存在则返回 None
    """
    data = _load_plans_raw()
    entry = data.get("plans", {}).get(name)
    if entry is None:
        return None
    return _migrate_plan_entry(entry)


def save_learning_plan(student_name: str, chapters: list,
                       created_at: Optional[str] = None) -> bool:
    """
    保存/更新学习计划（新格式，不含重复的学生基础字段）

    Args:
        student_name: 学生姓名
        chapters: 章节列表，每项为 {"id": int, "name": str, "status": str, ...}
        created_at: 创建时间，不传则使用当前时间

    Returns:
        bool: 是否保存成功
    """
    data = _load_plans_raw()
    if "plans" not in data:
        data["plans"] = {}

    now = datetime.now().strftime("%Y-%m-%d")

    if student_name in data["plans"]:
        # 更新已有计划
        entry = _migrate_plan_entry(data["plans"][student_name])
        entry["chapters"] = chapters
        entry["last_updated"] = now
    else:
        # 创建新计划
        entry = {
            "student_name": student_name,
            "created_at": created_at or now,
            "last_updated": now,
            "chapters": chapters,
        }

    data["plans"][student_name] = entry
    data["_metadata"]["last_updated"] = now
    data["_metadata"]["version"] = "2.0"

    _ensure_memory_dir()
    try:
        safe_json_write(_PLANS_FILE, data)
        return True
    except IOError:
        return False


def update_learning_plan_chapter(student_name: str, chapter_id: int,
                                 status: str = "completed") -> bool:
    """
    更新学习计划中单个章节的状态

    Args:
        student_name: 学生姓名
        chapter_id: 章节 ID
        status: 新状态 (pending / in_progress / completed)

    Returns:
        bool: 是否更新成功
    """
    data = _load_plans_raw()
    if student_name not in data.get("plans", {}):
        return False

    entry = _migrate_plan_entry(data["plans"][student_name])
    chapters = entry.get("chapters", [])
    found = False
    for chapter in chapters:
        if chapter.get("id") == chapter_id:
            chapter["status"] = status
            if status == "completed":
                chapter["completed_at"] = datetime.now().strftime("%Y-%m-%d")
            found = True
            break

    if not found:
        return False

    entry["last_updated"] = datetime.now().strftime("%Y-%m-%d")
    data["plans"][student_name] = entry
    data["_metadata"]["last_updated"] = entry["last_updated"]

    _ensure_memory_dir()
    try:
        safe_json_write(_PLANS_FILE, data)
        return True
    except IOError:
        return False


def get_student_full_info(name: str) -> Optional[dict]:
    """
    获取学生的完整信息（合并学生信息和学习计划）

    如果同时存在 students.json 和 learning_plans.json 的记录，
    则合并返回，学习计划中的 chapters 数据也会包含在内。

    Args:
        name: 学生姓名

    Returns:
        Optional[dict]: 合并后的完整信息，不存在则返回 None
    """
    student = load_student_info(name)
    plan = load_learning_plan(name)

    if student is None and plan is None:
        return None
    if student is None:
        return plan
    if plan is None:
        return student

    # 合并：学生信息为基础，追加学习计划字段
    result = dict(student)
    for key in _PLAN_ONLY_FIELDS:
        if key in plan:
            result[key] = plan[key]
    return result
