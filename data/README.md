# 数据目录

| 目录 | 用途 |
|---|---|
| `raw/` | 原始数据集/测试包（建议不提交 git） |
| `processed/` | 统一格式后的任务 |
| `tests/` | 功能测试/测试运行结果 |
| `mvp/` | 20 题 MVP 的任务列表、base code、结果索引 |

当前数据决策：

- MVP 先用 SecCodePLT 的 771 个“有功能测试 + 在 8030 当前过滤集内”的题；
- 8030 当前过滤集 867，论文 1,071，版本差异待确认；
- SecurityEval/CyberSecEval 暂不作主实验，后续可加；
- 不是锁定 8030；选择 SecCodePLT 是因为有 Rethink 功能测试。

**注意：**

- Rethink 测试可能执行危险代码，必须在 Docker 的 Linux 容器内运行；
- 不提交 `data/raw/`、`data/processed/`、`data/tests/`、`data/mvp/` 的大文件；
- 任务列表和少量元数据可单独留在 `data/mvp/` 中并提交。
