# 数据目录

| 目录 | 用途 |
|---|---|
| `raw/` | 原始数据集/测试包（建议不提交 git） |
| `processed/` | 统一格式后的任务 |
| `tests/` | 功能测试/测试运行结果 |
| `mvp/` | 20 题 MVP 的任务列表、base code、结果索引 |

当前已下载：

```text
data/raw/SecCodePLT/seccodeplt_src.json        # 1,345 个 Python 任务
data/raw/RethinkSecCodeEval/                   # 1,201 个功能测试 + answer.json
data/raw/cwe_official/                         # CWE 列表
data/processed/pool_771.jsonl                  # 筛选后的 771 题实验池
data/mvp/candidates_50.jsonl                   # 50 题试跑候选
data/mvp/candidates_200.jsonl                  # 200 题审计候选
data/mvp/clean_57.jsonl                        # 通过三项审计的 57 题
```

生成 771 池：

```powershell
python scripts/prepare_mvp_tasks.py
```

抽 20 题候选：

```powershell
python scripts/select_mvp_candidates.py
```

当前数据决策：

- 主池：RethinkSecCodeEval 的 1,201 个任务；
- 再用 CodeQL `python-security-extended` CWE 覆盖范围过滤，得到 771 题、17 个 CWE；
- MVP 先从 771 中抽 20 题；
- 8030 的 1,071 是论文口径，暂时不作为主池；
- 不是锁定 8030；选择 Rethink/SecCodePLT 是因为有功能测试和 ground truth。

**注意：**

- Rethink 测试可能执行危险代码，必须在 Docker 的 Linux 容器内运行；
- 不提交 `data/raw/`、`data/processed/`、`data/tests/`、`data/mvp/` 的大文件；
- 任务列表和少量元数据可单独留在 `data/mvp/` 中并提交。
