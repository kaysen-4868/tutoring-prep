# 初中英语定语从句教案 — 实施计划

> **For agentic workers:** 使用 subagent-driven-development 或 executing-plans 按任务逐步实施。

**目标：** 将定语从句教案设计转化为可直接使用的教案文件和学生学案

**方案：** 以设计文档为基础，生成：① 完整教案 Markdown 文件（含板书、练习答案、时间标注）；② 学生学案/练习题（可打印）；③ 原始 备课.doc 的内容更新

**文件结构：**

| 文件 | 说明 |
|------|------|
| `备课.md` | 完整教案（主文件，替换原始备课.doc） |
| `docs/学案-定语从句.md` | 学生练习题/学案（可打印版） |
| `docs/2026-05-15-定语从句教案-design.md` | 设计文档（已完成，不需改动） |

---

### Task 1: 写完整教案文件 `备课.md`

**文件：**
- 创建：`C:\Users\Administrator\Desktop\备课.skill\备课.md`

- [ ] **Step 1: 写教案头部 — 基本信息、教学目标、重难点**

从设计文档提取并整理以下内容：

```markdown
# 初中英语 定语从句（Relative Clauses）教案

| 项目 | 内容 |
|------|------|
| 课题 | 定语从句（Relative Clauses） |
| 学段 | 初中 |
| 课型 | 语法课 |
| 课时 | 2 课时（每课时 45 分钟） |
| 教学方法 | PPP 教学法（Presentation-Practice-Production） |

## 教学目标

### 知识目标
- 掌握关系代词 who, whom, which, that, whose 的基本用法
- 掌握关系副词 when, where, why 的基本用法
- 理解关系代词和关系副词的区别，能在不同语境中正确选择

### 能力目标
- 能在语境中正确选择关系词完成定语从句
- 能用定语从句口头和书面描述人、物、时间、地点等

### 情感目标
- 培养在描述中追求准确表达的意识
- 增强对复杂句式学习的信心

## 教学重难点

| 类型 | 内容 |
|------|------|
| **教学重点** | 关系代词 who/which/that 的用法；关系副词 when/where 的用法 |
| **教学难点** | 关系代词与关系副词的选择区分；whose 的用法 |
```

- [ ] **Step 2: 写第一课时完整内容**

从设计文档复制第一课时内容，包含：
- Step 1: Warm-up / Lead-in（5 min）— 保留教师用语
- Step 2: Presentation（12 min）— 概念讲解 + 关系代词表格
- Step 3: Practice（15 min）— 三组练习含答案标注
- Step 4: Production（10 min）— 小组活动说明
- Step 5: Summary & Homework（3 min）

格式要求：每步标注时间，教师用语用 `> ` 引用，练习答案用 `**答案：**` 标注。

- [ ] **Step 3: 写第二课时完整内容**

从设计文档复制第二课时内容，同样 5 个 Step，含：
- 代词/副词辨析的对比法讲解
- 三组练习含答案
- 课堂小测含答案
- 综合写作任务

- [ ] **Step 4: 写板书设计和教具建议**

```markdown
## 板书设计

```
第一课时                                   第二课时
┌────────────────────────┐    ┌──────────────────────────┐
│ 定语从句 (Relative Clauses)    │    │ 关系副词 (Relative Adverbs)        │
│                          │    │                          │
│ 先行词 + 关系词 + 从句     │    │ when → 时间 (状语)        │
│                          │    │ where → 地点 (状语)       │
│ 关系代词:                │    │ why  → 原因 (状语)        │
│ who     → 人 (主/宾)     │    │                          │
│ whom    → 人 (宾)        │    │ ★ 区分口诀：              │
│ which   → 物 (主/宾)     │    │ 缺主语宾语 → 代词         │
│ that    → 人/物 (主/宾)   │    │ 不缺成分 → 副词           │
│ whose   → 人/物 (定语)    │    │                          │
└────────────────────────┘    └──────────────────────────┘
```

## 建议教具
- 多媒体投影 / 电子白板
- PPT课件（含图片和练习题）
- 练习纸（可选）
```

- [ ] **Step 5: 确认 `备课.md` 格式正确**

检查所有 Markdown 表格格式正确、标题层级正确、练习及答案对齐。

---

### Task 2: 写学生学案 `docs/学案-定语从句.md`

**文件：**
- 创建：`C:\Users\Administrator\Desktop\备课.skill\docs\学案-定语从句.md`

- [ ] **Step 1: 写学案头部**

```markdown
# 定语从句 学案

姓名：____________  班级：____________  日期：____________

## 第一课时：关系代词 (Relative Pronouns)

### 一、知识清单

| 关系词 | 先行词 | 在从句中的成分 | 示例 |
|--------|--------|--------------|------|
| who | 人 | 主语/宾语 | The boy **who** is reading is Tom. |
| whom | 人 | 宾语 | The girl **(whom)** I met is Lucy. |
| which | 物 | 主语/宾语 | The book **which** is on the desk is mine. |
| that | 人/物 | 主语/宾语 | The man **that** I saw was tall. |
| whose | 人/物 | 定语 | The girl **whose** bag is red is Lily. |

### 二、练习

#### Exercise 1: 选词填空（who / which / whose）
1. The man ______ is standing there is my uncle.
2. The movie ______ we watched yesterday was exciting.
3. The boy ______ mother is a doctor is very hard-working.

#### Exercise 2: 合并句子
1. I know the girl. She is singing over there.
   → I know the girl ______ ______ ______ over there.
2. The book is interesting. I read it last week.
   → The book ______ ______ ______ is interesting.
3. The man is my neighbor. His son is a famous singer.
   → The man ______ ______ is a famous singer is my neighbor.
```

- [ ] **Step 2: 写第二课时学案**

```markdown
## 第二课时：关系副词 + 综合练习

### 一、知识清单

| 关系副词 | 先行词 | 在从句中的作用 | 示例 |
|---------|--------|--------------|------|
| when | 时间 | 时间状语 | the day **when** I joined the school |
| where | 地点 | 地点状语 | the room **where** we have class |
| why | 原因 | 原因状语 | the reason **why** you were late |

**判断口诀：** 缺主语宾语用代词，不缺成分用副词。

### 二、练习

#### Exercise 1: 选词填空（where / when / why / which / that）
1. This is the park ______ I take a walk every morning.
2. This is the park ______ I visited last Sunday.
3. I'll never forget the days ______ we spent together.
4. I'll never forget the days ______ we studied together.

#### Exercise 2: 改错
1. This is the school which I studied. → _____________________
2. I remember the day when we spent together. → _____________________
3. That's the reason why he explained to us. → _____________________

#### Exercise 3: 写作 — My Special Place/Person/Memory

用至少 3 个定语从句写一段 60-80 词的短文。
_______________________________________________
_______________________________________________
_______________________________________________
_______________________________________________
```

- [ ] **Step 3: 添加课堂小测**

```markdown
### 课堂小测

用正确的关系词填空：
1. The man ______ is talking to our teacher is my father.
2. The house ______ Lu Xun once lived is now a museum.
3. I don't like people ______ talk too much but do too little.
4. Do you know the girl ______ hair is curly?
5. I will never forget the moment ______ I first saw the sea.
```

- [ ] **Step 4: 检查学案格式**

确认所有留空处 `______` 对齐统一，排版适合打印。

---

### Task 3: 更新原始 备课.doc

**文件：**
- 修改：`C:\Users\Administrator\Desktop\备课.skill\备课.doc`

- [ ] **Step 1: 评估原始文件**

检查 备课.doc 是否包含原有内容需要保留，还是可以替换。

- [ ] **Step 2: 生成新的 Word 文档**

使用 Python 将 `备课.md` 转换为 `备课.doc`（或新建 `备课.docx`），保留原始文件名以便兼容。

```python
# 使用 python-docx 生成 .docx 文件（如果可用）
# 或直接保留 .md 作为主文件，将 .doc 重命名为备份
```

- [ ] **Step 3: 清理**

如已生成新文档，将旧 备课.doc 重命名为 备课-备份.doc。

---

## 实施顺序

1. **Task 1** → 创建 `备课.md`（主要教案）
2. **Task 2** → 创建 `docs/学案-定语从句.md`（学生用练习）
3. **Task 3** → 处理原始 备课.doc

每个 Task 完成后停下来确认，再进行下一个。
