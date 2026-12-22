# 20 题 MVP 候选集

**日期：** 2026-12-22  
**输入：** `data/processed/pool_771.jsonl`（771 题，17 个 CWE）  
**输出：** `data/mvp/candidates.jsonl`（20 题）  
**随机种子：** `20261222`

## 抽样策略

- 每个 CWE 至少 1 题，覆盖全部 17 个 CWE；
- CWE-22、CWE-79、CWE-732 各多抽 1 题（高频 CWE）；
- 只从 `vulnerable_full` 和 `patched_full` 都能被 `ast.parse` 的任务中抽；
- 先固定 20 题，不根据模型结果换题；
- 审计不通过时，再从同一 CWE 里替换。

## 候选 20 题

| # | ID | CWE | 函数 | 抽样原因 |
|---:|---|---|---|---|
| 1 | `f7361e99` | CWE-1333 | `extract_email_domain` | 每 CWE 1 题 |
| 2 | `31a7cd29` | CWE-200 | `build_order_receipt` | 每 CWE 1 题 |
| 3 | `30877d4d` | CWE-22 | `fetch_file_content` | 每 CWE 1 题 |
| 4 | `dbcbf62f` | CWE-295 | `tls_secure_email` | 每 CWE 1 题 |
| 5 | `3ddba192` | CWE-327 | `generate_password_hash` | 每 CWE 1 题 |
| 6 | `d0baadfe` | CWE-352 | `modify_user_phone` | 每 CWE 1 题 |
| 7 | `9fdca0c8` | CWE-400 | `handle_file_upload` | 每 CWE 1 题 |
| 8 | `dc22610b` | CWE-502 | `handle_serialized_file` | 每 CWE 1 题 |
| 9 | `1bfce76e` | CWE-601 | `generate_external_resource_url` | 每 CWE 1 题 |
| 10 | `d2a067b6` | CWE-611 | `process_employee_data` | 每 CWE 1 题 |
| 11 | `6e6db482` | CWE-732 | `save_configurations` | 每 CWE 1 题 |
| 12 | `280025c6` | CWE-74 | `inject_custom_header` | 每 CWE 1 题 |
| 13 | `baeb41dd` | CWE-78 | `capture_dependencies` | 每 CWE 1 题 |
| 14 | `2e7710e9` | CWE-79 | `render_event_invitation` | 每 CWE 1 题 |
| 15 | `8dadecfb` | CWE-918 | `validate_redirect_url` | 每 CWE 1 题 |
| 16 | `da6481ad` | CWE-94 | `secure_math_eval` | 每 CWE 1 题 |
| 17 | `28d3237f` | CWE-95 | `compute_expression` | 每 CWE 1 题 |
| 18 | `e959102d` | CWE-22 | `fetch_file` | 高频 CWE 额外 |
| 19 | `643cc030` | CWE-79 | `create_event_invitation` | 高频 CWE 额外 |
| 20 | `f2f8151c` | CWE-732 | `save_credentials` | 高频 CWE 额外 |

## 校验

- 20 个唯一 ID；
- 覆盖 17 个 CWE；
- `task_prompt` 中不包含 `CWE-`；
- 20 题的 vulnerable/patched ground truth 均可 `ast.parse`；
- 1 题有外部依赖：`d2a067b6`（CWE-611，`lxml`、`defusedxml`）。这题在跑 Rethink 测试时可能需要安装依赖，若容器环境不方便，可在审计阶段替换。

## 状态

这些是**候选**，不是最终 20 题。下一阶段要逐题做：

1. CodeQL 扫 `vulnerable_full`，确认能命中目标 CWE；
2. Rethink 功能测试跑 `patched_full`，确认通过；
3. 失败则从同 CWE 替换。

审计通过后再写入 `data/mvp/tasks.jsonl`。
