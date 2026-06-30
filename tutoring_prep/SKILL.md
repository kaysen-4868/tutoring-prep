---
name: tutoring_prep
description: >
  专业家教备课助手。通过对话引导收集学生信息，自动生成结构完整的
  Word 格式教案和 PPT 演示文稿，并保存到本地教案文件夹。支持 LaTeX
  数学符号自动书面化转换（上标/下标/希腊字母/根号/分数等）。支持学生
  信息记忆索引，可存储多名学生信息并随时调用修改。支持长期备课计划管理，
  可追踪学习进度。数学/理科配图由独立的 math_image skill 负责生成。
  支持两种运行模式：Gitee.AI API 模式和本地模式（由主 AI 直接生成教案）。
---

# 🎯 触发词

- **`我要备课`**

---

# ⚙️ 运行模式

程序支持两种模式，启动时自动检测 API Key 决定：

## 🔵 模式 1：Gitee.AI API 模式

- 需配置 `GITEE_AI_API_KEY`
- 调用 MiniMax-M2.7 模型生成教案
- `信息收集 → AI 生成 → 文档生成`

## 🟢 模式 2：本地模式（无需 API Key）

- 由 Claude Code（主 AI）直接生成
- 通过文件机制通信：
  - **请求文件** → `local_requests/{学生}_{课题}_request.json`
  - **响应文件** → `local_requests/{学生}_{课题}_response.json`（由主 AI 通过 `LocalModelService.create_response_file()` 写入）
- 流程：`信息收集 → 写入请求 → 等待响应 → 读取教案 → 文档生成`
- 处理完成后响应文件自动归档到 `archive/` 子目录

> 检测到 API Key 空值或无效时，自动询问用户选择运行模式。

---

# 🧠 学生记忆索引

| 数据 | 存储路径 |
|------|----------|
| 学生信息 | `scripts/memory/students.json` |
| 学习计划 | `scripts/memory/learning_plans.json` |

每次启动 skill 时，自动检查记忆索引文件：
- **已有学生信息** → 先询问用户选择「使用已存储」或「新建」
- **无已存储学生** → 直接进入「新学生信息录入」

---

# 🚪 入口流程

```
请选择操作：
  1. 使用已储存的学生信息
  2. 储存新学生信息
```

## 1️⃣ 使用已储存的学生信息

1. 列出已有学生列表供选择
2. 检索 `learning_plans.json` 检查是否有该学生的学习计划
3. **如有学习计划** → 显示进度概览 + 章节列表：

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

   - 选择章节 → 加载信息（课题、薄弱点等）→ 确认后生成教案
   - 生成后询问「是否将本章标记为已完成？」（用户也可随时说「第X章上完了」手动标记）
4. **无学习计划** → 直接进入单次备课流程，使用该学生的已储存信息

## 2️⃣ 储存新学生信息

分步引导收集，每次只问 **1~2 个问题**：

| 步骤 | 采集内容 |
|------|----------|
| ① | 学生昵称 / 姓名 |
| ② | 年级 |
| ③ | 科目 |
| ④ | 教材版本（人教版 / 北师大版 等） |
| ⑤ | 学校类型（普通 / 重点 / 国际）+ 近期考试类型（单元测 / 期中 / 期末 / 中考 / 高考） |
| ⑥ | 当前水平与主要薄弱点 |
| ⑦ | 学习风格偏好（视觉型 / 听觉型 / 动手型） |
| ⑧ | 教学风格倾向（幽默型 / 严谨型 / 鼓励型） |
| ⑨ | 本次课时长（默认 60min，可调 45/90/120） |

确认信息后询问：

```
是否为该学生制定长期备课计划？
  → 是：进入「制定长期备课计划」流程
  → 否：进入「单次备课」流程（先询问本次课题）
```

**若选择单次备课**：在进入流程前先询问本次课题/章节。

---

# 📋 制定长期备课计划

1. 确认学生基础信息
2. 收集章节列表：
   - **A.** 用户手动输入章节名称（逐条输入，空行结束）
   - **B.** AI 根据教材自动拆分章节（调用模型分析教材结构）
3. 确认章节列表（可调整顺序或增删）
4. 创建计划 → 存储到 `learning_plans.json`（初始状态全部 `pending`）
5. 询问「是否立即为第一章生成教案？」

---

# 📝 单次备课流程

1. 收集本次课题/章节（如尚未收集）
2. 生成课程预览大纲 → 用户确认或修改
3. 用户确认后调用模型生成详细教案：
   - **API 模式** → `GiteeAIModelService.generate_teaching_plan()`
   - **本地模式** → 写入请求文件 → 主 AI 生成后通过 `LocalModelService.create_response_file()` 写入响应
4. 生成 Word 文档 + PPT 演示文稿
5. 询问「是否将本次教案加入学习计划？」（如已有该学生计划）
6. 数学/理科教案 → 提示用户可用 `math_image` skill 生成配图

---

# 🗄️ 数据结构

## 学生信息（`students.json`）

```json
{
  "_metadata": { "description": "学生信息记忆索引", "version": "1.0" },
  "students": {
    "学生昵称": {
      "name": "姓名", "grade": "年级", "subject": "科目",
      "textbook": "教材版本", "topic": "本次课题",
      "school_type": "学校类型", "exam_type": "考试类型",
      "weak_points": "薄弱点",
      "learning_style": "学习风格", "teaching_style": "教学风格",
      "duration": 60, "last_updated": "更新时间"
    }
  }
}
```

## 学习计划（`learning_plans.json`）

```json
{
  "_metadata": { "description": "学生学习计划索引", "version": "1.0" },
  "plans": {
    "学生昵称": {
      "student_name": "姓名", "grade": "年级", "subject": "科目",
      "textbook": "教材版本",
      "school_type": "学校类型", "exam_type": "考试类型",
      "weak_points": "薄弱点",
      "learning_style": "学习风格", "teaching_style": "教学风格",
      "duration": 60, "created_at": "创建时间", "last_updated": "更新时间",
      "chapters": [
        { "id": 1, "name": "章节名称", "status": "pending",
          "completed_at": null, "lesson_file": null }
      ]
    }
  }
}
```

### 章节状态

| 状态 | 含义 | 说明 |
|------|------|------|
| `pending` | ⏳ 未上课 | 默认初始状态 |
| `in_progress` | 🔄 进行中 | 已选择备课但未完成 |
| `completed` | ✅ 已完成 | 已上过课 |

### 进度更新时机

- 教案生成后 → 自动询问「是否标记本章为已完成？」
- 用户随时说「第X章上完了」→ 手动标记完成
- 用户说「第X章备课中」→ 标记进行中

---

# 🤝 核心交互规则

1. **分步引导，不一次性索要全部信息** — 每次只问 1~2 个问题
2. **信息确认后生成预览大纲** — 让用户确认或修改环节与时间分配
3. **用户确认后** → 调用模型生成教案详细内容
4. **拿到 JSON 后** → 生成 Word + PPT（异常不影响另一份生成）
5. **调用日志自动记录** → 通过 `model_service.py` 写入 `call_logs/` 目录
6. **配图分离** → 提示用户将题目复制到 `math_image` skill 生成配图

---

# 📄 文件输出

所有产物自动保存到项目根目录下的 **`教案/`** 文件夹（自动创建）：

| 文件 | 格式 | 命名 |
|------|------|------|
| Word 教案 | `.docx` | `{姓名}_{课题}_教案.docx` |
| PPT 演示文稿 | `.pptx` | `{姓名}_{课题}_教案.pptx` |

> LaTeX 标记（`x^2`、`\sqrt{3}`、`\alpha` 等）自动转换为 Unicode 书面数学符号。

---

# 📐 Word 排版规范

> 模板文件：`tutoring_prep/templete.txt`

| 项目 | 规范 |
|------|------|
| 纸张 | A4 纵向 |
| 页边距 | 上下 2.54cm · 左右 3.18cm |
| 页脚 | 页码居中 |

## 字体层级

| 层级 | 字体 | 字号 | 对齐 |
|------|------|------|------|
| 文档主标题 | 黑体 | 小三号 | 居中 |
| 章节标题（二级） | 黑体 | 四号 | 左对齐 |
| 节标题（三级） | 黑体 | 小四号 | 左对齐 |
| 子标题（四级） | 宋体 | 小四号 | 左对齐 |
| 正文 | 宋体 | 五号 (10.5pt) | 左对齐，首行缩进2字 |

英文/数字使用 Times New Roman，行距固定值 20 磅。

## 教案内容模块（按顺序）

```
① 封面区（标题 + 学生信息）
② 一、教学目标与重难点
③ 二、教学流程与时间分配（表格）
④ 三、知识讲解要点
⑤ 四、例题精讲
⑥ 五、随堂练习
⑦ 六、课后作业
⑧ 七、备忘卡片
```

---

# 📽️ PPT 规范

> 生成器：`scripts/ppt_generator/ppt_generator.py`

| 页码 | 内容 |
|------|------|
| 1 | 封面（标题、学生信息） |
| 2 | 目录 |
| 3 | 教学目标 |
| 4 | 重难点与常见误区 |
| 5 | 教学流程与时间分配 |
| 6~N | 知识讲解（每知识点一页） |
| N+1 | 例题精讲 |
| 最后 | 随堂练习 · 课后作业 · 备忘卡片 |

---

# 📦 依赖

```bash
pip install python-docx python-pptx Pillow requests python-dotenv
```

---

# 🔗 相关 Skill

## `math_image` — 配图生成

如需生成数学/理科配图（函数图像、几何图形、3D 曲面），使用独立的 `math_image` skill：

- **触发词**：`生成配图`、`我需要配图`、`帮我画图`
- **使用方式**：用户直接输入题目或描述，skill 调用 GeoGebra 引擎生成图片
- **注意**：需用户手动将题目复制粘贴到该 skill

---

# 📁 代码参考

| 功能 | 模块 | 关键方法 |
|------|------|----------|
| Gitee.AI 文本模型 | `model_service.py` | `GiteeAIModelService.generate_teaching_plan()` |
| 本地模式服务 | `local_model_service.py` | `generate_teaching_plan()` / `create_response_file()` / `get_pending_requests()` |
| Word 文档生成 | `app.py` | `create_teaching_plan()` |
| PPT 生成 | `ppt_generator/ppt_generator.py` | `create_teaching_ppt()` |
| 数学符号规范化 | `math_normalizer.py` | `latex_to_unicode()` / `normalize_plan_content()` |
| 调用日志 | `model_service.py` | `_save_call_log()` → `scripts/call_logs/` |
| 生成报告 | `generate_with_ai.py` | `save_generation_report()` → `scripts/generation_reports/` |

---

# ⚠️ 注意事项

- **确认先行**：未得到用户明确确认前，不直接生成文件
- **无 emoji**：代码输出不要包含 emoji（Windows GBK 编码限制）
- **教案目录**：确保 `教案/` 文件夹存在，不存在则自动创建
- **配图流程**：由用户手动复制粘贴题目到 `math_image` skill 单独生成
- **本地模式**：主 AI 需要将生成的教案写入响应文件或调用 `LocalModelService.create_response_file()`
