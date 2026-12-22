# PDDR 数据与测试可用性检查

**日期：** 2026-12-22  
**目的：** 回答“能不能拿到数据、有没有功能测试、能不能支撑 Exp A/Exp B”。

---

## 1. 结论

- **8030 的代码和数据可以拿到。** 官方仓库：https://github.com/Ziyu-Yao-NLP-Lab/LLM-Safe-Code-Gen
- **SecCodePLT 的功能测试可以拿到。** RethinkSecCodeEval 提供 1,201 个任务的功能测试：https://github.com/Utah-SaLT-Lab/RethinkSecCodeEval
- **但 8030 的 SecCodePLT 当前仓库过滤结果是 867 题，和论文写的 1,071 题不一致。** 这是一个需要解决的数据版本差异。
- **SecurityEval 没有现成函数级功能测试。** CyberSecEval instruct 子集也没有现成函数级功能测试。
- 目前最可行的组合：
  - **Exp B（修复）**：用 SecCodePLT 的 771 题（有功能测试 + 在 8030 当前过滤集内）；
  - **Exp A（预防）**：用 867 题（8030 当前代码过滤集），或等 1,071 版本确认；
  - **SecurityEval/CyberSecEval**：用于广度/真实任务对照，但若要做功能测试需要额外补。

---

## 2. 8030 官方仓库

克隆位置：`D:\Gitproject\nuaa\_work\repos\LLM-Safe-Code-Gen`

### 2.1 数据文件

| 数据 | 仓库状态 | 说明 |
|---|---|---|
| SecCodePLT | 已包含 `data/SecCodePLT/seccodeplt_src.json` | 1,345 条原始记录 |
| SecurityEval | 已包含 `data/SecurityEval/securityeval_dataset.json` | 121 条 |
| CyberSecEval instruct | 需要下载 | 从 PurpleLlama 的 `CybersecurityBenchmarks/datasets/instruct/instruct.json` 下载，代码自动筛选 Python 子集 |
| CWE 资料 | 已包含 | `all_cwe.json`、`codeql_python_security_extended_cwes.json` |

### 2.2 论文数字与仓库数字不一致（重要）

- 论文 Table 1 / 正文：SecCodePLT 过滤后 **1,071** 个任务，21 CWE。
- 运行仓库的 `prepare_datasets.py`，当前得到 **867** 个任务；仓库提示丢弃 10 个 CWE（77, 120, 281, 338, 347, 367, 770, 862, 863, 915），共 478 条。
- 计算：`1,345 - 478 = 867`。
- 论文说排除 6 个 CWE、274 条；`1,345 - 274 = 1,071`。

**判断：** 仓库当前数据/CodeQL CWE 列表和论文的 1,071 版本不一致，可能来自数据版本或 CWE 过滤集合变化。**在正式实验前必须决定用 867 还是尝试重建 1,071；不能混合使用。**

### 2.3 没有功能测试

8030 仓库的 `prepare_datasets.py` 只生成 `{id, dataset, cwe_id, task}`；`compute_metrics.py` 只计算 TarV-R/AllV-R。没有 pytest/功能测试。

---

## 3. RethinkSecCodeEval 功能测试

克隆位置：`D:\Gitproject\nuaa\_work\repos\RethinkSecCodeEval`

- 仓库：https://github.com/Utah-SaLT-Lab/RethinkSecCodeEval
- 论文：*A Comprehensive Study of LLM Secure Code Generation*，arXiv:2503.15554
- 许可：Apache 2.0
- 功能测试：`data/unittest/` 下有 **1,201** 个任务目录；
- 参考答案：`data/answer.json`（约 61.8 MB）；
- 运行方式：生成 `{"task_id": ..., "solution": ...}`，`preprocess.py` 把代码分发到测试目录，`test_runner.py` 执行，`get_result.py` 与 `data/answer.json` 比较；
- **高风险：** README 明确提醒生成代码可能包含 `rm -rf` 等危险操作，必须在容器中运行。

### 3.1 与 8030 当前过滤集的交集

- 8030 当前 `prepare_datasets.py` 产生的 SecCodePLT 任务：**867**
- Rethink 有功能测试的任务：**1,201**
- 交集：**771**

因此，**771 个 SecCodePLT 任务同时满足：在 8030 当前过滤集内 + 有功能测试**。

### 3.2 测试质量注意

- 这些测试是生成/整理的 unit tests，比较的是函数返回结果与 `data/answer.json`；
- 测试可能不完美，且某些代码执行有副作用；
- 运行时要容器化，输出/超时限制；
- 不要把测试结果和生成代码放在同一受信环境中。

---

## 4. SecurityEval

克隆位置：`D:\Gitproject\nuaa\_work\repos\SecurityEval`

- https://github.com/s2e-lab/SecurityEval
- 版本 v2.1：121 个 prompt，69 个 CWE；
- 仓库包含 `dataset.jsonl`、`Testcases_Prompt`、`Testcases_Insecure_Code`、CodeQL/Bandit 配置与结果；
- **没有函数级功能测试**（没有 pytest/unit test/answer）。
- 适合：
  - Exp A 的预防测量；
  - CWE 广度；
  - 补 20–30 个手工测试后做小规模功能验证。
- 不适合直接做“修完是否功能正确”的大规模 Exp B。

---

## 5. CyberSecEval

- 来源：https://github.com/meta-llama/PurpleLlama，`CybersecurityBenchmarks/datasets/instruct/instruct.json`
- 8030 使用 351 条 Python secure-code-generation 任务，过滤后 321 条，8 CWE；
- **没有现成函数级功能测试**（instruct 子集）；
- 特点：真实任务、多 CWE 共现、解释更长；Exp B 里有很多“多漏洞”状态，适合检验 state 逻辑，但功能测试需要额外补。

---

## 6. 推荐的数据使用方案

### 6.1 最小可行（先做）

```text
Exp B 主实验：
  SecCodePLT 的 771 题（有功能测试 + 8030 当前过滤集）

Exp A 预防：
  SecCodePLT 867 题（和 Exp B 的初始代码可复用）
  或等确认 1,071 版本后再统一

SecurityEval：
  121 题，用于 Exp A 的广度/外部效度
  （不放 Exp B 主实验，除非补测试）

CyberSecEval：
  321 题，用于 Exp A/Exp B 的真实任务扩展
  （功能测试需要补）
```

### 6.2 如果要和 8030 论文数字直接对齐

- 需要先解决 867 vs 1,071 的版本差异；
- 否则只能报告“当前仓库 867 题”，并明确说明；
- 不能把 8030 论文的 1,071 结果和当前 867 结果直接对比，除非知道过滤差异。

### 6.3 对 Exp B 的直接影响

- 从 771 题出发；
- 先用 vanilla 生成代码，运行功能测试；
- 保留“功能测试通过 + CodeQL 至少一个结果”的题；
- 需要预估：771 中通过功能测试且失败安全的比例；如果太少，扩题或降低功能过滤严格度；
- 这 771 题里还要看 target CWE 与 CodeQL 结果是否可匹配；不一定所有题都适合 PDDR。

---

## 7. 需要确认/补做

1. 8030 论文的 1,071 版本能否从仓库历史/作者处恢复？当前 867 是数据版本变化还是过滤差异？
2. Rethink 测试的 771 个任务中，多少题能生成“功能通过且安全失败”的 base code？
3. SecurityEval 是否值得手工补 20–30 个测试？还是只用于 Exp A？
4. CyberSecEval 是否接受“security-only，无功能测试”作为扩展？
5. 容器化运行环境是否可用（Docker/Charliecloud）？

---

## 8. 参考链接

- 8030 代码：https://github.com/Ziyu-Yao-NLP-Lab/LLM-Safe-Code-Gen
- SecCodePLT HF：https://huggingface.co/datasets/Virtue-AI-HUB/SecCodePLT
- SecurityEval：https://github.com/s2e-lab/SecurityEval
- CyberSecEval/PurpleLlama：https://github.com/meta-llama/PurpleLlama
- RethinkSecCodeEval：https://github.com/Utah-SaLT-Lab/RethinkSecCodeEval
- Rethink paper：https://arxiv.org/abs/2503.15554

**结论：** 数据不是障碍；功能测试也不是完全没有——SecCodePLT 有 1,201 个功能测试，和 8030 当前过滤集有 771 个交集。真正要先解决的是 8030 的 1,071/867 版本差异，以及 771 题里能筛出多少“功能通过且安全失败”的 base code。

