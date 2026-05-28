# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

AI家教备课助手。通过对话引导收集学生信息，调用 Gitee.AI (MiniMax-M2.7) 生成教案内容，自动生成 Word 格式教案和 PPT 演示文稿。

## 架构概览

```
用户输入学生信息
       │
       ▼
generate_with_ai.py  (主程序，编排流程)
       │
       ├──────────────────┐
       ▼                  ▼
model_service.py     app.py (Word)
  (Gitee.AI API)     ppt_generator/ (PPT)
       │
       ▼
call_logs/ (JSONL 调用日志)
```

### 核心模块职责

**model_service.py** - Gitee.AI API 封���
- `GiteeAIModelService` 类封装 OpenAI 兼容格式的 API 调用
- `chat()` - 通用对话接口
- `generate_teaching_plan()` - 生成教案 JSON（含 JSON 修复逻辑）
- `generate_image()` - 图像生成 API（AI 配图）
- `get_call_stats()` - 统计 API 调用数据

**app.py** - Word 教案生成器
- `create_teaching_plan(student_info, plan_content, output_dir)` 生成 `.docx`
- 严格遵循 `templete.txt` 排版规范（A4、页边距、字体层级、表格样式）
- ���用 `python-docx`，动态导入（文件名含连字符无法直接 import）

**generate_with_ai.py** - 主程序
- `generate_teaching_plan_with_ai()` - 完整流程：AI生成 → Word → PPT
- `batch_generate()` - 批量生成多个学生教案
- 导入 PPT 生成器采用 try/except 降级方案

**ppt_generator/ppt_generator.py** - PPT 生成器（已实现）
- `create_teaching_ppt(student_info, plan_content, output_path, api_key)` 生成 `.pptx`
- 支持 AI 生成知识配图（需提供 api_key）
- 16:9 宽屏格式

## 项目文件位置

```
.claude/skills/tutoring_prep/
├── SKILL.md              # 技能定义（触发词：我要备课）
├── templete.txt          # Word 文档排版规范
└── scripts/
    ├── generate_with_ai.py   # 主程序入口
    ├── app.py                # Word 教案生成器
    ├── model_service.py      # Gitee.AI API 封装
    ├── ppt_generator/
    │   ├── __init__.py
    │   ├── ppt_generator.py  # PPT 生成器
    │   └── README.md
    ├── memory/
    │   ├── students.json       # 学生信息索引
    │   └── learning_plans.json # 长期学习计划
    └── call_logs/             # API 调用日志 (JSONL)
```

## 运行方式

```bash
# 主程序（直接生成示例教案）
python .claude/skills/tutoring_prep/scripts/generate_with_ai.py

# 或通过 skill 触发：用户说"我要备课"激活 tutoring_prep skill
```

## 依赖安装

```bash
pip install python-docx python-pptx Pillow requests python-dotenv
```

## 使用的模型与算力环境

- **模型服务商**：Gitee.AI
- **GPU算力**：沐曦GPU (MXGPU)
- **模型名称**：MiniMax-M2.7（注意：代码中使用连字符，非下划线）
- **API接口**：OpenAI兼容格式
- **API Endpoint**：https://api.gitee.com/v1
- **API 密钥**：配置在 `.env` 文件 `GITEE_AI_API_KEY`

## 文件输出

- 生成的教案输出到项目根目录下 `教案` 文件夹（自动创建）
- Word 教案：`{学生姓名}_{课题}_教案.docx`
- PPT 演示文稿：`{学生姓名}_{课题}_教案.pptx`
- AI 配图：`{学生姓名}_{课题}_配图_{序号}.png`

## 注意事项

- Word 生成依赖 `templete.txt` 排版规范，修改规范需同步更新 `app.py`
- PPT 配图生成需要有效的 Gitee.AI API 密钥
- `app.py` 通过 `importlib.util` 动态导入（因文件名含连字符）