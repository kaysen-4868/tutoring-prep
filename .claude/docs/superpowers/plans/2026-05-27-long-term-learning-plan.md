# 长期备课计划功能实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为家教备课技能添加长期备课计划功能，支持按章节规划学习进度并追踪上课状态

**Architecture:** 修改 SKILL.md 的交互规则，添加新的数据文件 `learning_plans.json` 存储长期计划。本功能主要通过 AI 对话流程实现，无需新增 Python 代码。

**Tech Stack:** JSON 数据存储，SKILL.md 对话流程定义

---

## 文件变更概览

| 文件 | 变更类型 | 说明 |
|------|---------|------|
| `.claude/skills/tutoring_prep/SKILL.md` | 修改 | 更新交互规则，添加长期计划流程 |
| `.claude/skills/tutoring_prep/scripts/memory/learning_plans.json` | 创建 | 学习计划数据存储 |

---

## Task 1: 更新 SKILL.md 添加长期备课计划交互规则

**Files:**
- Modify: `.claude/skills/tutoring_prep/SKILL.md`

- [ ] **Step 1: 在关键词触发后添加「制定长期计划」选��**

找到文件中的「学生记忆索引」部分，在已有学生信息询问后添加第三个选项：

修改位置：SKILL.md 第 11-16 行附近

原内容：
```markdown
# 学生记忆索引
- **索引文件路径**: `scripts/memory/students.json`
- **每次启动 skill 时**，自动检查记忆索引文件
- **如发现已有学生信息**，在收集学生信息前先询问用户：
    - **使用已储存的学生信息**：列出已有学生列表供选择，直接加载学生档案
    - **储存新学生信息**：进入新学生信息录入流程
```

替换为：
```markdown
# 学生记忆索引
- **索引文件路径**:
  - 学生信息：`scripts/memory/students.json`
  - 学习计划：`scripts/memory/learning_plans.json`
- **每次启动 skill 时**，自动检查记忆索引文件
- **如发现已有学生信息**，在收集学生信息前先询问用户：
    - **使用已储存的学生信息**：列出已有学生列表供选择
    - **储存新学生信息**：进入新学生信息录入流程
    - **制定长期备课计划**：为学生创建系统的章节学习计划
- **如无已储存学生信息**，直接进入「储存新学生信息」流程，并询问是否制定长期计划

# 长期备课计划
- **数据结构**：存储在 `scripts/memory/learning_plans.json`
- **章节粒度**：按教材章节划分，一个章节 = 一节课
- **进度追踪**：每个章节有三种状态 `pending`（未上）、`in_progress`（进行中）、`completed`（已上）
- **进度更新时机**：
  - 教案生成后自动询问是否标记为已上
  - 用户可随时说「第X章上完了」手动标记完成
```

- [ ] **Step 2: 在「学生信息字段」后添加「学习计划字段」说明**

在 SKILL.md 第 31 行（`- last_updated: 最后更新时间`）之后添加：

```markdown
# 学习计划字段
学习计划包含以下字段：
- `student_name`: 学生姓名（与 students.json 关联）
- `grade`: 年级
- `subject`: 科目
- `textbook`: 教材版本
- `school_type`: 学校类型
- `exam_type`: 考试类型
- `weak_points`: 薄弱点
- `learning_style`: 学习风格
- `teaching_style`: 教学风格
- `duration`: 课时长
- `created_at`: 计划创建时间
- `last_updated`: 最后更新时间
- `chapters`: 章节列表
  - `id`: 章节序号
  - `name`: 章节名称
  - `status`: 状态（pending/in_progress/completed）
  - `completed_at`: 完成时间
  - `lesson_file`: 已生成教案路径
```

- [ ] **Step 3: 更新「核心交互规则」，添加长期计划流程**

找到 SKILL.md 第 43-61 行的「核心交互规则」部分，修改为：

```markdown
# 核心交互规则

## 入口判断
1. **检查学生信息**：读取 `students.json`，列出已有学生
2. **询问模式选择**：
   ```
   请选择操作：
   1. 使用已储存的学生信息（列出学生列表）
   2. 储存新学生信息
   3. 制定长期备课计划
   ```

## 模式1：使用已储存的学生信息
1. 用户选择学生后，检索 `learning_plans.json` 检查是否有该学生的学习计划
2. **如有学习计划**：显示进度概览 + 章节列表
   ```
   === {学生名} 的学习计划 ===
   科目：{科目} | 教材：{教材版本}
   进度：已完成 {已完成数}/{总数} 章
   --------------------
   [✓] 第{序号}章 {章节名} ({完成日期})
   [ ] 第{序号}章 {章节名}
   [ ] 第{序号}章 {章节名}
   --------------------
   请选择本次备课章节（输入序号），或输入「查看计划」查看详情
   ```
3. 用户选择章节后，加载章节信息，确认后生成教案
4. 教案生成后询问"是否标记本章为已上？" → 更新计划状态
5. **如无学习计划**：进入单次备课流程

## 模式2：储存新学生信息
1. 逐步收集学生信息（年级、科目、教材版本等）
2. 信息收集完毕后询问：
   ```
   是否为该学生制定长期备课计划？
   - 是：收集章节列表（手动输入或AI自动拆分）→ 创建计划
   - 否：仅存储学生信息 → 单次备课
   ```

## 模式3：制定长期备课计划
1. 收集学生基础信息（同模式2）
2. 收集章节列表：
   - 方式A：用户手动输入章节名称
   - 方式B：让AI根据教材自动拆分章节
3. 创建计划并存储到 `learning_plans.json`

## 单次备课流程（原有流程，模式2无计划时执行）
1. 分步引导收集关键信息：学生昵称/姓名、年级、科目、教材版本、本次课题/章节等
2. 信息确认后生成预览大纲
3. 用户确认后调用 MiniMax 模型生成教案
4. 生成 Word 文档保存到 `教案` 文件夹
```

- [ ] **Step 4: 在「交互示例」后添加长期计划交互示例**

在 SKILL.md 第 168 行附近（交互示例之后）添加：

```markdown
## 长期备课计划交互示例

**示例1：选择已有学生（有学习计划）**
用户：我要备课
助手：请选择操作：
       1. 使用已储存的学生信息（小明、小红）
       2. 储存新学生信息
       3. 制定长期备课计划
用户：1
助手：选择学生：
       1. 小明
       2. 小红
用户：1
助手：=== 小明的学习计划 ===
       科目：英语 | 教材：人教版
       进度：已完成 1/3 章
       -------------------
       [✓] 第1章 动词时态总览 (2026-05-27)
       [ ] 第2章 现在进行时
       [ ] 第3章 一般现在时
       -------------------
       请选择本次备课章节（输入序号）
用户：2
助手：好的，现在为小明备课「现在进行时」...（继续单次备课流程）
       教案生成后询问：是否将本章标记为已上？
用户：是
助手：已更新进度。第2章「现在进行时」标记为已完成。

**示例2：制定长期计划时收集章节**
用户：我要备课
助手：请选择操作：
       1. 使用已储存的学生信息
       2. 储存新学生信息
       3. 制定长期备课计划
用户：3
助手：好的，让我们为新学生制定长期备课计划。
       请问学生姓名和年级？
用户：小刚，初二
助手：科目和教材版本？
用户：数学，人教版
...
助手：现在来规划章节。请选择章节输入方式：
       1. 手动输入章节名称
       2. 由AI根据教材自动拆分章节
用户：2
助手：（调用AI分析人教版初二数学教材，生成章节列表）
       已为您规划以下学习计划：
       第1章 二次函数
       第2章 旋转
       第3章 圆
       第4章 概率初步
       ...
       请确认或修改章节列表。
用户：没问题
助手：学习计划已创建并保存。
```

- [ ] **Step 5: 提交变更**

```bash
cd "c:\Users\Administrator\Desktop\备课.skill"
git add .claude/skills/tutoring_prep/SKILL.md
git commit -m "feat: 添加长期备课计划交互规则"
```

---

## Task 2: 创建 learning_plans.json 模板文件

**Files:**
- Create: `.claude/skills/tutoring_prep/scripts/memory/learning_plans.json`

- [ ] **Step 1: 创建空模板文件**

```json
{
  "_metadata": {
    "description": "学生学习计划索引",
    "version": "1.0",
    "last_updated": ""
  },
  "plans": {}
}
```

- [ ] **Step 2: 提交变更**

```bash
cd "c:\Users\Administrator\Desktop\备课.skill"
git add .claude/skills/tutoring_prep/scripts/memory/learning_plans.json
git commit -m "feat: 添加学习计划数���文件"
```

---

## Task 3: 验证文件路径和格式

- [ ] **Step 1: 验证 SKILL.md 中的路径引用正确**

检查确认以下路径在 SKILL.md 中正确引用：
- `scripts/memory/students.json` - 学生信息
- `scripts/memory/learning_plans.json` - 学习计划
- `教案` 文件夹 - 教案输出目录

- [ ] **Step 2: 提交所有变更**

```bash
cd "c:\Users\Administrator\Desktop\备课.skill"
git status
git log --oneline -3
```

---

## 验证检查清单

实现完成后确认：

- [ ] SKILL.md 包含三种模式选择（使用已有学生/新学生/长期计划）
- [ ] SKILL.md 包含学习计划字段说明
- [ ] SKILL.md 包含进度显示格式示例
- [ ] SKILL.md 包含长期计划交互示例
- [ ] `scripts/memory/learning_plans.json` 文件已创建
- [ ] 所有变更已提交