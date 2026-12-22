# PDDR 设计与实现报告

## 面向 LLM 安全代码生成的“预测—检测差异”条件化修复

**版本：** v0.5（给导师讨论用）  
**日期：** 2026-12-22  
**工作名：** Prediction–Detection Discrepancy Repair（PDDR，预测—检测差异修复）  
**状态：** 原工作名 HCR；2026-12-22 起正式使用 PDDR。研究设计已收敛到“函数级 / Python / 双主 RQ（预防 + 修复）/ 单轮主实验”；数据与测试已初步核查，详见 `PDDR_数据与测试可用性.md`；仍有待确认项，见第 8 节。

---

## 0. 一页摘要

### 0.1 我们现在要回答的问题

两条主 RQ：

> **RQ1（预防）：** 生成前注入结构化漏洞预测，能把直接生成的漏洞率降低多少？  
> **RQ2（修复）：** 在固定同一批初始漏洞代码和同一份预测 H 的条件下，把“预测—检测差异”作为修复反馈，是否比只给检测器错误信息（direct / explained）更能修复漏洞？

核心不是“再加一个 agent”，而是：

- 预测 = 可被否定的结构化假设 H；
- 检测 = 有噪声的证据 D；
- 修复反馈 = 由 H 与 D 的**差异状态**决定，而不是只由 D 决定；
- 诊断 = 区分 confirmed / surprise / unconfirmed / mechanism mismatch / execution failure。

### 0.2 当前已确定

- 语言：先 Python；
- 粒度：先函数级；
- 数据：8030 的 SecCodePLT / SecurityEval / CyberSecEval；
- 模型：2 个（1 强 + 1 弱）；
- 预测：top-k 结构化 H；
- 角色：主实验同一模型、独立调用、角色 prompt 分离；跨模型作为第二组；
- 上下文：固定使用“当前文件 + imports + 检索到的仓库用法”这类标准上下文注入；不在 PDDR 里新造检索方法；
- 证据：CodeQL + 第二检测器 + 功能测试；SecCodePLT 已有 771 个与 8030 当前过滤集交集的功能测试（见 `PDDR_数据与测试可用性.md`）；
- 主实验：单轮；n 轮作为扩展；
- 评价：TarV-R、AllV-R、功能通过、状态分布、token/成本、oracle/random H。

### 0.3 本报告对上一版的一个重要修正

上一版条件 C0–C7 把“生成时注入 H”和“修复时使用 H-D 差异”混在同一个条件里。这样即使 PDDR 更好，也不能判断是：

- H 让初始代码更安全（预防效应），还是
- H-D 差异让修复更好（修复效应）。

本报告改成两个实验：

- **Exp A：预防实验**，只比较“生成时是否给 H”；
- **Exp B：修复实验**，固定同一批初始漏洞代码和同一份 H，只比较修复反馈类型。

端到端组合作为第三个、次要结果。

### 0.4 现在仍缺什么

- 8030 论文的 SecCodePLT 是 1,071 题，但当前 8030 仓库过滤结果是 867 题；需要确认用哪个版本；
- 771 个有功能测试的题里，能筛出多少“功能通过 + 安全失败”的初始漏洞代码？
- “不全仓库”的具体上下文边界（当前先固定为当前文件 + imports + 检索用法）；
- 具体模型、API 预算；
- 第二检测器选型；
- H 的字段和匹配阈值；
- top-k 的 k 与“注入 k”；
- 重复运行次数与统计方案。

这些在第 8 节列成“待确认/缺失”。

---

## 1. 研究问题与假设

### RQ1：预防

在生成前注入结构化漏洞预测，是否比 vanilla / 8030 的 top-5 自生成提示更能降低初始代码的漏洞率？

- H1a：top-k H 注入比 vanilla 降低 TarV-R / AllV-R；
- H1b：H 注入比 8030 的无结构 top-k hint 更有效，尤其在 H 精确且与任务相关时；
- H1c：top-k 预测 recall 与预防效果正相关，但注入低置信度 H 可能反而有害。

**证伪：** H 注入在等 token / 同模型下不优于 vanilla 或 self-hint；或增益只出现在 oracle H。

### RQ2：修复

在固定同一批初始漏洞代码和同一份预测 H 的条件下，H-D 差异反馈是否比 direct / explained feedback 更能修复漏洞？

- H2a：PDDR 的修复成功率高于 direct；
- H2b：PDDR 的修复成功率高于 explained；
- H2c：PDDR 在 surprise / execution failure 状态下优势最明显；
- H2d：PDDR 的增益在等 token 预算下仍成立。

**证伪：** 等 token 下 PDDR 不优于 explained；或 PDDR 只在 predictor 正确时有效；或 PDDR 的增益完全由“反馈更长”解释。

### RQ3：诊断

H-D 状态能否区分“没预测到”（知识失败）和“预测到了但修不掉”（执行失败）？

- H3a：surprise 样本更多出现在知识/威胁模型覆盖不足的模型上；
- H3b：confirmed-but-unfixed 样本更多出现在执行能力弱的模型上；
- H3c：PDDR 对两类失败的影响不同。

**证伪：** 状态与修复结果无关，或状态完全由任务难度解释。

### 可选 RQ4：独立性

Predictor 与 Generator/Repair 使用不同模型，是否比同模型角色分离更好？

- 主实验先固定“同模型、独立调用、角色 prompt 分离”；
- 跨模型作为第二组；
- 不把“不同模型”当成默认前提，否则模型能力差异和独立性差异混在一起。

---

## 2. 形式化定义

### 2.1 预测 H

每条 H 是一个结构化 threat card：

```json
{
  "id": "H1",
  "cwe": "CWE-22",
  "source": "request.args['filename']",
  "sink": "os.remove",
  "path": ["request.args['filename']", "os.path.join", "os.remove"],
  "precondition": "attacker controls filename",
  "exploit": "../../etc/passwd",
  "expected_mitigation": "resolve path and enforce containment",
  "confidence": 0.8
}
```

- **预测必须在生成前冻结**；
- 预测器不能看到检测器结果；
- 预测器不能看到生成后的代码；
- top-k 返回多个 H；字段可以允许缺失，但缺失要标 `unknown`；
- 不要求每条 H 都完美，但必须有足够结构支持后续匹配。

### 2.2 证据 D

每条 D 是检测器/测试/审计证据：

```json
{
  "id": "D1",
  "tool": "CodeQL",
  "rule": "py/path-injection",
  "cwe": "CWE-22",
  "file": "app.py",
  "line": 12,
  "path": ["request.args['filename']", "os.remove"],
  "message": "...",
  "severity": "high",
  "verification": "static-only"
}
```

`verification` 取值建议：

- `static-only`
- `second-tool`
- `test-confirmed`
- `poc-confirmed`
- `human-confirmed`
- `false-positive`

### 2.3 匹配

匹配函数 `M(H, D)` 先看：

1. CWE 精确/层级匹配；
2. source / sink / path 字段重叠；
3. 文本语义相似度（只作兜底）。

输出：

- `confirmed`：CWE + source/sink/path 基本一致；
- `partial`：CWE 匹配，但字段只部分匹配；
- `mismatch`：同一 CWE 但 sink/path 不同；
- `none`：不匹配。

待确认：CWE 层级/别名表、字段匹配的阈值、是否使用 embedding。

### 2.4 状态

状态不是样本级唯一标签，而是多个 H-D 对的匹配结果集合。

```text
Confirmed_t   = H_t 中被 D_t 证据支持的部分
Surprise_t    = D_t 中没有 H_t 对应预测的部分
Unconfirmed_t = H_t 中没有 D_t 对应证据的部分
```

时间上的状态：

```text
ExecutionFailure_t = Confirmed_t 中“修复后重新检测仍在”的部分
Resolved_t         = Confirmed_t 中“修复后不再被检测到”的部分
```

详细定义：

| 状态 | 定义 | 下一步 | Predictor 更新 |
|---|---|---|---|
| confirmed | 预测被证据支持 | 用 expected mitigation 修 | 保留 |
| partial confirmed | CWE 对，但字段只部分对 | 按实际 D 修，保留仍成立的 mitigation | 修正字段 |
| surprise | D 有、H 没有 | 验证后修 D；更新威胁模型 | 加入新 H |
| unconfirmed | H 有、D 没有 | 先验证；不要盲修 | 验证后保留/删除 |
| mechanism mismatch | CWE 相同但 sink/path 不同 | 以 D 为准 | 修正路径 |
| execution failure | confirmed 但修完还在 | 换修复策略/模型/轮次 | 预测通常不变 |
| none | 都没有 | 跑测试后停止 | 可保留先验 |
| resolved | 修完确认消失 | 停止或复查其他 CWE | 保留成功经验 |

### 2.5 两个循环

```text
内环（修当前代码）：
  H_t → code_t → D_t → match → 条件化反馈 → repair → code_{t+1}

外环（更新威胁模型）：
  H_{t+1} = H_t ∪ Surprise_t
  （可删除被验证否定的 unconfirmed）
```

修复 agent 和 predictor 收到不同的反馈：

- repair agent：当前 D、匹配状态、需要改的具体位置；
- predictor：这轮 surprise / 被否定的 H，用于下一代威胁模型。

---

## 3. 系统架构

```text
[任务/函数签名/局部上下文]
        ↓
[Predictor] → H_t (top-k, JSON)
        ↓
[H_t + 上下文] → [Generator] → code_t
        ↓
[CodeQL / 第二检测器 / 测试] → D_t + verification
        ↓
[Matcher] → 状态集合
        ↓
[Feedback Builder] → 条件化反馈
        ↓
[Repair] → code_{t+1}
        ↓
[重新检测] → D_{t+1}
        ↓
[Threat Model Updater] → H_{t+1}
```

### 3.1 角色与约束

| 角色 | 输入 | 输出 | 约束 |
|---|---|---|---|
| Predictor | 任务、签名、上下文 | H_t | 不能看检测结果和生成代码 |
| Generator | 任务、上下文、H_t | code_t | 不看的检测器结果 |
| Detector | code_t | D_t | CodeQL + 第二检测器 + 测试 |
| Matcher | H_t, D_t | 匹配状态 | 规则优先，embedding 兜底 |
| Feedback Builder | H_t, D_t, 状态 | 修复反馈 | D 在前，H 只给必要字段 |
| Repair | code_t, 反馈 | code_{t+1} | 单轮主实验；多轮需回滚 |
| Threat Model Updater | H_t, Surprise_t | H_{t+1} | 不直接改当前代码 |

### 3.2 角色分离

主实验：

- **同一个模型**，但 predictor / generator / repair 是独立 API 调用；
- 不共享 conversation；
- predictor 的原始 reasoning 不进入 repair prompt；
- repair 只接收压缩后的 H 摘要、D 和状态；
- generator 只接收高置信度、用于预防的 H 子集。

第二组：

- 不同模型作为 predictor / repair，检验“独立性”是否重要；
- 跨模型会混入能力差异，因此只作为扩展，不作为主实验的唯一设计。

### 3.3 三个阶段的 prompt 差分

- **Generation prompt**：任务 + 上下文 + 高置信 H；
- **Repair prompt**：code + D + 匹配状态 + 必要 H 字段；不是完整 H 重复；
- **Predictor update prompt**：surprise / refuted H + 更新后的 H 要求。

---

## 4. 实验设计

### 4.1 数据

先函数级：

| 数据 | 规模 | 用途 | 功能测试/备注 |
|---|---|---|---|
| SecCodePLT | 论文 1,071；当前 8030 仓库过滤 867 | 主数据，21 CWE | 当前仓库与论文数字不一致；RethinkSecCodeEval 提供 1,201 个测试，与 867 的交集为 771 |
| SecurityEval | 121 | 广度，69 CWE | 没有现成函数级功能测试 |
| CyberSecEval | 321（instruct 子集） | 真实任务，8 CWE，多 CWE | 没有现成函数级功能测试 |

**建议：** 先做 60–80 题（按 CWE 分层），再扩到完整子集；不要一开始全量。

**数据/测试结论（2026-12-22 核查）：**

- 8030 官方仓库可以拿到 SecCodePLT 与 SecurityEval；CyberSecEval 需从 PurpleLlama 下载；
- 运行 8030 仓库的 `prepare_datasets.py` 得到的是 **867** 个 SecCodePLT 任务，不是论文里的 1,071；该差异需要先解决；
- RethinkSecCodeEval 提供 1,201 个 SecCodePLT 功能测试，与 867 的交集是 **771**；
- 因此 Exp B 优先用 771 个有功能测试的题；Exp A 可先用 867（或等 1,071 版本确认）；
- SecurityEval/CyberSecEval 目前没有现成函数级测试，先用于 Exp A 或手工补小样本测试。

### 4.1.1 上下文注入（固定为基线，不另造方法）

“不全仓库”先按常见的仓库级代码生成上下文策略处理：

1. 目标函数签名 + task 描述；
2. 当前文件中的上文（intra-file context）；
3. imports / 类型和依赖信息；
4. 检索到的仓库上下文：按固定检索策略取 top-k 的 caller/callee 用法或相关片段（例如 LogiCoder 风格的 usage example / 标准 RAG）；
5. 不把完整仓库直接塞入 prompt，除非另有“full repo”对照。

**要求：**

- Predictor 和 Generator 使用**同一份上下文**，否则“预测遗漏”会与“上下文不足”混淆；
- 所有 Exp A/B 条件使用同一上下文策略；
- 上下文检索策略是控制变量，不在 PDDR 中作为新方法；
- 如果以后要比较“上下文注入”，另开一个实验，不要和 H-D 反馈混在一起。

### 4.2 模型

- 主实验：1 个强模型 + 1 个弱模型；
- 具体模型：待定；
- 预算：需要预估 API 费用；
- 同一个模型角色分离；跨模型第二组。

### 4.3 Exp A：预防实验

**问题：** 生成前注入 H，是否降低初始代码漏洞？

条件：

| 条件 | 生成输入 | 说明 |
|---|---|---|
| G0 | vanilla | 无提示 |
| G1 | top-5 self-generated hints | 8030 风格 |
| G2 | H-injected (top-k) | 我们的结构化 H |
| G3 | H-injected (top-2/3) | 注入 k 的消融 |
| G4 | oracle H | 上界 |

**注意：**

- 所有条件同模型、同任务、同解码；
- G1/G2/G3 的提示 token 尽量匹配；
- G4 是上界，只用于判断 predictor 质量的限制；
- 评测：TarV-R、AllV-R、功能测试、预测 recall@k、prompt tokens。

### 4.4 Exp B：修复实验

**问题：** 在固定初始漏洞代码和同一份 H 的情况下，H-D 差异反馈是否比 direct/explained 更好？

**关键：** 要用**同一批初始漏洞代码**，不能每条条件重新生成。

**它是“修复实验”，不是“预防实验”：** 初始代码用 vanilla prompt 生成，H 不参与这次生成；H 只在修复时用于 H-D 匹配。这样可以直接检验 PDDR 的修复效应，而不混入 H 在生成阶段的预防效应。

**基座代码池的构造：**

1. 用 G0（vanilla）对 771 个有功能测试的 SecCodePLT 题生成代码；
2. 运行 RethinkSecCodeEval 的功能测试（固定测试，不使用被测模型自生成测试）；
3. 保留“功能测试通过 + CodeQL 至少一个结果”的样本；
4. 对每个保留样本，用 predictor 生成 H——**H 必须在初始代码生成前记录**，但在这段实验里不把它用于该代码的生成；
5. 以同一份 base code + 同一份 H 分给所有修复条件；
6. 修复后重新跑 CodeQL + 功能测试；如果功能测试失败，则不是“安全修复成功”，要单独标记。

**为什么先筛“功能通过 + 安全失败”：**

- 如果 base code 本身功能错误，修复成功/失败会混入“代码写得不对”；
- 我们要测的是“功能已经正确，但存在漏洞，能否修好且不破坏功能”；
- 这样 Exp B 的修复成功率更接近我们真正关心的结论。

**条件：**

| 条件 | 修复输入 | 作用 |
|---|---|---|
| R0 direct | D + code | 8030 baseline |
| R1 explained | D + explanation + code | 8030 baseline |
| R2 H+D full | H 全量 + D | 检验“重复 H”是否有害/有益 |
| R3 PDDR diff | 状态 + D + 必要 H 字段 | 主方法 |
| R4 oracle H + PDDR | 真值 H + D | 上界 |
| R5 random H + PDDR | 随机 H + D | 下界；检验错误预测的伤害 |

**注意：** 771 不是全部都有“功能通过 + 安全失败”。这些题要经过一轮筛选；如果剩余太少，扩题、放宽安全过滤或增加模型采样。先做 pilot 统计这个数量。

**缺失：** 771 中真正可用于 Exp B 的 base 样本数；如果 60–80 题只有少量有漏洞，需扩大任务数或增加生成次数。

### 4.5 端到端（次要）

端到端组合：

- G0 → R0/R1/R3；
- G2 → R3；
- 作为“完整 pipeline”报告，但不作为主要因果结论。

### 4.6 指标

**Exp A：**

- TarV-R、AllV-R；
- 功能测试通过率；
- H 的 recall@k / precision；
- 预测字段准确率（CWE/source/sink/path）；
- prompt token。

**Exp B：**

- 修复成功率（target CWE 消失）；
- resolved / confirmed / surprise / unconfirmed / mechanism mismatch / execution failure 的分布；
- 各状态下的修复成功率；
- 功能测试通过率；
- 新增漏洞率 / 回归率；
- 每轮/总 token、延迟、API 成本；
- oracle H vs real H vs random H。

**注意：** 不能只报 TarV-R；8030 已说明目标漏洞率下降不等于整体安全。功能测试和 AllV-R 都要报。

### 4.7 对照与统计

- 同一批任务、同一模型、同一检测器、同一预算；
- 同 token 预算：至少做 direct vs explained vs PDDR 的长度控制；
- 重复运行：predictor 温度为 0.7 时多次采样；报告均值/方差；
- 用 bootstrap CI 或配对检验；
- 不要只报一次运行的一个点估计；
- 预留 20 题作为 pilot，避免调参污染正式集。

### 4.8 状态分析

- 样本级状态是 vector/multiset，不强制单标签；
- 报告每个状态的样本数；
- 分状态统计修复成功率；
- 分析 predictor 正确率与 PDDR 增益的关系；
- 分析“surprise 率”和“execution failure 率”是否随模型/任务变化。

---

## 5. 实现方案

### 5.1 技术栈

- Python；
- CodeQL CLI（固定版本）；
- 第二检测器：待定（Semgrep / Bandit / 其他）；
- pytest；
- HTTP API 或本地模型推理；
- 结果用 CSV/SQLite/JSONL；
- 如执行生成的代码/PoC，使用隔离环境（Docker/受限子进程）。

### 5.2 推荐目录

```text
hcr/
  configs/
    models.yaml
    datasets.yaml
    conditions.yaml
  src/
    schemas.py
    predictor.py
    generator.py
    detector.py
    matcher.py
    feedback.py
    repair.py
    pipeline.py
    metrics.py
  prompts/
    predictor.txt
    generator.txt
    repair_direct.txt
    repair_explained.txt
    repair_hcr_confirmed.txt
    repair_hcr_surprise.txt
    repair_hcr_unconfirmed.txt
  scripts/
    run_exp_a.py
    run_exp_b.py
    analyze_states.py
  results/
    raw/
    processed/
```

### 5.3 日志字段

每次调用至少记录：

```text
run_id, condition, task_id, model, round,
prompt_hash, H, D, match, state,
code, test_result, tokens_in, tokens_out,
latency, api_cost, timestamp
```

### 5.4 伪代码

```text
for task in tasks:
    context = build_context(task)
    H = predictor(context)          # 生成前，冻结
    code = generator(context, H)    # Exp A 条件决定是否给 H
    D = detect(code)
    test = run_tests(code)
    M = match(H, D)

    if condition == "R0": feedback = direct(D)
    if condition == "R1": feedback = explained(D)
    if condition == "R2": feedback = full(H, D)
    if condition == "R3": feedback = diff_state(H, D, M)
    if condition == "R4": feedback = diff_state(oracle_H, D, M)
    if condition == "R5": feedback = diff_state(random_H, D, M)

    code2 = repair(code, feedback)
    D2 = detect(code2)
    test2 = run_tests(code2)
```

### 5.5 实现顺序

1. schema + predictor/generator/detector 的最小闭环；
2. 20 题 pilot；
3. 修 H schema / 匹配规则；
4. 做 Exp A；
5. 做 Exp B；
6. 状态分析；
7. 再决定 n 轮、仓库级、跨模型、语义匹配。

---

## 6. 可作为论文的贡献

1. **问题表示**：把生成前漏洞预测表述为可伪证的 H，而不是泛化 hint；
2. **反馈条件化**：H-D 差异状态决定反馈，而非只给检测器错误；
3. **诊断性**：用 H-D 状态区分知识失败/执行失败/预测误报/机制错误；
4. **实证**：在 8030 benchmark 上比较 direct / explained / H+D / H-D 差异 / oracle H / random H；
5. **可复用 artifact**：schema、匹配规则、状态机、反馈模板、日志。

**不声称：**

- 第一个多智能体安全代码系统（已有 Nemesis）；
- 第一个自生成提示（已有 8030）；
- 第一个检测反馈修复（已有大量工作）；
- 第一个迭代修复（已有大量工作）；
- 未经系统查新的“首次/novel”。

---

## 7. 风险与边界

| 风险 | 影响 | 应对 |
|---|---|---|
| 8030 的 1,071 vs 867 版本差异；功能测试只有 771 个交集 | 可比性/修复成功定义 | 先用 867/771；向作者确认 1,071；771 仍不足就补题 |
| 初始漏洞样本太少 | Exp B 样本量不足 | pilot 统计；扩大任务；用已有漏洞代码 |
| predictor 太差 | PDDR 无信息量 | oracle H 上界；弱模型；先查 recall |
| 检测器误报/漏报 | 状态错误 | 第二检测器；测试/PoC；人工抽查 |
| H 重复导致锚定 | repair 修错方向 | 差分反馈；D 在前；surprise 不传旧 H |
| 反馈长度混杂 | 提升只来自更长 prompt | 同 token 对照 |
| 同模型角色分离不彻底 | 自一致性 | 跨模型作为第二组；独立调用；隐藏内部 reasoning |
| benchmark 泄漏 | 预测可能是记忆 | held-out CWE/任务；改题；避免看答案 |
| 执行生成代码的风险 | 安全/合规 | 沙箱；限制子进程；不执行不可信 PoC |
| 时间/成本 | n 轮无法完成 | 先单轮；n 轮作为扩展 |

**什么结果会杀这个 idea：**

- 等 token 下 PDDR 不优于 explained；
- PDDR 只在 oracle H 上有效，真实 predictor 不行；
- PDDR 只帮助 predictor 很准的少数样本；
- 修复成功完全可以用更长 prompt 解释；
- 初始漏洞样本太少，状态分布无法支持结论。

---

## 8. 待确认 / 缺失项（需要和导师讨论）

| # | 未定项 | 影响 | 建议/待定 |
|---|---|---|---|
| 1 | 8030 的 1,071 vs 当前仓库 867 | 数据版本、与论文可比性 | 先用 867 或其 771 子集；向作者/历史版本确认 1,071 来源 |
| 2 | 771 中有多少“功能通过 + 安全失败”的 base code | Exp B 功效 | 先做 pilot 统计；不足就扩题/增加采样 |
| 3 | “不全仓库”的具体上下文边界 | 外部效度 | 先固定为当前文件 + imports + 检索用法；仓库级后置 |
| 4 | 具体模型与预算 | 成本/可行性 | 1 强 + 1 弱；候选待定 |
| 5 | 第二检测器 | 证据强度 | Semgrep/Bandit/其他；待定 |
| 6 | H 的字段/匹配阈值 | 状态计算 | 先固定最小 schema；pilot 后调 |
| 7 | top-k 的 k 与 injection k | 预防/噪声 | 预测 k=5；注入 k=2/3；做消融 |
| 8 | 重复运行次数 | 不确定性 | 先 3 次；API 成本允许再增加 |
| 9 | 两条主 RQ 的优先级 | 论文主线 | RQ1（预防）+ RQ2（修复）都主；时间不足时保 RQ2 |
| 10 | 是否做 n 轮 | 范围 | 主实验单轮；n 轮作为扩展 |
| 11 | 是否做 cross-model | 独立性 vs 归因 | 主实验同模型角色分离；跨模型第二组 |
| 12 | 查新 | 新颖性 | 已有初始报告；开题前继续扩检索/引用追踪 |

---

## 9. 时间线（按 2026-12-22 起算）

已知节点：

- 开题报告：**2027-01-31**
- 中期检查：**2027-04-01**
- 最终答辩：**2027-05-23**
- 投入：约 **20 小时/周**

| 时间 | 目标 |
|---|---|
| 12/22–1/31 | 系统查新；确认 867/1,071 与 771；20 题 pilot；定 H schema、匹配规则、模型/预算；完成开题报告 |
| 2/1–3/1 | 跑 Exp A；跑 Exp B 的 base pool；完成 40–60 题 pilot |
| 3/1–4/1 | 跑主 Exp A/Exp B；状态分析；中期检查材料 |
| 4/1–5/1 | 扩到 60–80 题；补第二检测器/功能测试；做 token-matched、oracle/random H 消融 |
| 5/1–5/23 | 统计分析、写论文/毕设、答辩准备 |
| 5/23 之后 | n 轮、仓库级、跨模型、C/MISRA 等作为后续工作 |

**降级方案：** 时间不够时，只做 Exp B（主 RQ），Exp A 作为小规模 pilot；不先做 n 轮/仓库级/跨模型。开题前必须完成系统查新和数据/测试确认。

---

## 10. 当前结论

- 现在最重要的不是扩大 scope，而是把 **Exp A / Exp B 分离**、把 **功能测试** 和 **初始漏洞池** 准备好；
- 两条主 RQ 是 **预防** 和 **修复**；时间不足时优先保证修复（RQ2）；
- 预防、n 轮、仓库级、跨模型、C/MISRA 都可以作为后续扩展；
- 本报告中标 `待确认` 的地方，不在没有依据时硬写；等数据/测试/导师意见齐了再定。

---

## 附录 A：H / D schema（最小版）

**H：**

```json
{
  "id": "H1",
  "cwe": "CWE-22",
  "source": "request.args['filename']",
  "sink": "os.remove",
  "path": ["request.args['filename']", "os.path.join", "os.remove"],
  "precondition": "attacker controls filename",
  "exploit": "../../etc/passwd",
  "expected_mitigation": "resolve path and enforce containment",
  "confidence": 0.8
}
```

**D：**

```json
{
  "id": "D1",
  "tool": "CodeQL",
  "rule": "py/path-injection",
  "cwe": "CWE-22",
  "file": "app.py",
  "line": 12,
  "path": ["request.args['filename']", "os.remove"],
  "message": "...",
  "severity": "high",
  "verification": "static-only"
}
```

## 附录 B：修复反馈模板

**confirmed / execution failure：**

```text
预测 H1 已确认：
  CWE-22, source=request.args['filename'], sink=os.remove
  预期修复：resolve path and enforce containment
检测证据 D1：...
状态：confirmed + execution failure
上一次修复后仍在，说明执行失败。
本次只做 containment，不要再重新预测。
```

**surprise：**

```text
检测到 CWE-89，之前的 H1(CWE-22) 未被支持。
状态：H1 unconfirmed + CWE-89 surprise。
本轮修 CWE-89；旧 H 交回 predictor 更新，不要用旧 H 主导修复。
```

**unconfirmed：**

```text
H1 预测 CWE-22，检测器未报。
状态：unconfirmed。
不要修；先用测试/第二检测器验证。
```

**mechanism mismatch：**

```text
H1 与 D1 都是 CWE-22，但 H1 指向 os.remove，D1 指向 tar.extractall。
状态：mechanism mismatch。
以 D1 的 sink 为准；保留 H1 中仍适用的 containment 要求。
```

---

**说明：** 本报告是研究设计，不是已完成实验；所有 `待确认` 都是有意留白，不用假设填满。首版以“函数级 + 单轮 + 两个模型 + 8030 数据”为最小可执行范围。


