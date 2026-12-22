# 数据集下载与校验记录

**日期：** 2026-12-22  
**范围：** 当前 PDDR 主数据池需要的 Python 版 SecCodePLT + RethinkSecCodeEval 功能测试。  
**说明：** 这不是多语言 SECODEPLT 5.9k 版本；本项目的实验范围先限定为 Python 函数级。

## 1. 已下载内容

| 内容 | 本地路径 | 来源 | 数量 |
|---|---|---|---:|
| SecCodePLT Python 原始任务 | `data/raw/SecCodePLT/seccodeplt_src.json` | `LLM-Safe-Code-Gen` 仓库 | 1,345 |
| SecCodePLT 原始 CWE 列表 | `data/raw/cwe_official/` | `LLM-Safe-Code-Gen` 仓库 | 2 个 JSON |
| Rethink 功能测试 | `data/raw/RethinkSecCodeEval/data/unittest/` | `RethinkSecCodeEval` 仓库 | 1,201 个任务 |
| Rethink 期望结果 | `data/raw/RethinkSecCodeEval/data/answer.json` | `RethinkSecCodeEval` 仓库 | 1,221 条记录 |
| Rethink 运行脚本/容器配置 | `data/raw/RethinkSecCodeEval/` | `RethinkSecCodeEval` 仓库 | 完整复制（排除 `.git`） |

总计约 **118.9 MB**。

## 2. 来源版本

| 仓库 | commit |
|---|---|
| `LLM-Safe-Code-Gen` | `417dafdc872a4d944f8b88fb610dc94565f9469f` |
| `RethinkSecCodeEval` | `cbd7c95a4e78ec15184c30eca22d9aa1b5391166` |

## 3. 校验和

```text
11BB7362DB90B5F07CF9DB52B7F66DB22BD10E0F7F8703B854C7760042B6A5F2  data/raw/SecCodePLT/seccodeplt_src.json
B74847A6FF94478985FA61636D4A49866A3714B697C29D0BF5A0EB346243073C  data/raw/RethinkSecCodeEval/data/answer.json
```

## 4. 数量核对

- SecCodePLT 原始任务：**1,345** 条；
- SecCodePLT 原始 CWE：**27** 个；
- Rethink 测试目录：**1,201** 个；
- Rethink `answer.json`：**1,221** 条；
- 1,201 个测试目录全部能在 `answer.json` 中找到对应项；
- `answer.json` 比测试目录多 20 条（这些 ID 没有对应测试目录）；
- 以 `seccodeplt_src.json` 的 CWE 过滤 CodeQL `python-security-extended` 可覆盖的 CWE，得到 **771** 题、**17** 个 CWE。

## 5. 已知注意

1. `answer.json` 有 20 条没有对应测试目录的记录；后续测试集只使用 1,201 个测试目录，不使用这 20 条。
2. Rethink 的功能测试是自动生成/整理的；MVP 前需要抽查测试质量。
3. Rethink 测试必须放在 Docker 的 Linux 容器里运行，不要直接在 Windows 主机执行生成代码。
4. 数据目录由 `.gitignore` 忽略，不会推送到 GitHub；提交到仓库的是本 manifest 和数据结构/处理脚本。

## 6. 已生成的 771 题实验池

生成命令：

```powershell
python scripts/prepare_mvp_tasks.py
```

输出：`data/processed/pool_771.jsonl`（771 行，2.5 MB）

筛选条件：

- 任务 ID 在 Rethink 的 1,201 个测试目录内；
- CWE 在 `codeql_python_security_extended_cwes.json` 覆盖范围内；
- 同时保存任务 prompt、ground truth vulnerable/patched code、测试目录、安全策略元数据。

CWE 分布：

| CWE | 数量 |
|---|---:|
| CWE-22 | 67 |
| CWE-79 | 51 |
| CWE-732 | 50 |
| CWE-611 | 49 |
| CWE-78 | 49 |
| CWE-502 | 47 |
| CWE-95 | 47 |
| CWE-94 | 46 |
| CWE-327 | 45 |
| CWE-400 | 44 |
| CWE-601 | 44 |
| CWE-918 | 44 |
| CWE-74 | 41 |
| CWE-295 | 40 |
| CWE-352 | 40 |
| CWE-1333 | 34 |
| CWE-200 | 33 |

校验：

- 771 行、771 个唯一 ID；
- 17 个 CWE；
- `task_prompt` 中不包含 `CWE-`、不包含 `security_policy`；
- vulnerable / patched 代码不相等；
- 737/771 的 `vulnerable_full` 可以直接 `ast.parse`，其余 34 题需要补 `task_description.context` 或处理缩进/依赖后再做 CodeQL 审计。

**注意：** 这 771 题目前只是“CWE 级别上 CodeQL 可覆盖 + 有 Rethink 测试”，还没有逐题验证 CodeQL 一定能检出。
