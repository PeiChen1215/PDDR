# 数据目录

| 目录 | 用途 |
|---|---|
| `raw/` | 原始数据集/测试包（建议不提交 git） |
| `processed/` | 统一格式后的任务 |
| `tests/` | 功能测试/测试运行结果 |
| `mvp/` | 受控实验子集与早期候选集 |

当前已下载：

```text
data/raw/SecCodePLT/seccodeplt_src.json        # 1,345 个 Python 任务
data/raw/RethinkSecCodeEval/                   # 1,201 个功能测试 + answer.json
data/raw/cwe_official/                         # CWE 列表
data/processed/pool_771.jsonl                  # 早期 771 题 CodeQL coverage 子集
data/processed/sec_1305.jsonl                  # 主数据集：1,305 题、27 CWE，已删除 40 条语法错误
data/processed/sec_1305_manifest.json          # 总规模与质量标记
data/processed/sec_1305_parse_errors.json      # 被删除的 40 条语法错误任务
data/mvp/candidates_50.jsonl                   # 50 题试跑候选
data/mvp/candidates_200.jsonl                  # 200 题审计候选
data/mvp/clean_57.jsonl                        # 受控的 57 题子集
```

生成 771 池：

```powershell
python scripts/prepare_mvp_tasks.py
```

生成主数据集 1,305 题：

```powershell
python scripts/build_full_sec_dataset.py
```

抽 20 题候选：

```powershell
python scripts/select_mvp_candidates.py
```

当前数据决策：

- 主数据集：SecCodePLT 去掉 40 条语法错误后的 1,305 题、27 个 CWE；
- 不再按 CodeQL target 是否命中、Rethink 是否可用进行主实验筛选；
- `sec_1305.jsonl` 中保留 1,305 条可解析任务；
- CodeQL 覆盖范围为 17 个 CWE / 827 题，未覆盖的 478 题 / 10 CWE 不能按“无 finding 即安全”处理；
- `pool_771.jsonl` 仅作为早期 coverage 子集；
- `clean_57.jsonl` 仅作为受控修复/机制对照子集；
- 8030 的 1,071 是论文口径，暂时不作为主池；
- 不是锁定 8030；选择 SecCodePLT 是因为有 ground truth 和规则信息。

**注意：**

- Rethink 测试可能执行危险代码，必须在 Docker 的 Linux 容器内运行；
- 不提交 `data/raw/`、`data/processed/`、`data/tests/`、`data/mvp/` 的大文件；
- 任务列表和少量元数据可单独留在 `data/mvp/` 中并提交。
