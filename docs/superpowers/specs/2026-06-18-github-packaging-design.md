# GitHub 发布封装设计文档

## 概述

将 AI家教备课助手（tutoring_prep + math_image）双 skill 项目封装为标准的 GitHub 仓库包，供 Claude Code 用户直接 clone 使用。

## 目标受众

Claude Code 用户，通过 `我要备课` / `生成配图` 等触发词使用 skill。

## 目录结构设计

```
备课.skill/                    # GitHub 仓库根目录
├── tutoring_prep/             # 主 skill：家教备课助手
│   ├── SKILL.md               # 技能定义（触发词：我要备课）
│   ├── templete.txt           # Word 排版规范
│   └── scripts/
│       ├── generate_with_ai.py   # 主程序入口
│       ├── app.py                # Word 教案生成器
│       ├── math_normalizer.py    # 数学符号书面化工具
│       ├── model_service.py      # Gitee.AI API 封装
│       ├── image_inserter.py     # 图片插入工具
│       ├── image_locator.py      # 图片定位工具
│       ├── math_formatter.py     # 数学格式化工具
│       ├── math_image_generator.py # 数学图片生成
│       ├── math_renderer.py      # 数学渲染器
│       ├── validators.py         # 安全验证器
│       ├── ppt_generator/
│       │   ├── __init__.py
│       │   └── ppt_generator.py  # PPT 生成器
│       ├── memory/
│       │   ├── students.json     # 学生信息（脱敏示例数据）
│       │   └── learning_plans.json # 学习计划（脱敏示例数据）
│       └── call_logs/           # API 调用日志（脱敏示例）
│
├── math_image/                # 附属 skill：数学配图生成
│   ├── SKILL.md               # 技能定义（触发词：生成配图）
│   └── scripts/
│       ├── image_generator.py
│       └── geogebra_generator/
│           ├── geogebra_api.py       # 2D/3D 数学图形引擎
│           ├── validators.py         # 表达式安全验证
│           ├── math_image_service.py # 数学图片服务
│           └── 数学图片生成经验.md    # 配图生成经验文档
│
├── CLAUDE.md                  # 项目级 Claude 指引
├── README.md                  # GitHub 首页文档
├── .gitignore                 # Git 忽略规则
├── .env.example               # API 密钥模板
├── requirements.txt           # Python 依赖清单
├── LICENSE                    # MIT
├── 教案/                      # 生成结果输出目录
└── docs/superpowers/specs/    # 设计文档
```

## 清理项清单

### 删除
- `prompt_content.txt` — 根目录调试残留
- `.claude/settings.json` — 本地权限白名单（用户 clone 后自动生成）
- `.claude/settings.local.json` — 同上
- `projects/skills/math_image/scripts/geogebra_generator/__pycache__/` — Python 缓存
- `projects/skills/tutoring_prep/scripts/__pycache__/` — Python 缓存
- `projects/skills/tutoring_prep/scripts/ppt_generator/__pycache__/` — Python 缓存
- `.env` — 含真实 API 密钥

### 脱敏替换
- `.env` → `.env.example`：`GITEE_AI_API_KEY=你的API密钥`
- `call_logs/*.jsonl`：清空请求/响应 body，保留 JSON 结构和时间格式
- `students.json`：替换为脱敏示例（张三 / 九年级 / 数学）
- `learning_plans.json`：替换为脱敏示例

## 文档更新

所有 `.claude/skills/tutoring_prep/` 路径引用更新为 `tutoring_prep/`
所有 `.claude/skills/math_image/` 路径引用更新为 `math_image/`

涉及文件：
- `CLAUDE.md` — 架构图、文件树、运行命令
- `README.md` — 同上 + GitHub 规范化美化
- `tutoring_prep/SKILL.md` — 模板文件引用、运行路径

## 代码路径修正

`image_generator.py` 中的输出目录计算路径需调整：
- 原：`SCRIPT_DIR` → 上溯 4 层到项目根目录
- 新：`SCRIPT_DIR` → 上溯 2 层到项目根目录（因为 `math_image/scripts/image_generator.py` 直接位于根级）

## 实施步骤

1. 目录重组（git mv 保留历史）
2. 清理敏感与调试文件
3. 创建示例数据文件
4. 更新文档引用路径
5. 修正 Python 代码中的路径计算
6. 补充 .gitignore 规则
7. 验证结构完整性
