# Intent to Outcome Loop

常规开发直接按 Agent 的全局规则和项目规则执行。ITOL 保留四个独立入口，按任务需要使用。

| Skill | 使用场景 |
| --- | --- |
| `shape` | 澄清问题、业务语义、验收条件，或判断是否值得投入 |
| `reviewed-change` | 重要变更的独立最终评审，按需要增加方案评审 |
| `evaluate` | 用户显式要求评估实际成果 |
| `coordinate` | 向缺少上下文的人或 Agent 交接 |

`task-router`、`quick-change`、`bounded-change` 已退役。项目已有的明确评审要求继续有效。评审需要覆盖准确版本、相关未提交文件和阻断问题的独立关闭。

## 安装与迁移

```bash
python scripts/install.py --target codex --scope user
python scripts/install.py --target claude --scope user
python scripts/install.py --target pi --scope user
```

安装器复制四个核心包及其参考资料。`--dry-run` 预览写入，`--destination` 指定隔离目录，`--target both` 同时生成 Codex 和 Claude 的独立视图。OpenCode 和 Antigravity 仍有实验性安装目标。

迁移前备份现有目录。检查各宿主的发现路径、符号链接来源和外部 Skills 库注册，清理退役入口及会再次生成这些入口的注册。安装器仅写入当前清单，旧入口的清理由迁移操作完成。

## 按需保留的能力

工程伴随包保留 TDD、需求追问、领域建模和架构诊断。独立代码评审并入已有 Reviewer，模块设计资料随架构诊断按需读取。

业务伴随包保留真实工作调查、业务契约发现、实际部署验证和采用评估。投入判断并入 `shape`，试点的主张、业务裁判和判断时点并入 `smallest-real-deployment`。

两个 Windows 专用 Skills 保留原有内容。知识工作 Skills 保持原有单独包装。

## 校验

```bash
python scripts/validate.py
python -m unittest discover -s tests -v
```

更多信息见 [0.5.0 版本记录](CHANGELOG.md)、[英文说明](README.md)、[宿主兼容性](docs/compatibility.md)和[伴随能力](docs/companion-skills.md)。
