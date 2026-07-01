# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

AI家教备课助手。通过对话引导收集学生信息，调用 Gitee.AI (MiniMax-M2.7) 生成教案内容，自动生成 Word 格式教案和 PPT 演示文稿。支持 GeoGebra 数学图形引擎自动生成函数图像和几何示意图（数学/理科科目），支持 LaTeX 数学符号自动书面化转换（上标/下标/希腊字母/根号/分数等）。

## 架构概览

```
用户输入学生信息
       │
       ▼
generate_with_ai.py  (主程序，编排流程)
       │
       ├──────────────────┬──────────────────┐
       ▼                  ▼                  ▼
model_service.py     app.py (Word)      math_image_service.py
  (Gitee.AI API)     ppt_generator/     (skills/math_image)
       │               (PPT)             (GeoGebra 数学图)
       ▼                  │                  │
call_logs/               │                  │
  (JSONL)                ▼                  ▼
                  math_normalizer.py    教案/配图文件
                  (数学符号书面化)          (.png)
```

### 核心模块职责

**model_service.py** - Gitee.AI API 封装
- `GiteeAIModelService` 类封装 OpenAI 兼容格式的 API 调用
- `chat()` - 通用对话接口
- `generate_teaching_plan()` - 生成教案 JSON（含 JSON 修复逻辑 + illustration 配图规格字段）
- `generate_image()` - 图像生成 API（AI 配图）
- `get_call_stats()` - 统计 API 调用数据

**math_normalizer.py** - 数学符号书面化工具
- `latex_to_unicode()` - 将 LaTeX 风格标记转为 Unicode 书面数学符号（上标/下标/希腊字母/根号/分数等）
- `normalize_plan_content()` - 递归遍历教案 JSON 自动转换所有字符串字段

**math_image_service.py** - 数学图片安全服务
- `MathImageService` 类封装 GeoGebra 图片生成能力
- `generate_from_ai_illustration_spec()` - 根据 AI 生成的 illustration 规格生成配图
- `generate_image_for_plan()` - 批量遍历教案生成所有配图，返回 image_map
- `generate_for_knowledge_point()` - 根据知识点生成函数图像配图
- `generate_for_example()` - 根据例题生成几何图形配图

**app.py** - Word 教案生成器
- `create_teaching_plan(student_info, plan_content, output_dir, image_map)` 生成 `.docx`
- 严格遵循 `templete.txt` 排版规范（A4、页边距、字体层级、表格样式）
- 自动调用 `latex_to_unicode()` 转换数学符号
- 支持插入 GeoGebra 配图（知识点配图 + 例题配图）
- 使用 `python-docx`，动态导入（文件名含连字符无法直接 import）

**generate_with_ai.py** - 主程序
- `generate_teaching_plan_with_ai()` - 完整流程：AI生成 → 数学符号规范化 → GeoGebra配图 → Word → PPT
- `batch_generate()` - 批量生成多个学生教案
- 导入 PPT 生成器采用 try/except 降级方案
- GeoGebra 生图失败不影响文档生成（容错降级）

**ppt_generator/ppt_generator.py** - PPT 生成器（已实现）
- `create_teaching_ppt(student_info, plan_content, output_path, api_key, image_map)` 生成 `.pptx`
- 支持 AI 生成知识配图（需提供 api_key），优先使用 GeoGebra 配图
- 自动调用 `latex_to_unicode()` 转换数学符号
- 16:9 宽屏格式

**geogebra_generator/geogebra_api.py** - GeoGebra 数学图形引擎 (skills/math_image)
- `generate_math_image()` - 2D 函数/几何图形生成（Pillow + numpy 渲染）
- `generate_3d_math_image()` - 3D 曲面图生成（含颜色映射、视角控制）
- `MathPlotter` / `MathPlotter3D` - 底层绘图引擎
- `GGB3DExporter` - GeoGebra 风格 3D 导出器（支持脚本命令）

## 项目文件位置

```
skills/tutoring_prep/
├── SKILL.md              # 技能定义（触发词：我要备课）
├── templete.txt          # Word 文档排版规范
├── scripts/
│   ├── generate_with_ai.py   # 主程序入口
│   ├── app.py                # Word 教案生成器
│   ├── math_normalizer.py    # 数学符号书面化工具
│   ├── local_model_service.py # 本地模式工具（build_prompt/create_response_file）
│   ├── local_run.py          # 本地模式文档生成
│   ├── memory_manager.py     # 学生信息管理
│   ├── utils.py              # 工具函数
│   ├── model_service.py      # Gitee.AI API 封装
│   ├── ppt_generator/
│   │   ├── __init__.py
│   │   ├── ppt_generator.py  # PPT 生成器
│   │   └── README.md
│   ├── local_requests/       # 本地模式生成的计划文件（供--plan-content使用）
│   ├── call_logs/            # API 调用日志 (JSONL)
│   ├── generation_reports/   # 生成报告
│   └── memory/
│       ├── students.json     # 学生信息索引
│       └── learning_plans.json # 长期学习计划

skills/math_image/           # 配图 Skill
├── SKILL.md
└── scripts/
    ├── image_generator.py
    └── geogebra_generator/
        ├── geogebra_api.py
        ├── validators.py
        ├── demo.py
        └── 数学图片生成经验.md
```

## 运行方式

```bash
# 主程序（直接生成示例教案）
python skills/tutoring_prep/scripts/generate_with_ai.py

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
- **API Endpoint**：https://ai.gitee.com/v1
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