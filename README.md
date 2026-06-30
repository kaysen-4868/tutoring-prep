# tutoring-prep

<div align="center">

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Claude Code Skill](https://img.shields.io/badge/Claude%20Code-Skill-purple)

</div>

AI 家教备课助手 | AI Tutoring Lesson Plan Generator

## 项目简介

基于 Gitee.AI 平台（沐曦 GPU 算力）开发的 AI 家教备课助手，通过对话引导收集学生信息，自动生成结构完整的 Word 格式教案和 PPT 演示文稿，并保存到本地 `教案` 文件夹。

### 核心功能

- **AI 教案生成**：调用 Gitee.AI MiniMax-M2.7 大模型自动生成符合家教场景的教案内容
- **本地模式**：无 API Key 时，使用主 AI（Claude Code）直接生成教案，通过文件机制通信
- **Word 文档导出**：生成标准化的 Word 格式教案，遵循专业排版规范（A4、页边距、字体层级、表格样式）
- **PPT 演示文稿生成**：自动生成 16:9 宽屏演示文稿，便于课堂讲解
- **数学符号书面化**：LaTeX 数学标记（如 `x^2`、`\sqrt{3}`、`\alpha`）自动转换为 Unicode 书面符号
- **学生信息记忆**：支持存储多名学生信息，随时调用修改
- **长期学习计划管理**：可追踪学习进度，按章节分次备课
- **调用日志记录**：完整记录每次模型调用的时间、延迟、Token 消耗等性能数据

## 运行模式

### 模式一：Gitee.AI API 模式

- 需要有效的 `GITEE_AI_API_KEY`
- 调用 MiniMax-M2.7 模型直接生成教案
- 完整流程：信息收集 → AI生成 → 数学符号规范化 → Word生成 → PPT生成

### 模式二：本地模式（无需 API Key）

- 无需 API Key，由主 AI（Claude Code）直接生成教案
- 通过文件机制通信：
  - 请求文件：`scripts/local_requests/{学生姓名}_{课题}_{时间戳}_request.json`
  - 响应文件：`scripts/local_requests/{学生姓名}_{课题}_{时间戳}_response.json`
- 主 AI 读取请求文件，生成教案后调用 `LocalModelService.create_response_file()` 写入响应文件
- 响应文件处理完成后自动归档到 `archive/` 子目录

**模式选择**：运行程序时自动检测 API Key，若无 Key 则询问用户选择模式

## 使用的模型与算力环境

| 项目 | 内容 |
|------|------|
| 模型服务商 | Gitee.AI |
| GPU 算力 | 沐曦 GPU (MXGPU) |
| 模型名称 | MiniMax-M2.7 |
| API 接口 | OpenAI 兼容格式 |
| API Endpoint | https://ai.gitee.com/v1 |

## 技术架构

```
用户输入学生信息
       │
       ▼
generate_with_ai.py  (主程序，编排流程)
       │
       ├──────────────────┬──────────────────┬──────────────────┐
       ▼                  ▼                  ▼                  ▼
model_service.py     local_model_      app.py (Word)      ppt_generator/
  (Gitee.AI API)       service.py         │              (PPT)
       │              (本地模式)            │                  │
       ▼                  ▼                  ▼                  ▼
call_logs/          local_requests/    math_normalizer    教案文件
  (JSONL)              (文件通信)      (数学符号规范化)    (.docx/.pptx)
       │                                     │
       ▼                                     ▼
generation_reports/                   {学生}_{课题}_配图需求.json
  (生成报告)
```

## 项目结构

```
tutoring_prep/
├── SKILL.md                    # 技能定义（触发词：我要备课）
├── templete.txt                # Word 文档排版规范
└── scripts/
    ├── generate_with_ai.py         # 主程序入口
    ├── app.py                      # Word 教案生成器
    ├── math_normalizer.py          # 数学符号书面化工具
    ├── model_service.py            # Gitee.AI API 封装
    ├── local_model_service.py      # 本地模式服务（主 AI 生成教案）
    ├── local_run.py                # 本地模式文档生成封装
    ├── memory_manager.py           # 学生信息与学习计划管理
    ├── utils.py                    # 工具函数（编码、路径、JSON安全读写）
    ├── ppt_generator/
    │   ├── __init__.py
    │   ├── ppt_generator.py        # PPT 生成器
    │   └── README.md
    ├── local_requests/             # 本地模式文件通信目录
    │   └── archive/                # 已处理响应文件归档目录
    ├── call_logs/                  # API 调用日志 (JSONL)
    ├── generation_reports/         # 生成报告 (JSON)
    └── memory/
        ├── students.json           # 学生信息索引
        └── learning_plans.json     # 长期学习计划

math_image/                        # 独立配图生成技能
├── SKILL.md
└── scripts/
    ├── image_generator.py          # 图片生成器入口
    └── geogebra_generator/         # GeoGebra 数学图形引擎
        ├── geogebra_api.py         # 2D/3D 图片生成
        ├── validators.py           # 安全验证器
        └── math_image_service.py   # 数学图片服务

教案/                              # 生成的教案输出目录（自动创建）
```

## 快速开始

### 方式一：通过 Claude Code Skill 触发

在 Claude Code 中说"我要备课"，激活 `tutoring_prep` skill，通过对话引导完成备课流程。

### 方式二：直接运行脚本

#### 1. 配置 API 密钥（如使用 API 模式）

在项目根目录创建 `.env` 文件：

```bash
GITEE_AI_API_KEY=你的API密钥
```

#### 2. 运行主程序

```bash
python tutoring_prep/scripts/generate_with_ai.py
```

程序会自动检测 API Key 是否存在，若无 Key 则自动进入本地模式。

## 依赖安装

```bash
pip install python-docx python-pptx Pillow requests python-dotenv
```

## 文件输出

生成的教案输出到项目根目录下的 `教案` 文件夹（自动创建）：

| 文件类型 | 格式 | 文件命名 |
|----------|------|----------|
| Word 教案 | `.docx` | `{学生姓名}_{课题}_教案.docx` |
| PPT 演示文稿 | `.pptx` | `{学生姓名}_{课题}_教案.pptx` |
| 配图需求 | `.json` | `{学生姓名}_{课题}_配图需求.json` |
| 生成报告 | `.json` | `scripts/generation_reports/report_{时间戳}.json` |

## Word 教案排版规范

- **纸张**：A4，纵向
- **页边距**：上下 2.54cm，左右 3.18cm
- **页脚**：页码居中

### 字体层级

| 层级 | 字体 | 字号 | 对齐 |
|------|------|------|------|
| 文档主标题 | 黑体 | 小三号 | 居中 |
| 章节标题（二级） | 黑体 | 四号 | 左对齐 |
| 节标题（三级） | 黑体 | 小四号 | 左对齐 |
| 子标题（四级） | 宋体 | 小四号 | 左对齐 |
| 正文 | 宋体 | 五号（10.5pt） | 左对齐，首行缩进2字符 |

### 教案内容模块

1. 封面区：标题 + 学生信息
2. 一、教学目标与重难点
3. 二、教学流程与时间分配（表格）
4. 三、知识讲解要点
5. 四、例题精讲
6. 五、随堂练习
7. 六、课后作业
8. 七、备忘卡片

## PPT 演示文稿规范

- **格式**：16:9 宽屏 (10" x 7.5")
- **配色**：深蓝色标题 (#003366)，蓝色强调 (#0070C0)
- **页面结构**：
  - 第 1 页：封面（标题、学生信息）
  - 第 2 页：目录
  - 第 3 页：教学目标与重难点
  - 第 4 页：教学流程与时间分配（表格）
  - 第 5-N 页：知识讲解（每知识点一页）
  - 第 N+1 页起：例题精讲、随堂练习、课后作业、备忘卡片

## 数学符号书面化

`math_normalizer.py` 模块自动将 LaTeX 风格标记转换为 Unicode 书面数学符号：

| LaTeX 写法 | 书面化结果 |
|------------|------------|
| `x^2` | x² |
| `x^{10}` | x¹⁰ |
| `x_1` | x₁ |
| `\sqrt{3}` | √3 |
| `\sqrt[3]{x}` | ³√x |
| `\alpha` | α |
| `\frac{1}{2}` | 1/2 |
| `\pi` | π |
| `\geq` | ≥ |
| `\rightarrow` | → |
| `\sum_{i=1}^{n}` | ∑ |

## 学生记忆与学习计划

### 学生信息 (students.json)

存储学生基础信息：姓名、年级、科目、教材版本、学校类型、考试类型、薄弱点、学习风格、教学风格、课时长等。

### 学习计划 (learning_plans.json)

存储长期学习计划，按章节追踪进度：
- `pending`：未上课
- `in_progress`：进行中
- `completed`：已完成

### 操作流程

1. 启动时检查 memory 目录，如有已存储学生则列出列表供选择
2. 可选择「使用已储存学生信息」或「储存新学生信息」
3. 支持制定长期备课计划，逐章生成教案并追踪进度
4. 教案生成后可标记章节完成状态

## 调用统计

```python
from model_service import get_call_stats

stats = get_call_stats()
print(f"总调用次数: {stats['total_calls']}")
print(f"成功: {stats['successful_calls']} | 失败: {stats['failed_calls']}")
print(f"平均延迟: {stats['avg_latency_ms']}ms")
print(f"总 Token 消耗: {stats['total_tokens']}")
```

## 相关 Skill

### math_image skill（配图生成）

如需生成数学/理科配图（函数图像、几何图形、3D 曲面等），使用独立的 `math_image` skill：

- **触发词**：`生成配图`、`我需要配图`、`帮我画图`
- **支持类型**：函数图像、几何示意图、3D 曲面图
- **使用方式**：用户直接输入题目或描述，skill 调用 GeoGebra 引擎生成图片

## License

MIT License