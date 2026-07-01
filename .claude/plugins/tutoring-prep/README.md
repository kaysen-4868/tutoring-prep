# AI 家教备课助手 — Claude Code 插件

通过对话引导收集学生信息，调用 AI 生成教案内容，自动生成结构完整的 Word 格式教案和 PPT 演示文稿。支持 LaTeX 数学符号自动书面化转换、学生信息记忆索引、长期备课计划管理。

## 插件技能

| 技能 | 触发词 | 功能 |
|------|--------|------|
| `tutoring_prep` | 我要备课 / 备课 / 写教案 / 生成教案 | 完整备课流程：信息收集、教案生成、Word/PPT 输出 |
| `math_image` | 生成配图 / 帮我画图 / 配图 | 数学图片生成：函数图像、几何图形、3D 曲面 |

## 快速开始

1. 在 Claude Code 中输入 **「我要备课」**
2. 按引导逐步输入学生信息（每次只问 1~2 个问题）
3. 确认课程预览大纲
4. 自动生成 Word 教案 + PPT 演示文稿

## 文件输出

所有文件保存到项目根目录 `教案/` 文件夹（自动创建）：

| 文件 | 格式 | 命名 |
|------|------|------|
| Word 教案 | `.docx` | `{姓名}_{课题}_教案.docx` |
| PPT 演示文稿 | `.pptx` | `{姓名}_{课题}_教案.pptx` |
| 配图需求清单 | `.json` | `{姓名}_{课题}_配图需求.json` |

## 运行模式

### 模式 1：Gitee.AI API 模式（需配置 API Key）

- 调用 MiniMax-M2.7 模型生成教案
- 流程：信息收集 -> AI 生成 -> 文档生成

### 模式 2：本地模式（无需 API Key）

- 由 Claude Code（主 AI）直接生成教案内容
- 流程：信息收集 -> 写入请求文件 -> 读取教案 -> 文档生成

检测到 API Key 空值时自动询问用户选择运行模式。

## 前提条件

- Python 3.10+
- 依赖安装：
  ```bash
  pip install python-docx python-pptx Pillow requests python-dotenv
  ```
- (可选) Gitee.AI API Key，配置在 `.env` 文件：
  ```
  GITEE_AI_API_KEY=你的API密钥
  ```

## 项目结构

```
tutoring_prep/
├── SKILL.md                    # 完整技能定义
├── templete.txt                # Word 排版规范
└── scripts/
    ├── generate_with_ai.py     # 主程序入口
    ├── app.py                  # Word 文档生成
    ├── math_normalizer.py      # 数学符号书面化
    ├── math_image_service.py   # 数学图片服务
    ├── model_service.py        # Gitee.AI API 封装
    ├── ppt_generator/          # PPT 生成模块
    ├── memory/                 # 学生信息 & 学习计划
    └── call_logs/              # API 调用日志
```

## 相关资源

- **完整技能文档**：`tutoring_prep/SKILL.md`
- **Word 排版模板**：`tutoring_prep/templete.txt`
- **PPT 生成指南**：`tutoring_prep/scripts/ppt_generator/README.md`
- **数学图片生成**：通过 `math_image` 技能（触发词"生成配图"）
