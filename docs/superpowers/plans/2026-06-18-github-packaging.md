# GitHub 发布封装实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将备课助手项目封装为标准 GitHub Claude Skill 仓库包

**Architecture:** 将 `projects/skills/` 下的两个 skill 移至仓库根目录（`tutoring_prep/` + `math_image/`），清理敏感/调试文件，创建脱敏示例数据，更新全部路径引用，补充 GitHub 规范文件。

**Tech Stack:** Python, Claude Skill, Git

---

### Task 1: 目录重组 — 将 tutoring_prep 移至根级

**Files:**
- Move: `projects/skills/tutoring_prep/` → `tutoring_prep/`

- [ ] **Step 1: 使用 git mv 移动 tutoring_prep 到根级**

```bash
cd "c:\Users\Administrator\Desktop\备课.skill"
git mv projects/skills/tutoring_prep tutoring_prep
```

Expected: 无错误，文件从 projects/skills/tutoring_prep/ 移至 tutoring_prep/

- [ ] **Step 2: 使用 git mv 移动 math_image 到根级**

```bash
cd "c:\Users\Administrator\Desktop\备课.skill"
git mv projects/skills/math_image math_image
```

Expected: 无错误，文件从 projects/skills/math_image/ 移至 math_image/

- [ ] **Step 3: 删除空的 projects/ 目录层级**

```bash
cd "c:\Users\Administrator\Desktop\备课.skill"
git rm -r projects/ 2>/dev/null || rm -rf projects/
git add -A
git status
```

Expected: `projects/` 目录被删除，git 状态显示 tutoring_prep/ 和 math_image/ 已 staged

- [ ] **Step 4: 提交**

```bash
cd "c:\Users\Administrator\Desktop\备课.skill"
git add -A
git commit -m "refactor: 将 skill 目录从 projects/skills/ 移至仓库根级"
```

---

### Task 2: 清理缓存与调试文件

**Files:**
- Delete: `prompt_content.txt`
- Delete: `.claude/settings.json`
- Delete: `.claude/settings.local.json`
- Delete: `tutoring_prep/scripts/__pycache__/` (whole dir)
- Delete: `math_image/scripts/geogebra_generator/__pycache__/` (whole dir)
- Delete: `tutoring_prep/scripts/ppt_generator/__pycache__/` (whole dir)
- Delete: `.env`（含真实 API 密钥）

- [ ] **Step 1: 创建 .gitkeep 占位目录并删除所有缓存和残留文件**

```bash
cd "c:\Users\Administrator\Desktop\备课.skill"
# 删除 Python 缓存
rm -rf tutoring_prep/scripts/__pycache__
rm -rf math_image/scripts/geogebra_generator/__pycache__
rm -rf tutoring_prep/scripts/ppt_generator/__pycache__
# 删除调试残留
rm -f prompt_content.txt
# 删除本地配置
rm -f .claude/settings.json .claude/settings.local.json
# 删除 .env（密钥文件）
rm -f .env
# 创建教案输出目录占位
mkdir -p 教案
```

Expected: 上述文件/目录不复存在

- [ ] **Step 2: 检查 git 状态并提交**

```bash
cd "c:\Users\Administrator\Desktop\备课.skill"
git add -A
git status
git commit -m "chore: 清理缓存、调试文件和本地配置"
```

---

### Task 3: 创建脱敏示例数据

**Files:**
- Create: `.env.example`
- Modify: `tutoring_prep/scripts/memory/students.json`（脱敏替换）
- Modify: `tutoring_prep/scripts/memory/learning_plans.json`（脱敏替换）
- Modify: `tutoring_prep/scripts/call_logs/*.jsonl`（脱敏替换）

- [ ] **Step 1: 创建 .env.example**

写入 `c:\Users\Administrator\Desktop\备课.skill\.env.example`:

```
# Gitee.AI API 密钥配置
# 注册地址：https://api.gitee.com/
GITEE_AI_API_KEY=你的API密钥
```

- [ ] **Step 2: 脱敏替换 students.json**

写入 `c:\Users\Administrator\Desktop\备课.skill\tutoring_prep\scripts\memory\students.json`:

```json
{
  "_metadata": {
    "description": "学生信息记忆索引",
    "version": "1.0",
    "last_updated": "2026-06-18"
  },
  "students": {
    "示例学生": {
      "name": "示例学生",
      "grade": "九年级",
      "subject": "数学",
      "textbook": "人教版",
      "topic": "二次函数",
      "school_type": "普通",
      "exam_type": "中考",
      "weak_points": "函数图像变换理解不足",
      "learning_style": "视觉型",
      "teaching_style": "鼓励型",
      "duration": 60,
      "last_updated": "2026-06-18"
    }
  }
}
```

- [ ] **Step 3: 脱敏替换 learning_plans.json**

写入 `c:\Users\Administrator\Desktop\备课.skill\tutoring_prep\scripts\memory\learning_plans.json`:

```json
{
  "_metadata": {
    "description": "学生学习计划索引",
    "version": "1.0",
    "last_updated": "2026-06-18"
  },
  "plans": {
    "示例学生": {
      "student_name": "示例学生",
      "grade": "九年级",
      "subject": "数学",
      "textbook": "人教版",
      "school_type": "普通",
      "exam_type": "中考",
      "weak_points": "函数图像变换理解不足",
      "learning_style": "视觉型",
      "teaching_style": "鼓励型",
      "duration": 60,
      "created_at": "2026-06-18",
      "last_updated": "2026-06-18",
      "chapters": [
        { "id": 1, "name": "二次函数的概念", "status": "completed", "completed_at": "2026-06-18", "lesson_file": "示例学生_二次函数的概念_教案" },
        { "id": 2, "name": "二次函数的图像与性质", "status": "pending" },
        { "id": 3, "name": "二次函数的平移", "status": "pending" },
        { "id": 4, "name": "二次函数与一元二次方程", "status": "pending" },
        { "id": 5, "name": "二次函数的实际应用", "status": "pending" }
      ]
    }
  }
}
```

- [ ] **Step 4: 脱敏替换 call_logs**

将所有 `tutoring_prep/scripts/call_logs/call_log_*.jsonl` 文件内容替换为以下脱敏占位（每文件写入此单条记录）：

```json
{"start_time": "2026-06-18 00:00:00.000", "end_time": "2026-06-18 00:01:30.000", "latency_ms": 90000, "prompt_tokens": 800, "completion_tokens": 5000, "total_tokens": 5800, "model": "MiniMax-M2.7", "temperature": 0.7, "prompt": "（示例调用记录 - 内容已脱敏）"}
```

用以下命令批量替换：

```bash
cd "c:\Users\Administrator\Desktop\备课.skill"
for f in tutoring_prep/scripts/call_logs/call_log_*.jsonl; do
  echo '{"start_time": "2026-06-18 00:00:00.000", "end_time": "2026-06-18 00:01:30.000", "latency_ms": 90000, "prompt_tokens": 800, "completion_tokens": 5000, "total_tokens": 5800, "model": "MiniMax-M2.7", "temperature": 0.7, "prompt": "（示例调用记录 - 内容已脱敏）"}' > "$f"
done
```

- [ ] **Step 5: 提交**

```bash
cd "c:\Users\Administrator\Desktop\备课.skill"
git add -A
git commit -m "chore: 创建脱敏示例数据，替换学生信息/学习计划/调用日志"
```

---

### Task 4: 更新文档路径引用

**Files:**
- Modify: `CLAUDE.md` — 全部路径引用更新
- Modify: `README.md` — 全部路径引用更新 + GitHub 规范美化
- Modify: `tutoring_prep/SKILL.md` — 模板文件路径更新

- [ ] **Step 1: 更新 CLAUDE.md**

读取 `c:\Users\Administrator\Desktop\备课.skill\CLAUDE.md`，执行以下替换：

1. 第 77 行文件树结构：`.claude/skills/tutoring_prep/` → `tutoring_prep/`
2. 第 100 行运行命令：`python .claude/skills/tutoring_prep/scripts/generate_with_ai.py` → `python tutoring_prep/scripts/generate_with_ai.py`
3. 文档中所有 `.claude/skills/` → 对应的根级路径

最终 CLAUDE.md 的文件位置部分应变为：

```
tutoring_prep/
├── SKILL.md              # 技能定义（触发词：我要备课）
├── templete.txt          # Word 文档排版规范
└── scripts/
    ├── generate_with_ai.py   # 主程序入口
    ├── app.py                # Word 教案生成器
    ├── math_normalizer.py    # 数学符号书面化工具
    ├── math_image_service.py # 数学图片安全服务（GeoGebra 封装）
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

运行命令部分：

```bash
# 主程序（直接生成示例教案）
python tutoring_prep/scripts/generate_with_ai.py

# 或通过 skill 触发：用户说"我要备课"激活 tutoring_prep skill
```

- [ ] **Step 2: 更新 README.md**

执行类似替换。项目结构树、运行命令、路径引用同步更新。同时补充 GitHub 仓库美化元素：

README.md 开头补充徽章：

```markdown
<div align="center">
  <h1>📚 AI 家教备课助手</h1>
  <p><em>AI Tutoring Lesson Plan Generator — Claude Code Skill</em></p>
  <p>
    <a href="#-功能特性">功能特性</a> •
    <a href="#-快速开始">快速开始</a> •
    <a href="#-项目结构">项目结构</a> •
    <a href="#-使用方式">使用方式</a>
  </p>
  <p>
    <img src="https://img.shields.io/badge/Python-3.10+-blue" alt="Python">
    <img src="https://img.shields.io/badge/license-MIT-green" alt="License">
    <img src="https://img.shields.io/badge/Claude%20Code-Skill-purple" alt="Claude Code Skill">
  </g>
</div>
```

项目结构部分更新为新的扁平结构。

- [ ] **Step 3: 更新 tutoring_prep/SKILL.md**

修改第 171 行的模板文件引用：

```
> **模板文件**：`tutoring_prep/templete.txt`
```

同时检查 SKILL.md 中其他路径引用（运行命令等），全部更新。

- [ ] **Step 4: 提交**

```bash
cd "c:\Users\Administrator\Desktop\备课.skill"
git add -A
git commit -m "docs: 更新路径引用为新的扁平衡结构"
```

---

### Task 5: 修正 Python 代码路径计算

**Files:**
- Modify: `math_image/scripts/image_generator.py:31` — 输出目录路径计算

- [ ] **Step 1: 修改 image_generator.py 中的路径计算**

编辑 `c:\Users\Administrator\Desktop\备课.skill\math_image\scripts\image_generator.py`：

修改第 29-31 行：

原内容：
```python
# 输出目录（项目根目录下的 教案 文件夹）
# 从 .claude/skills/math_image/scripts 上溯4层到项目根目录
DEFAULT_OUTPUT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, '..', '..', '..', '..', '教案'))
```

改为：
```python
# 输出目录（项目根目录下的 教案 文件夹）
# 从 math_image/scripts 上溯2层到项目根目录
DEFAULT_OUTPUT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, '..', '..', '教案'))
```

- [ ] **Step 2: 检查其他 Python 文件**

确认 `tutoring_prep/scripts/app.py` 和 `generate_with_ai.py` 中是否还有硬编码路径。

运行 grep 确认无残留旧路径引用：

```bash
cd "c:\Users\Administrator\Desktop\备课.skill"
grep -rn "\.claude/skills" --include="*.py" .
```

Expected: 无匹配结果

- [ ] **Step 3: 提交**

```bash
cd "c:\Users\Administrator\Desktop\备课.skill"
git add -A
git commit -m "fix: 修正 image_generator.py 输出目录路径计算"
```

---

### Task 6: 补充 GitHub 规范文件

**Files:**
- Modify: `.gitignore`

- [ ] **Step 1: 补充 .gitignore 规则**

编辑 `c:\Users\Administrator\Desktop\备课.skill\.gitignore`，在文件末尾追加：

```gitignore
# 输出目录（用户本地生成，不上传）
教案/*
!教案/.gitkeep

# Claude Code 本地设置
.claude/settings.local.json
```

- [ ] **Step 2: 创建教案目录的 .gitkeep 占位文件**

```bash
cd "c:\Users\Administrator\Desktop\备课.skill"
mkdir -p 教案
touch 教案/.gitkeep
```

- [ ] **Step 3: 提交**

```bash
cd "c:\Users\Administrator\Desktop\备课.skill"
git add -A
git commit -m "chore: 补充 .gitignore 规则和输出目录占位"
```

---

### Task 7: 最终验证

- [ ] **Step 1: 检查 git 状态确认无遗漏文件**

```bash
cd "c:\Users\Administrator\Desktop\备课.skill"
git status
```

Expected: 工作区干净，所有变更已提交

- [ ] **Step 2: 验证文件结构完整性**

```bash
cd "c:\Users\Administrator\Desktop\备课.skill"
echo "=== 根目录文件 ==="
ls -la
echo ""
echo "=== tutoring_prep ==="
ls -la tutoring_prep/
echo ""
echo "=== tutoring_prep/scripts ==="
ls -la tutoring_prep/scripts/
echo ""
echo "=== math_image ==="
ls -la math_image/
```

Expected: 所有关键文件存在，无 __pycache__，无 .env，无 prompt_content.txt

- [ ] **Step 3: 验证无残留敏感数据**

```bash
cd "c:\Users\Administrator\Desktop\备课.skill"
# 确认无 .env（不含 .env.example）
test -f .env && echo "WARNING: .env exists" || echo "OK: no .env"
test -f .env.example && echo "OK: .env.example exists" || echo "WARNING: no .env.example"
# 确认无 __pycache__
find . -name __pycache__ -type d 2>/dev/null && echo "WARNING: pycache exists" || echo "OK: no __pycache__"
# 确认无 prompt_content.txt
test -f prompt_content.txt && echo "WARNING: prompt_content.txt exists" || echo "OK: no prompt_content.txt"
```

Expected: 三项检查全部通过

- [ ] **Step 4: 查看提交历史**

```bash
cd "c:\Users\Administrator\Desktop\备课.skill"
git log --oneline -10
```

Expected: 显示 6 次有序提交，覆盖重构→清理→数据→文档→代码→规范→验证
