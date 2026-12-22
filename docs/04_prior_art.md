# PDDR 系统查新报告

## 检索问题：是否有人做过“生成前结构化漏洞预测 → 生成后检测证据 → 预测-检测差异反馈 → 修复”的闭环？

**检索日期：** 2026-12-22  
**检索人：** 基于我们现有讨论与公开网络检索整理  
**对象：** LLM 安全代码生成 / 漏洞修复 / 预测—证据反馈 / 假设条件化修复  
**结论先行：** **没有检索到完全相同的闭环论文**；但相邻工作很多，且“生成前预测”“检测反馈修复”“假设池”“迭代修复”分别都已有工作。**PDDR 的新颖性必须落在“预测—检测差异”这个反馈条件上，而不能落在“多一个 agent”“自生成提示”“多轮修复”上。**

---

## 1. 检索边界

### 1.1 纳入

- 2022–2026 的英文论文/预印本；
- 与 LLM 代码生成、漏洞检测、漏洞修复、安全反馈、agentic repair、hypothesis-driven repair 相关；
- 与“生成前预测/诊断”“生成后检测/反馈”“预测与证据比较”“迭代修复”至少一个环节有交集。

### 1.2 排除

- 只做传统漏洞检测、不涉及 LLM 的论文；
- 只做漏洞分类/定位、不涉及生成或修复的论文；
- 只做非安全领域 hypothesis-conditioned repair 的论文（作为术语碰撞保留，不作为直接竞争）；
- 纯商业系统无公开技术细节的条目。

### 1.3 检索源与限制

- 检索源：Google Scholar 入口、ACM DL、IEEE Xplore、arXiv、OpenAlex/Crossref/Semantic Scholar 的公开接口、GitHub、Hugging Face、论文官方页面。
- 2026-12-22 尝试 OpenAlex、Crossref、Semantic Scholar API 时遇到 429；arXiv API 在当前环境不可达。因此本次以 **web search + 纸本/预印本页面 + 官方仓库** 为主，不能视为完整 PRISMA 系统综述。
- 未检索 CNKI/万方（中文文献）；未购买/无权限的全文只读摘要。
- 2026 年的多篇论文是预印本或新近会议论文，未经独立复现。

### 1.4 检索词

```text
prediction-conditioned repair
hypothesis-conditioned repair
prediction verification mismatch code repair
self-generated vulnerability hints
vulnerability prediction before code generation
secure code generation agent red team blue team
feedback granularity vulnerability repair
iterative vulnerability repair LLM static analysis
CWE classification guided secure code generation
prediction of security outcomes before LLM rewrite
hypothesis pool automated program repair
execution grounded vulnerability repair
counterexample-guided LLM repair
```

---

## 2. 候选论文集合

| # | 工作 | 年份/来源 | 做了什么 | 与 PDDR 的最近点 | 关键缺口 |
|---|---|---|---|---|---|
| 1 | Guiding AI to Fix Its Own Flaws [1] | TOSEM 2026 | 自生成 top-5 漏洞提示；direct/explained/self-explained 修复 | 预测 + 检测反馈 | 提示不是结构化 H；RQ1/RQ2 分开；没有 H-D 差异反馈 |
| 2 | SEEK: Agentic Knowledge Graph Retrieval for Secure Code Generation [2] | arXiv 2026 | Planner agent **先预测 CWE**，Selection agent 校验预测与检索知识，再生成代码 | 生成前 CWE 预测 + 验证 | 验证的是预测/检索知识，不是生成后的代码；没有检测—差异—修复闭环 |
| 3 | SecureCoder: Towards Secure Code Generation With LLMs… [3] | TSE 2025 | 先理解任务，多标签匹配 CWE，再生成安全 guideline | 生成前 CWE 预测 | 没有检测证据/修复闭环 |
| 4 | SecureForge [4] | arXiv 2026 | 用 Semgrep 检测结果优化 **全局 system prompt** | 检测驱动安全改进 | 全局、离线；不是实例级预测，也不是修复闭环 |
| 5 | JevVibe [5] | arXiv 2026 | 先用 CWE 分类器诊断生成的代码，再指导 repair | 诊断引导修复 | 诊断发生在代码生成后；没有生成前 H，也没有 H-D 差异 |
| 6 | How Well Do LLMs Serve as End-to-End Secure Code Agents for Python? [6] | arXiv 2025 | self-review、self-repair；发现 self-repair blind spots；用语义分析引擎做迭代修复 | 自检 + 迭代修复 | 没有生成前结构化预测；没有预测—检测差异；self-repair 有盲点 |
| 7 | SCAFFOLD-CEGIS [7] | arXiv 2026 | 研究迭代代码修改中的安全退化，提出语义锚定、gated verification、failure assimilation | 迭代修复中的安全控制 | 不涉及生成前预测；不涉及“预测—检测差异” |
| 8 | Utilizing Dynamic Context and Static Analysis for Agent-Based APR [8] | IEEE Access 2026 | Context Updater、Hypothesis Updater、静态分析工具套件，做迭代 APR | hypothesis pool + 静态分析 + 迭代 | 通用 APR，不是安全漏洞；没有生成前 H；没有预测—检测差异 |
| 9 | RESKILL [9] | EMNLP 2026 | 交互式语言 agent 的 failure attribution + structured repair；比较 “hypothesis-conditioned repair” baseline | “hypothesis-conditioned repair” 术语 | 不是代码安全；是 agent skill repair；不能直接等同 PDDR |
| 10 | Verify Before You Fix [10] | arXiv 2026 | 检测器预测不等于确认；修复前先做 execution grounding | 证据/验证先于修复 | 没有生成前 H；没有 H-D 差异反馈 |
| 11 | Nemesis [11] | IEEE 2026 | red team / blue team / judge 多智能体，在 codebase 中找漏洞并 patch | 红蓝对抗 + 漏洞修复 | 主要是代码生成后的发现/修补；不是生成前预测；没有 H-D 差异 |
| 12 | Exploring Potential Vulnerabilities in LLM-Generated Code [12] | LLNL/AI4DEMONS 2026 | 在 LLM rewrite 前用静态特征预测 repository 级安全结果 | 生成前风险预测 | 预测是 classifier；不是结构化 H；没有修复反馈闭环 |
| 13 | SecCoder [13] | EMNLP 2024 | 检索安全示例作为 demonstration，提升安全生成 | 安全知识检索 | 不是生成前漏洞假设；没有 H-D 差异 |
| 14 | SemCRS [14] | CCS 2026 | PoV 执行验证 + patch 生成，形成验证闭环 | 证据验证 + 修复 | 不是生成前 H；没有预测—检测差异 |
| 15 | Persistent Human Feedback [15] | IEEE 2026 | 将人类反馈持久化到 RAG 中，复用于安全生成/检测 | 反馈持久化 | 不是结构化预测；不是差异反馈 |

**注：** [15] 为相邻工作，不是 PDDR 的直接竞争；列入是为了说明“反馈复用”已有先例。

---

## 3. 最接近的几篇：逐篇对比

### 3.1 8030：自生成 hints + direct/explained feedback

- **做什么：** 任务→模型生成 top-5 CWE 提示→把提示放回生成 prompt；另做生成后 direct/explained feedback 修复。
- **和 PDDR 的重叠：** 都有“生成前预测”和“生成后检测反馈”。
- **关键差别：**
  - RQ1 的 prediction 只是 `CWE-ID: short description`，不是结构化 H；
  - RQ1 的 prediction 没有和生成后的检测结果做匹配；
  - RQ2 的 direct/explained 反馈只基于 D，不基于 H-D 差异；
  - 没有“confirmed/surprise/unconfirmed/execution failure”状态；
  - 修复是单轮，不是 n 轮。
- **结论：** 8030 是 PDDR 最重要的直接基线，不是竞争论文。

### 3.2 SEEK：生成前预测 CWE + 检索知识

- **做什么：** Planner 先预测可能出现的 CWE，检索 Graph RAG 知识；Selection agent 联合评估预测和检索候选，必要时 re-plan；再生成。
- **重叠：** 生成前预测 + 预测结果参与后续流程。
- **关键差别：**
  - 没有“生成后 CodeQL 检测和证据匹配”；
  - 没有用预测—检测差异条件化修复；
  - 它验证的是“预测和检索知识是否合适”，不是“预测是否被生成代码的证据支持”；
  - 没有区分知识失败/执行失败。
- **结论：** SEEK 说明“生成前预测 CWE + 验证”本身已有强先例；PDDR 的增量必须是**生成后的 evidence mismatch + repair**。

### 3.3 JevVibe：诊断引导的修复

- **做什么：** 用 CWE 分类模型诊断已生成代码，再把诊断 CWE 给 repair agent。
- **重叠：** 预测 CWE 用于修复。
- **关键差别：**
  - 诊断发生在**代码生成后**，是从代码反推 CWE；
  - 没有生成前 H；
  - 没有将 H 和检测证据的差异作为反馈。
- **结论：** 它是“prediction/diagnosis-guided repair”的强相邻工作；PDDR 是“pre-generation hypothesis + post-generation evidence mismatch”的 repair。两者都预测 CWE，但时间点和信息结构不同。

### 3.4 How Well Do LLMs Serve as End-to-End Secure Code Agents

- **做什么：** 研究 LLM 的 self-review/self-repair；发现 self-repair blind spots；用语义分析引擎做迭代修复。
- **重叠：** 自检、迭代修复、检测反馈。
- **关键差别：**
  - 不自生成结构化 H；
  - 没有 H-D 匹配；
  - 没有“知识失败 vs 执行失败”的状态区分；
  - 其结论反而支持 PDDR 的动机：self-repair 有盲点，需要更结构化的证据/反馈。
- **结论：** 它是“自检/迭代修复”的直接背景，不能声称“迭代修复”本身是新的。

### 3.5 SCAFFOLD-CEGIS：迭代修复中的安全退化

- **做什么：** 发现多轮迭代中 specification drift 导致安全退化；提出语义锚定、gated verification、failure assimilation。
- **重叠：** 多轮修复、验证门控、失败经验。
- **关键差别：**
  - 没有生成前 H；
  - 没有预测—检测差异；
  - 但其结果提醒 PDDR：n 轮并不天然安全，必须有回滚/门控。
- **结论：** 直接支持 PDDR 的停止/回滚设计，也是“多轮修复”主要风险证据。

### 3.6 Hypothesis Updater / agent-based APR

- **做什么：** 通用 APR 中维护 hypothesis pool，结合动态上下文、静态分析工具、失败反馈迭代修复。
- **重叠：** hypothesis 表示、hypothesis 更新、静态分析反馈、迭代修复。
- **关键差别：**
  - 目标是通用 bug，不是安全 CWE；
  - 没有“生成前 H”；
  - 没有预测—检测差异；
  - 但说明“hypothesis pool + feedback”在 APR 里已有成熟先例。
- **结论：** PDDR 不能把“hypothesis pool”当成新概念；要强调跨阶段（生成前/生成后）和代码安全。

### 3.7 RESKILL：术语碰撞

- **做什么：** 交互式语言 agent 的 failure attribution / structured repair；在 ALFWorld/TextCraft 上比较 “hypothesis-conditioned repair”。
- **重叠：** 使用 “hypothesis-conditioned repair” 这个词。
- **关键差别：**
  - 不是代码安全；
  - 不是生成前漏洞预测；
  - 不是 CodeQL/静态分析证据；
  - 但只要搜索 “hypothesis-conditioned repair”，会先看到它。
- **结论：** **PDDR 这个名字有术语碰撞风险**；正式论文标题/摘要建议避免把 “Hypothesis-Conditioned Repair” 作为唯一品牌词，或明确限定 “for secure code generation”。可考虑工作名改为 **PDDR（Prediction–Detection Discrepancy Repair）** 或 **HEMR（Hypothesis–Evidence Mismatch Repair）**。

### 3.8 Verify Before You Fix / SemCRS / Nemesis

- **Verify Before You Fix：** 说明 detector 预测不等于确认；修复前要验证。支持 PDDR 的“证据分级”，但没有 H。
- **SemCRS：** PoV 验证 + 修复，说明“验证闭环”不是新概念；但它是检测/修复，不是生成前 H。
- **Nemesis：** red/blue/judge 多智能体，说明“对抗式多智能体”本身不新；且主要是 post-code。
- **结论：** 这些工作覆盖了“验证”“红蓝对抗”“修复”组件；PDDR 不能靠这些组件单独主张新颖性。

### 3.9 LLNL：rewrite 前预测安全结果

- **做什么：** 用轻量静态特征训练分类器，在 LLM rewrite 前预测 repository 级高严重漏洞结果；也分析 rewrite 后的安全变化。
- **重叠：** “生成/改写前预测安全风险”。
- **关键差别：**
  - 预测是 classifier，不是 LLM 的结构化 H；
  - 预测的是 repository 级风险，不是任务级 CWE/path；
  - 没有“生成后检测—预测差异—修复”的闭环。
- **结论：** 支持“生成前风险预筛有价值”，但不是 PDDR 的直接竞争。

### 3.10 SecureForge / SecureCoder / SecCoder

- **SecureForge：** 用静态分析结果优化全局 prompt；是离线 prompt optimization，不是 per-instance H-D 差异。
- **SecureCoder：** 任务→CWE 多标签分类→安全 guideline；是生成前知识匹配，不是检测后修复。
- **SecCoder：** 检索安全示例做 demonstration；是检索增强，不是 H-D 差异。
- **结论：** 这些工作覆盖了“安全知识/提示注入”的多种形态；PDDR 的新意必须集中在“把预测作为可验证假设、用差异条件化修复”。

---

## 4. 证据矩阵

| 工作 | 生成前预测 | 结构化 H | 生成后检测 | H-D 差异/匹配 | 按差异条件化修复 | 迭代修复 | 安全代码 |
|---|---|---|---|---|---|---|---|
| 8030 | ✓ | 部分（CWE+short desc） | ✓（RQ2） | ✗ | ✗ | ✗ | ✓ |
| SEEK | ✓ | 部分（CWE） | ✗ | ✗ | ✗ | re-plan 一次 | ✓ |
| SecureCoder | ✓ | 部分（CWE/guideline） | ✗ | ✗ | ✗ | ✗ | ✓ |
| SecureForge | ✗（全局 prompt） | ✗ | ✓（离线） | ✗ | ✗ | 迭代 prompt | ✓ |
| JevVibe | ✗（代码后诊断） | 部分（CWE） | ✓ | ✗ | 部分（诊断→修复） | 单轮/repair | ✓ |
| How Well | ✗ | ✗ | ✓ | ✗ | ✗ | ✓ | ✓ |
| SCAFFOLD-CEGIS | ✗ | ✗ | ✓ | ✗ | ✗ | ✓（带门控） | ✓ |
| Hypothesis Updater | ✗ | 部分（hypothesis pool） | 静态/测试 | ✗ | 部分（失败反馈） | ✓ | ✗（通用 APR） |
| RESKILL | ✗ | 部分（failure hypotheses） | 环境 retest | 部分（失败归因） | 部分 | ✓ | ✗（agent skills） |
| Verify Before You Fix | ✗ | ✗ | ✓ | ✗ | ✗ | 单轮/验证 | ✓ |
| Nemesis | ✗ | 部分（exploit chain） | ✓ | ✗ | 部分（red/blue） | ✓ | ✓ |
| LLNL | ✓（classifier） | ✗ | ✓（rewrite 后） | ✗ | ✗ | ✗ | ✓ |
| **PDDR** | **✓** | **✓** | **✓** | **✓** | **✓** | 可选 | ✓ |

**结论：** 表中没有任何一行同时满足“生成前结构化 H + 生成后检测 + H-D 匹配 + 按差异条件化修复”。这是 PDDR 目前最清晰的空白。

---

## 5. 新颖性判断

### 5.1 可以说的话

> 截至 2026-12-22，我们的检索没有发现一篇工作把“生成前结构化漏洞假设”和“生成后检测证据”进行显式匹配，并用二者差异来条件化修复反馈，同时区分 confirmed / surprise / unconfirmed / execution failure 等状态。

### 5.2 不能说的话

- 不要声称“第一个自生成漏洞提示”（8030）。
- 不要声称“第一个生成前 CWE 预测”（SEEK、SecureCoder）。
- 不要声称“第一个检测反馈修复”（8030、JevVibe、How Well）。
- 不要声称“第一个迭代修复”（How Well、SCAFFOLD-CEGIS、Hypothesis Updater）。
- 不要声称“第一个红蓝多智能体”（Nemesis）。
- 不要声称“第一个 prediction-conditioned repair”（没有找到，但“没有找到”不等于不存在；不能写 first）。
- 不要用 “Hypothesis-Conditioned Repair” 作为唯一新词，已有 RESKILL 的术语碰撞。

### 5.3 最安全的新颖性表述

> To our knowledge, this is the first empirical study that uses the discrepancy between a **pre-generation structured vulnerability hypothesis** and **post-generation detection evidence** as a conditioning signal for secure code repair, and diagnoses the discrepancy into knowledge failures vs execution failures.

注意：这是“to our knowledge + empirical study”，不是“we are first to predict”；需要后续系统检索确认。

### 5.4 最容易被审稿人挑战的点

1. **这和 SEEK 的预测有什么不同？**
   - SEEK 在生成前预测 CWE 并验证检索知识；PDDR 要等生成后拿检测证据验证预测，并用差异修代码。
2. **这和 JevVibe 的 CWE 诊断修复有什么不同？**
   - JevVibe 的诊断在代码生成后；PDDR 的 H 在生成前，D 在生成后，关键是两者的差异和状态。
3. **这和 8030 的 hints+feedback 有什么不同？**
   - 8030 的 hint 不结构化，也不和 D 比较；RQ2 的反馈只来自 D。
4. **这和 Hypothesis Updater 的 hypothesis pool 有什么不同？**
   - 后者是通用 APR 的多 hypothesis 迭代；PDDR 是安全生成前/后跨阶段的 H-D 对齐。
5. **H-D 差异是否只是“更长 prompt”？**
   - 必须做等 token 对照（direct / explained / H+D full / H-D diff）。
6. **H-D 差异是否只对 oracle H 有效？**
   - 必须做 real H、oracle H、random H 的对比，并报告 predictor quality。
7. **n 轮是否必要？**
   - 主实验先单轮；n 轮作为扩展；SCAFFOLD-CEGIS 已说明多轮可能退化。

---

## 6. 对 PDDR 设计的直接启示

1. **不要把贡献写成“agentic red team”**：Nemesis、SEEK 已经覆盖红蓝/规划。
2. **不要把贡献写成“自生成提示”**：8030 已经覆盖。
3. **不要把贡献写成“检测反馈修复”**：JevVibe、How Well、8030 已经覆盖。
4. **核心必须是 H-D 差异的条件化反馈 + 状态诊断**。
5. **必须加入 H+D 全量重复对照**，验证“差异”不是“更多 H”。
6. **必须报告 predictor quality**；否则 PDDR 只是在证明“好预测有用”。
7. **必须报告 self-repair blind spots**；同模型角色分离可能不足，考虑跨模型作为第二组。
8. **必须预注册 stop/rollback**；多轮可能退化。
9. **PDDR 名字建议改**：避免和 RESKILL 的 “hypothesis-conditioned repair” 撞；可用 PDDR/HEMR 作正式名，PDDR 作内部工作名。
10. **查新还要继续**：Scopus/DBLP/Google Scholar 全文、中文文献、引用追踪、作者主页；当前只是系统化初步检索。

---

## 7. 下一步检索建议

- Google Scholar 精确短语：
  - `"prediction-conditioned repair"`
  - `"hypothesis-conditioned repair"` + `code`
  - `"prediction"` `"detection"` `"mismatch"` `"repair"`
  - `"hypothesis"` `"evidence"` `"repair"` `"LLM"`
- ACM DL / IEEE Xplore / DBLP：
  - secure code generation + CWE prediction
  - vulnerability repair + feedback + agent
  - program repair + hypothesis + static analysis
- 引用追踪：
  - 8030 的 forward citations；
  - SEEK、JevVibe、SCAFFOLD-CEGIS、How Well 的 references/citations；
  - 重点看 2025–2026 的才出现的工作。
- 中文文献：CNKI/万方关键词“大模型 安全代码生成”“漏洞预测 修复 反馈”。
- 专利/工业系统：GitHub、Hugging Face、arXiv 之外的 agentic secure coding 产品。
- 如果可能，使用有 API 的 Scopus/Web of Science/Semantic Scholar 账号做可重复检索。

---

## 8. 检索结论（给导师的一句话）

> 目前没有看到完全相同的 PDDR 闭环，但相邻工作非常密集：生成前 CWE 预测（SEEK、SecureCoder）、检测反馈修复（8030、JevVibe、How Well）、hypothesis pool/迭代修复（Hypothesis Updater、SCAFFOLD-CEGIS）、红蓝多智能体（Nemesis）都已存在。因此这个工作的新意必须严格限定在 **“用预测—检测差异来条件化修复，并区分知识失败与执行失败”**，不能靠“多 agent”或“自生成提示”本身。

---

## 9. 参考文献

[1] Hao Yan, Swapneel Suhas Vaidya, Xiaokuan Zhang, Ziyu Yao. *Guiding AI to Fix Its Own Flaws: An Empirical Study on LLM-Driven Secure Code Generation.* ACM TOSEM 2026. https://arxiv.org/abs/2506.23034

[2] Varun Gadey, Markus Tohn, Li-Chao Wu, Ahmad-Reza Sadeghi, Alexandra Dmitrienko. *SEEK: Agentic Knowledge Graph Retrieval for Secure Code Generation.* arXiv:2610.14968, 2026. https://arxiv.org/abs/2610.14968

[3] Jianguo Zhao, Yuqiang Sun, Cheng Huang, Chengwei Liu, YaoHui Guan, Yutong Zeng, Yang Liu. *Towards Secure Code Generation With LLMs: A Study on Common Weakness Enumeration.* IEEE TSE 2025. https://doi.org/10.1109/TSE.2025.3619281

[4] *SecureForge: Finding and Preventing Vulnerabilities in LLM-Generated Code via Prompt Optimization.* arXiv:2605.08382, 2026. https://arxiv.org/abs/2605.08382

[5] Arshak Rezvani, Sasha Behrouzi, Ahmad-Reza Sadeghi. *JevVibe: Efficient Classification-Guided Secure Code Generation.* arXiv:2609.34963, 2026. https://arxiv.org/abs/2609.34963

[6] Jianian Gong, Nachuan Duan, Ziheng Tao, Zhaohui Gong, Yuan Yuan, Minlie Huang. *How Well Do Large Language Models Serve as End-to-End Secure Code Agents for Python?* arXiv:2408.10495, 2025. https://arxiv.org/abs/2408.10495

[7] Yi Chen, Yun Bian, Haiquan Wang, Shihao Li, Zhe Cui. *SCAFFOLD-CEGIS: Preventing Latent Security Degradation in LLM-Driven Iterative Code Refinement.* arXiv:2603.08520, 2026. https://arxiv.org/abs/2603.08520

[8] Aslan Safarovich Abdinabiev, Eunseo Jung, Byungjeong Lee. *Utilizing Dynamic Context and Static Analysis for Agent-Based Automated Program Repair.* IEEE Access 2026. https://ieeexplore.ieee.org/document/11513852

[9] *RESKILL: Explicit Failure Attribution and Structured Repair for Interactive Language Agents.* EMNLP 2026. https://aclanthology.org/2026.emnlp-main.2024/

[10] *Verify Before You Fix: Agentic Execution Grounding for Trustworthy Cross-Language Code Analysis.* arXiv:2604.10800, 2026. https://arxiv.org/abs/2604.10800

[11] *Nemesis: An Adversarial Multi-Agent AI Framework for Proactive Vulnerability Discovery and Patch Synthesis.* IEEE 2026. https://ieeexplore.ieee.org/document/11448038

[12] Eisha Nathan, Kristine Monteith. *Exploring Potential Vulnerabilities in LLM-Generated Code.* LLNL-CONF-2024296, 2026. https://www.osti.gov/biblio/17428305

[13] *SecCoder: Towards Generalizable and Robust Secure Code Generation.* EMNLP 2024. https://aclanthology.org/2024.emnlp-main.806/

[14] *SemCRS: Streamlining Vulnerability Discovery and Patching with LLMs.* ACM CCS 2026. https://dl.acm.org/doi/abs/10.1145/3830454.3846402

[15] Ehsan Firouzi, Mohammad Ghafari. *Persistent Human Feedback, LLMs, and Static Analyzers for Secure Code Generation and Vulnerability Detection.* IEEE SANER 2026. https://www.semanticscholar.org/paper/Persistent-Human-Feedback%2C-LLMs%2C-and-Static-for-and-Firouzi-Ghafari/c2e2fb87ec93b915f9281f3b195f0848a9ef0bb2

---

**限制：** 本报告是 2026-12-22 的检索快照，不是完整系统综述（未使用 Scopus/WoS/CNKI，部分 2026 预印本未经复现）。结论是“目前没有检索到完全相同的闭环”，不是“数学上不存在”。正式开题前建议再做一次全文级、引用追踪级检索。

