# Clean 57 数据集

**日期：** 2026-12-23  
**来源：** `data/mvp/candidates_200.jsonl`（200 题，17 个 CWE）  
**输出：** `data/mvp/clean_57.jsonl`

## 定义

只有同时满足以下三项，才进入 `clean_57`：

```text
vulnerable 代码：CodeQL + harness 检出数据集 target CWE
patched 代码：CodeQL + harness 不再检出同一个 target CWE
Rethink patched 功能测试：与 ground truth 匹配
```

## 数量与分布

```text
200 题候选 → 57 题 clean
CWE 分布：
  CWE-79:  12
  CWE-95:  12
  CWE-611: 11
  CWE-502:  8
  CWE-94:   8
  CWE-1333: 6
```

只覆盖 **6 个 CWE**，不是 17 个 CWE 全覆盖。

## 每条记录包含

- SecCodePLT 原始任务字段；
- `task_prompt`；
- `ground_truth.vulnerable_full` / `patched_full`；
- `metadata`；
- `split: "clean_57"`；
- `audit`：
  - `codeql_vulnerable_target_found`
  - `codeql_patched_target_found`
  - `codeql_vulnerable_found_cwes`
  - `codeql_patched_found_cwes`
  - `codeql_vulnerable_n_findings`
  - `codeql_patched_n_findings`
  - `rethink_task_status`
  - `rethink_matches`
  - `rethink_mismatches`

## 注意

1. 这里的“clean”是**当前审计流程定义**，不是人工确认的最终 ground truth；
2. 57 题只覆盖 6 个 CWE，主要是：
   - 79 XSS；
   - 95 eval injection；
   - 611 XXE；
   - 502 deserialization；
   - 94 code injection；
   - 1333 ReDoS；
3. 其他 CWE（如 22、78、327、732 等）因为 patched 残留、与 target 不匹配或 Rethink 问题，未进入；
4. 这 57 题适合开始 H-D MVP，但不能代表 17 个 CWE；论文中要明确报告这个筛选偏差。

## 生成命令

```powershell
python scripts/build_clean_set.py
```
