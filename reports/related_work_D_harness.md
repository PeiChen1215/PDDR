# D 处理与 CodeQL harness 的相关工作调研

**日期：** 2026-12-24  
**用途：** 为 PDDR 的 D 校准、函数级 source 建模和 CodeQL harness 设计寻找可复用的方法  
**范围：** 面向 LLM 生成代码安全评估、SAST 误报、CodeQL 自定义模型、执行式安全 oracle

## 0. 结论

没有找到现成的、专门针对“函数级 Python 生成代码”的 CodeQL harness 可以直接复制。  
但有四类工作值得应用：

1. **多检测器 + 多数票 + 人工复核**：直接改善 D 的可信度；
2. **CodeQL false positive 分类和 query refinement**：给 D 校准提供方法；
3. **CodeQL 自定义 source/sink/sanitizer 模型**：减少 harness 的人工拼接；
4. **执行式 security test oracle**：作为静态 D 的独立验证。

8030 本身只使用 raw CodeQL，没有 harness，也没有解决函数级 source 问题，因此只能作为对照基线。

## 1. 8030：raw CodeQL 基线

**Guiding AI to Fix Its Own Flaws**  
Yan et al., TOSEM 2026  
[arXiv:2506.23034](https://arxiv.org/abs/2506.23034)  
[DOI: 10.1145/3848030](https://doi.org/10.1145/3848030)

做法：

```text
生成代码 → extract_code → CodeQL python-security-extended → TarV-R / AllV-R
```

可借鉴：

- 统一使用固定 CodeQL 版本和 query suite；
- 生成代码和检测结果保留可复现中间产物；
- 在论文中明确 CodeQL 的 FP/FN 限制。

不可直接照搬：

- 没有 source injection；
- 没有 harness；
- 对纯函数任务的函数参数不作为 source；
- 没有系统性的 false positive 校准。

## 2. 多检测器 + 多数票 + 人工复核

### 2.1 How Safe Are AI-Generated Patches?

Sajadi et al.  
[arXiv:2507.02976](https://arxiv.org/abs/2507.02976)  
[ACM DOI: 10.1145/3861341](https://doi.org/10.1145/3861341)

方法：

- 同时使用 **CodeQL、Semgrep、Bandit**；
- 采用 conservative majority voting：至少两个工具独立报告，才把 patch 视为有安全风险；
- 文中说明他们手动检查实例来验证数据；
- 不是只看 raw CodeQL。

对 PDDR 的启示：

```text
D 不应该等于单一 CodeQL raw finding
D 可以多工具交叉验证
但多数票仍需要人工处理自定义 sanitizer 和工具共同盲区
```

可应用的指标：

```text
D_codeql
D_semgrep
D_bandit
D_consensus
D_manual
```

### 2.2 When AI Writes Code

Dectot--Le Monnier de Gouville et al., MSR 2026  
[DOI: 10.1145/3793302.3793584](https://doi.org/10.1145/3793302.3793584)

方法：

- 使用 **Bandit、Semgrep、SonarQube、CodeQL** 四引擎 SAST；
- 做 repository-level 的 agent-generated code 分析；
- 有 manual review 和 inter-rater reliability（报告中 Cohen's kappa 0.76）。

对 PDDR 的启示：

- 多引擎可以作为 D 的输入；
- 人工标注要有明确协议和一致性指标；
- Bandit 主要适用于 Python，适合当前数据；CodeQL/Semgrep 作为主要静态分析器。

## 3. CodeQL false positive 与 query refinement

**An Empirical Analysis of CodeQL False Positives and Query Refinements for Java Vulnerabilities**  
Sajadi et al.  
[arXiv:2609.04535](https://arxiv.org/abs/2609.04535)

方法：

- 对 167 个 CVE 实例运行 CodeQL Java security query suite；
- 人工确认 500 个 false positive；
- 归纳 FP 原因，并用修改后的 query 加 suppression predicates；
- 报告中 reviewed false positives 81.8% 被 refinement 去除，但在完整 selected-query 数据上只减少 15.8% 的 path/location，同时保留 7/8 true positives。

主要 FP 类型包括：

```text
Missed Path Constraint or Sanitization
Benign Execution Context
...
```

对 PDDR 的启示：

- 我们的 CWE-22 `relative_to`、CWE-78 list subprocess、简单 ReDoS 正好属于这类；
- 可以建立自己的 FP taxonomy；
- 可以写查询级 refinement，但必须保留 true positives；
- 这是 Java 工作，不能直接复制其 query，但方法可以迁移到 Python；
- 必须在独立数据上验证，避免看完 G2 后按 finding 调参。

## 4. CodeQL 自定义 source/sink/sanitizer 模型

官方文档：

- [Customizing Library Models for Python](https://codeql.github.com/docs/codeql-language-guides/customizing-library-models-for-python/)
- [Analyzing data flow in Python](https://codeql.github.com/docs/codeql-language-guides/analyzing-data-flow-in-python/)

CodeQL Python 支持通过 data extension 添加：

```text
sourceModel
sinkModel
summaryModel
sanitizerModel
```

可应用场景：

- 把自定义 `html.escape`、`relative_to`、`is_relative_to`、allowlist 等函数建模成 sanitizer；
- 把 `subprocess`、`os.system`、`eval`、`pickle.loads` 等建模成 sink；
- 把自定义校验函数建模成 barrier/sanitizer。

限制：

- `sourceModel` 主要处理外部 API 的数据源；
- 普通函数参数不是 CodeQL 默认 remote source；
- 函数参数作为 source 往往需要自定义 QL 查询，或继续用 harness 注入；
- Python 的 sourceModel kind 当前主要支持 remote，因此不能只靠 YAML 解决所有函数级 source 问题。

这意味着：

```text
sanitizer/sink 可以用 MaD + 自定义 query 修
function parameter source 需要 harness 或自定义 QL query
```

## 5. 执行式 security test oracle

**CWEval: Outcome-driven Evaluation on Functionality and Security of LLM Code Generation**  
Peng et al.  
[arXiv:2501.08200](https://arxiv.org/abs/2501.08200)

做法：

- 每题同时有 functionality test 和 security test；
- 用执行结果判断安全性，而不是只靠静态 finding；
- 对 DoS、输出、副作用等使用不同 oracle。

对 PDDR 的启示：

- security test 可以作为静态 D 的外部验证；
- 静态 D 的 false positive 可以用执行式测试降低；
- 但 CWEval 是独立 benchmark，不能直接替代我们的 1,305 题 D；
- 可以为高频 CWE 构建一个小子集 gold oracle。

## 6. Harness 设计：可以借鉴什么

### 6.1 不要只用 Flask return 作为 response

当前 harness：

```python
return target_function(request.args.get(...))
```

问题：

- 所有返回值都被当成 HTTP response；
- 非 HTML 函数也被 XSS 查询命中；
- G0 中 294/671 个 any 任务只有 XSS；G2 中 272/674。

建议：

```text
H_call：
  调用目标函数，但 route 返回常量；不让函数返回值成为 response source/sink

H_response：
  只用于确实返回 HTML/response 的任务
```

### 6.2 把 source injection 和 sink modeling 分开

- 函数参数作为 source：用 harness 或自定义 QL；
- response 作为 sink：单独建模；
- CWE-specific sink：通过 query 或 data extension 建模；
- 不要把“函数返回值”天然等同于“HTTP 响应”。

### 6.3 用自定义 QL 处理函数参数 source

可探索的查询结构：

```text
source = 目标函数的参数节点
sink = CWE-specific sink
config = TaintTracking::Global
```

优点：

- 不需要 Flask wrapper；
- 不会自动创造 XSS response sink；
- 可以精确控制 source 集合。

缺点：

- 每个 CWE/query 需要单独写；
- 需要与现有 `python-security-extended` 的 query 逻辑兼容；
- 工程成本比 harness 高。

### 6.4 Harness 不能按题特判

不要根据 target CWE、G2 finding 或题目 ID 来决定是否加 response sink。  
否则会重新引入 test-set tuning。

更合理的预定义规则：

- 默认使用 `H_call`；
- 只有在任务描述明确要求 HTML 输出时，才使用 `H_response`；
- 规则必须只依赖任务规格，不依赖答案或检测结果。

## 7. 对 PDDR 的具体建议

### 建议 A：先做 D 的多检测器对照

```text
CodeQL + Semgrep + Bandit
```

对 G0/G2 的同一批代码：

- 分别统计每个工具；
- 统计 agreed / disagreed；
- 统计 majority；
- 对 disagreement 和 high-risk CWE 人工复核。

### 建议 B：Harness v2

- 默认 call-only；
- 不把返回值作为 response；
- 单独设置 response harness 或自定义 XSS query；
- 使用类型/任务规格决定 response，而不是 target CWE。

### 建议 C：CodeQL 自定义模型

优先做：

- `relative_to` / `is_relative_to` / `parents`；
- `html.escape`；
- 自定义 SSRF allowlist；
- 自定义 subprocess list 规则。

但要作为通用语义模型，而不是按 G2 finding 逐题打补丁。

### 建议 D：Sparse gold set

抽样做人工标注：

- 覆盖 CWE-22、78、79、94、95、502、918；
- 统计 CodeQL/Semgrep/Bandit 的 precision；
- 估计 D_consensus 的 effect。

### 建议 E：CWEval-style tests

对高频 CWE 选一小部分任务，构造执行式 security test；  
作为 D 的独立验证，而不是替换整个 1,305 题静态分析。

## 8. 推荐优先级

```text
P0：Semgrep + Bandit 多引擎对照
P0：harness call-only / response 分离
P1：人工抽样 + FP taxonomy
P1：CodeQL sanitizer/sink MaD 模型
P2：自定义函数参数 source QL
P2：CWEval-style security tests
```

## 9. 不推荐

- 继续只用 raw CodeQL 作为最终 D；
- 使用 no-harness 作为主 D（已证明纯函数任务基本为 0）；
- 只做多数票而不做人工复核；
- 看完 G2 后按题加 sanitizer/harness；
- 直接照搬 8030 的 TarV-R/AllV-R 作为 PDDR 主指标。

## 10. 一句话

> 8030 只证明“raw CodeQL 可以统计”，没有解决函数级 source 和误报问题；  
> 更值得借鉴的是多引擎 SAST + 人工复核、CodeQL query refinement、MaD sanitizer/source 模型，以及 CWEval 式执行 oracle。
