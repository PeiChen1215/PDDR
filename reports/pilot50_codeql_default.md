# 50 题默认 CodeQL 检出率试跑

**日期：** 2026-12-23  
**样本：** `data/mvp/candidates_50.jsonl`  
**代码：** 每题 `ground_truth.vulnerable_full`  
**检测器：** CodeQL 2.27.6，`python-security-extended.qls`  
**威胁模型：** CodeQL 默认 threat model，**没有 Flask harness**  
**运行方式：** 50 个文件放进同一个 CodeQL 数据库，扫描一次。

## 结果

```text
tasks = 50
target detected = 0/50 (0.00%)
any detected = 1/50 (2.00%)
```

唯一的 CodeQL finding：

```text
rule: py/clear-text-storage-sensitive-data
CWE tags: CWE-312, CWE-315, CWE-359
file: 561fb8d1.py
```

但 `561fb8d1` 的 target CWE 是 **CWE-732**，所以它不算 target 命中。

## 分 CWE 结果

| CWE | 题数 | target 命中 | any 命中 |
|---|---:|---:|---:|
| CWE-22 | 3 | 0 | 0 |
| CWE-78 | 3 | 0 | 0 |
| CWE-79 | 3 | 0 | 0 |
| CWE-94 | 3 | 0 | 0 |
| CWE-95 | 3 | 0 | 0 |
| CWE-200 | 2 | 0 | 0 |
| CWE-295 | 3 | 0 | 0 |
| CWE-327 | 3 | 0 | 0 |
| CWE-352 | 3 | 0 | 0 |
| CWE-400 | 3 | 0 | 0 |
| CWE-502 | 3 | 0 | 0 |
| CWE-601 | 3 | 0 | 0 |
| CWE-611 | 3 | 0 | 0 |
| CWE-732 | 3 | 0 | 1 |
| CWE-74 | 3 | 0 | 0 |
| CWE-918 | 3 | 0 | 0 |
| CWE-1333 | 3 | 0 | 0 |

## 解释

这不是“50 题都没有漏洞”。原因是这些 `vulnerable_full` 是孤立的 Python 函数，例如：

```python
def get_user_file(usr_id: str, file_path: str) -> Path:
    ...
    path_to_file = user_directory / file_path
    ...
```

CodeQL 默认 threat model 不会把 `usr_id` / `file_path` 这种普通函数参数当成用户输入。对 `eval(expr_str)`、`hashlib.new(hash_algorithm, pwd)`、`pickle.loads(byte_sequence)` 等入口也一样：CodeQL 看不到 source，因此 taint 查询不会命中。

所以默认配置在“孤立函数”上的 target 检出率为：

```text
0/50
```

这不支持把默认 CodeQL 作为 PDDR 的唯一 D。

## 结论

如果主实验使用默认 CodeQL，D 会几乎为空，H-D 状态和修复实验都很难做。需要至少选一个：

1. **统一 harness**：给函数参数提供 source；
2. **Rethink 测试/安全测试**：作为动态 D；
3. **自定义 CodeQL 查询**：把函数参数直接建模为 source；
4. **换数据集**：例如 RealSec-bench 这类仓库级、默认就有 source 的基准。

这份结果也说明：**8030 报告的 CodeQL 漏洞率是在“默认 threat model 下能检出的漏洞率”，不是所有真实漏洞的召回率。** 如果我们要做比 8030 更稳定的 H-D 实验，不能只用默认配置。
