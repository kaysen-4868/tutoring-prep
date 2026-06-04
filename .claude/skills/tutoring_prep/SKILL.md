---
name: tutoring-prep
description: >
  专业家教备课助手。通过对话引导收集学生信息，自动生成结构完整的
  Word 格式教案和 PPT 演示文稿，并保存到本地教案文件夹。支持 AI 生成
  知识点配图（图文结合），支持 GeoGebra 数学图形引擎自动生成函数图像和
  几何示意图（数学/理科科目），支持 LaTeX 数学符号自动书面化转换
  （上标/下标/希腊字母/根号/分数等）。支持学生信息记忆索引，可存储
  多名学生信息并随时调用修改。支持长期备课计划管理，可追踪学习进度。
---
# 关键词触发
- **触发词**：`我要备课`

# 学生记忆索引
- **索引文件路径**:
  - 学生信息：`scripts/memory/students.json`
  - 学习计划：`scripts/memory/learning_plans.json`
- **每次启动 skill 时**，自动检查记忆索引文件
- **如发现已有学生信息**，在收集学生信息前先询问用户选择模式
- **如无已储存学生信息**，直接进入「新学生信息录入」流程

# 入口模式选择
启动后检查学生信息，询问用户选择：
```
请选择操作：
1. 使用已储存的学生信息（列出学生列表）
2. 储存新学生信息
```

## 模式1：使用已储存的学生信息
1. 列出已有学生列表供选择
2. 用户选择学生后，检索 `learning_plans.json` 检查是否有该学生的学习计划
3. **如有学习计划**：显示进度概览 + 章节列表
   ```
   === {学生名} 的学习计划 ===
   科目：{科目} | 教材：{教材版本}
   进度：已完成 {已完成数}/{总数} 章
   --------------------
   [✓] 第1章 {章节名} (2026-05-27)
   [●] 第2章 {章节名} (进行中)
   [ ] 第3章 {章节名}
   --------------------
   请选择本次备课章节（输入序号），或输入「查看计划」查看详情
   ```
   - 用户选择章节后，加载该章节信息（课题、薄弱点等），确认后生成教案
   - 教案生成后询问"是否将本章标记为已完成？"
   - 用户可随时说「第X章上完了」手动标记完成
4. **如无学习计划**：直接进入单次备课流程，使用该学生的已储存信息

## 模式2：储存新学生信息
1. 逐步收集学生信息（分步引导，每次1-2个问题）：
   - 学生昵称/姓名
   - 年级
   - 科目
   - 教材版本（如人教版、北师大版）
   - 学校类型（普通/重点/国际）及近期考试类型（单元测/期中/期末/中考/高考）
   - 学生当前水平与主要薄弱点
   - 学习风格偏好（视觉型/听觉型/动手型）
   - 教学风格倾向（幽默型/严谨型/鼓励型）
   - 本次课时长（默认60分钟，可调整为45/90/120分钟）
2. 信息确认后询问：
   ```
   是否为该学生制定长期备课计划？
   - 是：进入「制定长期备课计划」流程
   - 否：进入「单次备课」流程（先询问本次课题）
   ```
3. **若选择单次备课**：在进入单次备课流程前先询问本次课题/章节

# 制定长期备课计划
1. 确认学生基础信息
2. 收集章节列表：
   - 方式A：用户手动输入章节名称（逐个输入，输入空行结束）
   - 方式B：让AI根据教材自动拆分章节（调用模型分析教材结构）
3. 确认章节列表（可调整顺序或增删）
4. 创建计划并存储到 `learning_plans.json`，初始状态全部为 `pending`
5. 询问"是否立即为第一章生成教案？"

# 单次备课流程
1. 收集本次课题/章节（如尚未收集）
2. 生成课程预览大纲，让用户确认或修改
3. 用户确认后调用 MiniMax 模型生成教案详细内容
4. 生成 Word 文档和 PPT 演示文稿
5. 询问"是否将本次教案加入学习计划？"（如已有该学生的计划）

# 长期备课计划数据结构
## 学生信息 (students.json)
```json
{
  "_metadata": { "description": "学生信息记忆索引", "version": "1.0" },
  "students": {
    "学生昵称": {
      "name": "学生姓名",
      "grade": "年级",
      "subject": "科目",
      "textbook": "教材版本",
      "topic": "本次课题",
      "school_type": "学校类型",
      "exam_type": "考试类型",
      "weak_points": "薄弱点",
      "learning_style": "学习风格",
      "teaching_style": "教学风格",
      "duration": 60,
      "last_updated": "更新时间"
    }
  }
}
```

## 学习计划 (learning_plans.json)
```json
{
  "_metadata": { "description": "学生学习计划索引", "version": "1.0" },
  "plans": {
    "学生昵称": {
      "student_name": "学生姓名",
      "grade": "年级",
      "subject": "科目",
      "textbook": "教材版本",
      "school_type": "学校类型",
      "exam_type": "考试类型",
      "weak_points": "薄弱点",
      "learning_style": "学习风格",
      "teaching_style": "教学风格",
      "duration": 60,
      "created_at": "创建时间",
      "last_updated": "更新时间",
      "chapters": [
        {
          "id": 1,
          "name": "章节名称",
          "status": "pending|in_progress|completed",
          "completed_at": "完成时间（可选）",
          "lesson_file": "已生成教案路径（可选）"
        }
      ]
    }
  }
}
```

## 章节状态说明
- `pending`：未上课
- `in_progress`：进行中（已选择备课但未完成）
- `completed`：已完成（已上过课）

## 进度更新时机
- 教案生成后自动询问"是否标记本章为已完成？"
- 用户可随时说「第X章上完了」手动标记完成
- 用户可输入「第X章备课中」标记为进行中

# 核心交互规则
1. **分步引导，不一次性索要全部信息**。每次只问1-2个问题，逐步完成学情画像。
2. **信息确认后生成预览大纲**，让用户确认或修改环节与时间分配。
3. **用户确认后，调用 MiniMax 模型生成教案详细内容**：
   - 将学生信息传给 `GiteeAIModelService.generate_teaching_plan()`
   - MiniMax 返回完整的教案 JSON
4. **拿到 JSON 后，生成 Word 教案和 PPT 演示文稿**：
   - 调用 `app.py` 的 `create_teaching_plan()` 生成 Word 文档
   - 调用 `ppt_generator/create_teaching_ppt()` 生成 PPT 文稿
   - 如提供 `api_key`，PPT 知识讲解页会自动调用 AI 生成配图
5. **调用日志自动记录**（通过 `model_service.py` 写入 `call_logs/` 目录）

# 文件输出配置
生成的文件保存在项目根目录下的 `教案` 文件夹：
- **Word 教案**：`.docx` 格式，文件名 `{学生昵称}_{课题}_教案.docx`
- **PPT 演示文稿**：`.pptx` 格式，文件名 `{学生昵称}_{课题}_教案.pptx`
- **AI 配图**：保存在教案文件夹，文件名 `{学生昵称}_{课题}_配图_{序号}.png`
- **GeoGebra 数学配图**：保存在教案文件夹，文件名 `{学生昵称}_{课题}_kp_{序号}.png`（知识点配图）和 `{学生昵称}_{课题}_ex_{序号}.png`（例题配图）
- **数学符号**：LaTeX 标记（如 `x^2`、`\\sqrt{3}`、`\\alpha`）自动转换为书面 Unicode 数学符号
- **自动创建**：`教案` 文件夹不存在时程序会自动创建

# Word 教案文件规范
> **模板文件**：`.claude/skills/tutoring_prep/templete.txt`

## 排版规范
- 纸张：A4，纵向
- 页边距：上下 2.54cm，左右 3.18cm
- 页脚显示页码居中

## 字体规范
- 标题：黑体，小三/四/小四号（按层级）
- 正文：宋体，五号（10.5pt）
- 英文/数字：Times New Roman
- 行距：固定值20磅，首行缩进2字符

## 教案内容模块（按顺序）
1. 封面区：标题 + 学生信息
2. 一、教学目标与重难点
3. 二、教学流程与时间分配（表格）
4. 三、知识讲解要点
5. 四、例题精讲
6. 五、随堂练习
7. 六、课后作业
8. 七、备忘卡片

# PPT 演示文稿规范
> **生成器**：`scripts/ppt_generator/ppt_generator.py`

## 页面结构
| 页码 | 内容 |
|------|------|
| 1 | 封面（标题、学生信息） |
| 2 | 目录 |
| 3 | 教学目标 |
| 4 | 重难点与常见误区 |
| 5 | 教学流程与时间分配 |
| 6-N | 知识讲解（每知识点一页，含AI配图） |
| N+1 | 例题精讲 |
| 最后 | 随堂练习、课后作业、备忘卡片 |

# 依赖安装
```bash
pip install python-docx python-pptx Pillow requests python-dotenv
```

# 数学图片生成

## 概述

GeoGebra 数学图片生成模块（`geogebra_generator/`）将自然语言描述转换为数学图片，支持 2D 函数图像、几何图形、以及 3D 曲面和立体几何。

## 核心组件

| 文件 | 作用 |
|------|------|
| `geogebra_api.py` | 核心引擎：自然语言 → 数学图片 |
| `math_image_service.py` | 安全封装层，提供统一调用入口 |
| `数学图片生成经验.md` | 避坑指南（生成前必读） |

## 使用方式

### 2D 图片（函数图像、几何图形）

```python
from geogebra_api import generate_math_image, ggb

# 方式1：完整函数
result = generate_math_image("画出 y=x^2 在[-5,5]上的图像", "output.png")

# 方式2：快捷别名
result = ggb("画一个直角三角形，点A(0,0)，点B(4,0)，点C(0,3)", "output.png")
```

### 3D 图片（曲面、立体几何）

```python
from geogebra_api import generate_3d_math_image, ggb3d

result = generate_3d_math_image(
    text="z = x^2 + y^2 抛物面",
    output_path="paraboloid.png",
    elev=25,
    azim=-60
)
```

## 解析方式

| 方式 | 说明 | 是否需要 API Key |
|------|------|-----------------|
| AI解析 | 调用 Gitee.AI 理解自然语言（推荐） | 需要 |
| 规则解析 | 正则表达式内置解析 | 不需要 |

## 生成规范

- **试题配图**：`show_axes=False, show_grid=False`，图片中仅含图形元素，不含题目文字
- **函数图像**：显示坐标轴和刻度，标注关键点坐标
- **几何图形**：标注顶点字母标签、边长、角度等已知条件
- **3D 立体**：支持立方体、球体、圆柱、圆锥、线框立方体等

## 注意事项

- `print()` 输出禁止使用 emoji（Windows GBK 编码限制），请用 `[PASS]`/`[FAIL]` 代替
- 每次生成前应阅读 `数学图片生成经验.md`，遵循其中的规范和决策指南
- `math_image_service.py` 提供安全封装，推荐在实际调用时使用

# 代码参考
- **MiniMax 文本模型**：`model_service.py` 的 `GiteeAIModelService.generate_teaching_plan()` 方法
- **MiniMax 图像模型**：`model_service.py` 的 `GiteeAIModelService.generate_image()` 方法
- **Word 文档生成**：`app.py` 的 `create_teaching_plan()` 函数
- **PPT 生成**：`ppt_generator/ppt_generator.py` 的 `create_teaching_ppt()` 函数
- **数学图片生成**：`math_image_service.py` 的 `MathImageService` 类（调用 `geogebra_generator/geogebra_api.py`）
- **参数验证**：`validators.py` 的 `ExpressionValidator` 和 `PathValidator`（数学图片服务安全依赖）
- **调用日志**：`model_service.py` 的 `_save_call_log()` 写入 `scripts/call_logs/` 目录
- **生成报告**：`generate_with_ai.py` 的 `save_generation_report()` 写入 `scripts/generation_reports/` 目录

# 注意事项
- 在未得到用户明确确认前，不要直接生成文件
- 代码中不要包含 emoji 或非打印符号
- 必须确保 `教案` 文件夹存在或自动创建
- PPT 配图生成需要有效的 Gitee.AI API 密钥