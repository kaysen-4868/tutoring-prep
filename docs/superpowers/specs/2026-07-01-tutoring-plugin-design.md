# AI 家教备课助手 — Claude Code 插件设计文档

## 概述

为「备课.skill」项目创建标准 Claude Code 插件包，使技能可以通过自然语言触发词和场景描述被自动发现和唤醒。

## 动机

现有项目以 SKILL.md 定义技能工作流，但缺乏标准插件清单和自动发现机制。创建一个轻量插件包后，Claude Code 可以在会话中自动识别用户意图（如「帮我准备明天的数学课」）并唤醒备课技能，无需用户手动输入特定命令。

## 方案选择

**最小增强方案（方案 A）**：在 `.claude/plugins/tutoring-prep/` 目录下新增 3 个文件：
- `plugin.json` — 插件清单（触发词、场景模式、配置）
- `SKILL.md` — 精简版技能引导流程
- `README.md` — 人类可读的文档

不修改任何现有代码。

## 文件设计

### 1. plugin.json

插件清单文件，用于 Claude Code 的自动发现和触发词匹配。

```json
{
  "name": "tutoring-prep",
  "displayName": "AI 家教备课助手",
  "version": "1.0.0",
  "description": "专业家教备课助手。通过对话引导收集学生信息，自动生成 Word 教案和 PPT。",
  "author": "备课.skill",
  "license": "MIT",
  "triggers": {
    "keywords": ["我要备课", "备课", "生成教案", "写教案", "教案"],
    "patterns": [
      "帮(我)?(准备|写|生成)(一(份|个))?教案",
      "给.*(学生|孩子).*(准备|写|生成).*(教案|课)",
      "我需要.*(教案|备课)",
      "(明天|下周).*(课|上课).*(准备|教案)",
      "(老师|家长).*(帮忙|需要).*(备课|教案)"
    ],
    "scenarios": [
      "家长说「帮我准备明天的数学课」",
      "老师说「我需要一份初三物理的教案」",
      "家教说「给小明准备一次函数复习课的教案」",
      "学生说「帮我生成一份椭圆知识点的教案」"
    ]
  },
  "skills": [
    {
      "name": "tutoring_prep",
      "triggers": ["我要备课", "备课"],
      "entry": "SKILL.md"
    },
    {
      "name": "math_image",
      "triggers": ["生成配图", "帮我画图", "配图"],
      "entry": "math_image/SKILL.md"
    }
  ],
  "entry": "SKILL.md",
  "config": {
    "output_dir": "教案/",
    "memory_dir": "tutoring_prep/scripts/memory/"
  }
}
```

**设计要点：**
- `keywords` — 精确关键词匹配
- `patterns` — 正则匹配自然语言变体
- `scenarios` — 示例场景描述，帮助 Claude 理解触发上下文
- `skills` — 声明插件包含的子技能及其独立触发词

### 2. SKILL.md（精简版）

精简版技能定义，聚焦核心引导流程，详细规范通过引用给出。保留完整的 frontmatter 元数据以兼容 Claude Code 技能发现机制。

**设计要点：**
- frontmatter 与现有 `tutoring_prep/SKILL.md` 保持一致
- 核心流程压缩为三级标题：信息收集 → 制定计划 → 单次备课
- 关键规则列表（分步引导、确认先行、自动存储等）
- 详细规范通过「参见」引用（templete.txt、PPT README 等）
- 明确 math_image 配图协作关系

### 3. README.md

标准插件说明文档，包含：
- 插件简介
- 技能列表（表格）
- 快速开始
- 文件输出说明
- 前提条件
- 项目结构
- 相关技能引用

## 与现有系统的关系

- 插件目录 `.claude/plugins/tutoring-prep/` 与现有 `.claude/settings.json` 平级
- 不修改 `tutoring_prep/SKILL.md`（保留原有完整版技能定义）
- 不修改任何 Python 脚本
- 插件中的 SKILL.md 是精简版，与原版互补

## 技术决策

1. **触发词 vs 场景模式**：同时使用 keywords（精确匹配）和 patterns（正则匹配），覆盖用户不经意的自然表达
2. **精简 vs 完整 SKILL.md**：选择精简版，避免重复维护两份完整文档，详细规范通过引用指向原版
3. **两个子 skill 声明**：在 plugin.json 中同时声明 tutoring_prep 和 math_image，使配图功能也可通过插件发现
