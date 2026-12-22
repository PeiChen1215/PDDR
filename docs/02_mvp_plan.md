# PDDR 最小 MVP 方案

**工作名：** Prediction–Detection Discrepancy Repair（PDDR，预测—检测差异修复）  
**原工作名：** HCR（Hypothesis-Conditioned Repair）  
**日期：** 2026-12-22  
**目标：** 先用最小的函数级实验，验证“能不能跑通”和“这个信号值不值得继续”，不是论文正式实验。

---

## 0. 一句话

> 用 20 个有功能测试的 Python 函数级安全任务、一个 DeepSeek 模型、CodeQL + Rethink 测试，做一轮“预测 H → 生成代码 → 检测 D → 修复反馈 → 再检测”的 MVP，先看数据、状态和流程是否成立。

---

## 1. 不锁 8030 数据集

数据选择标准：

1. Python、函数级、有 CWE/漏洞标签；
2. 有函数级功能测试；
3. CodeQL 能检测；
4. 开源、可获取、可复现。

**MVP 先用 SecCodePLT + RethinkSecCodeEval 的 771 题子集**，原因不是“它是 8030 的数据”，而是：

- SecCodePLT 有 CWE 标签、代码生成任务；
- Rethink 有 1,201 个功能测试；
- 与 8030 当前过滤集交集为 771；
- 功能测试可以验证“修复有没有破坏功能”。

**不是锁定：** SecurityEval、CyberSecEval、SecRepoBench、LSCBench 等，后续都可以加。MVP 只需 20 题；先证明 pipeline，不证明哪个数据集最好。

---

## 2. MVP 模型与工具

| 项 | MVP 设定 |
|---|---|
| 模型 | DeepSeek API（默认 `deepseek-chat`；如你想用 `deepseek-reasoner` 可换） |
| 角色 | predictor / generator / repair 都是独立调用、独立 prompt；先用同一个 DeepSeek 模型 |
| 检测器 | CodeQL 2.27.6 + python-security-extended |
| 功能测试 | RethinkSecCodeEval 的固定测试（不生成测试） |
| 运行环境 | Ubuntu / WSL；Rethink 测试在容器中跑 |
| 第二检测器 | MVP 暂不做；后面再补 Semgrep/Bandit |
| 轮数 | 1 轮；MVP 不做 n 轮 |
| 预测 | top-3 结构化 H；生成时注入 top-2 高置信项 |
| 温度 | H 生成 0.7；代码生成/修复 0；同一任务可复现 |
| 任务数 | 20 题（按 CWE 分层） |

**DeepSeek 环境：**

- API key 放在环境变量 `DEEPSEEK_API_KEY`，不要写进仓库；
- 默认 endpoint：`https://api.deepseek.com/chat/completions`；
- 如果当前账号的模型名不是 `deepseek-chat`，以你实际可用的为准；
- API key 没设置之前，只能搭 scaffold，不能跑真实生成。

---

## 3. MVP 的三步

### Step 0：数据与 base 池

选 20 个 SecCodePLT 任务（要求在 Rethink 771 子集内；按 CWE 分层，不选同一类）。

```text
20 tasks
  → DeepSeek 生成 vanilla code
  → CodeQL 检测
  → Rethink 功能测试
  → 记录：功能是否通过、CodeQL 是否报、报了什么 CWE
```

**输出：** 20 题里有多少“功能通过 + CodeQL 至少一个结果”。

**门槛：**

- 如果 < 8 题，不急着做修复；扩大到 40–60 题，或换/加数据；
- 如果 ≥ 8 题，进入 Exp B。

### Step 1：Exp A（预防，小规模）

20 题，2 个条件：

| 条件 | 生成输入 | 目的 |
|---|---|---|
| G0 | vanilla | 直接生成 baseline |
| G2 | H-injected top-2 | 看 H 注入是否降低初始漏洞率 |

可选 G1（8030 top-5 self-hint）作为对照，但 MVP 可以不做。

**记录：**

- TarV-R / AllV-R；
- 功能测试通过率；
- H 是否被模型使用（定性看修复/生成代码）；
- H 的 JSON 解析是否成功；
- token / 时间。

**注意：** 20 题只能看“方向”，不追求统计显著性。

### Step 2：Exp B（修复，小规模）

只取 Step 0 中“功能通过 + CodeQL 至少一个结果”的题，记为 N（目标 ≥ 8）。

对同一批 base code、同一份 H：

| 条件 | 修复输入 | 目的 |
|---|---|---|
| R0 | direct CodeQL feedback | baseline |
| R1 | explained feedback | 8030 风格 baseline |
| R3 | PDDR 差异反馈 | 主方法 |

MVP 先不做 R2（H 全量重复）、R4（oracle H）、R5（random H）；正式实验再加。

修复后：

- CodeQL 再检测；
- Rethink 功能测试；
- 记录状态：confirmed / surprise / unconfirmed / mechanism mismatch / execution failure；
- 记录修复成功率、功能通过、token。

**门槛：**

- 如果 N < 8，先扩题；不要用 3–5 个样本得出“PDDR 更好/不好”的结论；
- 如果状态里 surprise 或 execution failure 为 0，说明样本或 H 设计需要调整。

---

## 4. MVP 通过标准

MVP 不是“证明 PDDR 有效”，而是回答 4 个问题：

1. **数据/工具链能跑通吗？** CodeQL、Rethink 测试、DeepSeek API、结果记录。
2. **H 能稳定输出结构化 JSON 吗？** 解析成功率、字段缺失率。
3. **能筛出足够的 base 漏洞样本吗？** 20/40 题中“功能通过 + 安全失败”的数量。
4. **状态分布是否出现？** 至少出现 confirmed；最好有 surprise / execution failure。

**如果 4 个都成立：** 进入正式实验（扩到 60–80 题、加第二检测器、oracle/random H、token-matched 对照等）。
**如果 base 池太小或 H 解析差：** 先修数据/ schema，不要急着做全量实验。

---

## 5. 成本预期

20 题 MVP 的调用量大致：

- H：20 次；
- 生成：20 × 2 条件 = 40 次；
- 修复：N × 3 条件（若 N=8，则 24 次）；
- 解释：N 次（如果 R1 用 GPT/DeepSeek 生成解释）。

总共约 100 次左右调用，DeepSeek API 成本可控；主要成本是 **CodeQL/测试** 时间。

---

## 6. 需要你提供/确认

1. `DEEPSEEK_API_KEY` 环境变量（或告诉我 key 在哪，不要直接发聊天）；
2. 实际使用的 DeepSeek 模型名（默认 `deepseek-chat`）；
3. CodeQL 2.27.6 安装路径/命令；
4. Docker/WSL 中能跑 Rethink 测试；
5. 确认 MVP 数据用 SecCodePLT 的 771 子集；不是锁 8030，只是因为目前只有它有现成功能测试；
6. 若 20 题 base 池不足，是否允许扩到 40–60 题。

---

## 7. 交付物

```text
mvp/
  data/          # 20 tasks + IDs
  prompts/       # predictor/generator/repair
  runs/          # raw DeepSeek responses
  codeql/        # SARIF
  tests/         # Rethink results
  results.jsonl  # 每题的状态、指标、token
  mvp_report.md  # 可行性结论
```

**不做的：** 不在 MVP 中做 n 轮、仓库级、跨模型、C/MISRA、完整第二检测器、统计显著性；这些等 MVP 通过后再加。

