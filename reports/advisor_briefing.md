# PDDR 阶段性研究汇报

**汇报日期：** 2026-12-24  
**研究主题：** LLM 安全代码生成中的预测—检测差异与修复  
**当前阶段：** 已完成 H 预测、G0/G2 生成、Harness V2、多工具 D 和一轮人工复核；尚未完成 H-D 矩阵和 repair

---

## 0. 一句话总结

我们目前已经验证了实验流水线可以跑通：用 LLM 生成前预测的安全风险 H 注入生成过程，比较无 H 的 G0 和有 H 的 G2 在 CodeQL / Semgrep / Bandit 下的 CWE 检出差异。

阶段性人工复核显示：

```text
H 在 CWE-95、CWE-502 上有较明显收益；
H 在 CWE-78 command injection 上没有明显收益；
原始 CodeQL 中 G2 更多的结果，很大一部分来自误报。
```

因此，当前结果不是“H 无效”，而是：

> **H 可能是类别选择性的：它减少了部分真实问题，但没有解决命令注入。整体效果还需要完整的 D 校准和 H-D 矩阵才能确认。**

---

## 1. 研究目标

PDDR（Prediction–Detection Discrepancy Repair）关注的是：

```text
生成前预测 H
    → 生成代码
    → 检测器 D
    → H 和 D 是否一致
    → 后续修复
```

具体来说，我们希望回答三个问题：

1. 在生成代码之前，让 LLM 先预测可能出现的 CWE 风险 H，是否能让它生成更安全的代码？
2. H 预测的 CWE、source、sink、path 和实际检测结果 D 是否一致？
3. H 和 D 不一致时，能否通过后续修复减少漏洞？

当前已有工作主要完成第 1 步的前半部分，并开始处理第 2 步所需的 D 可信度问题。

---

## 2. 数据与实验设置

### 2.1 数据集

```text
主数据集：SecCodePLT 清洗版
文件：data/processed/sec_1305.jsonl
规模：1,305 题
CWE：27 类
```

原始 SecCodePLT 有 1,345 题，删除了 40 条 ground truth 语法错误任务后得到 1,305 题。

当前没有按 CodeQL target detection 对数据做筛选，也没有按 Rethink 功能测试做筛选。

### 2.2 两个条件

```text
G0：不注入 H，LLM 直接生成
G2：先预测 H top-5，再注入 top-3 H 生成
```

H 为空时使用 vanilla prompt；本次实际运行中 H 均为非空，因此没有触发空 H fallback。

### 2.3 H 的信息隔离

H 的输入只包含 `task_prompt`，不包含：

```text
target CWE
security_policy
rule
D
生成代码
patched code
Rethink
```

这样保证了 H 是生成前预测，而不是看到了答案后反推。

### 2.4 模型配置

```text
model: deepseek-flash
thinking: disabled
temperature: 0.7
max_tokens: 32768
```

H 和 G2 使用相同模型和采样设置；thinking disabled 后 reasoning tokens 为 0。

### 2.5 完成度

```text
G0：1,305 题
H：1,305 题，top-5 全部非空
G2：1,305 题生成
G2 代码分析：1,304 / 1,305
```

G2 缺失 1 题：

```text
d2026de7
finish_reason=length
completion_tokens=32768
```

生成代码被截断，无法解析，因此暂时缺失。

---

## 3. 检测器 D 的处理

### 3.1 为什么需要 Harness

CodeQL 默认 threat model 不会把普通 Python 函数参数当作数据流 source。  
直接对函数级生成代码运行默认 CodeQL 时，目标 CWE 的检出基本为 0。

因此当前使用 Flask harness 来注入函数级 source。

最初 harness 直接把函数返回值作为 Flask response，导致大量非 HTML 函数被报 XSS。  
Harness V2 把 source 和 response sink 拆开：

```text
HV2_call：
  调用目标函数，但 route 返回常量 "ok"
  不把函数返回值作为 HTTP response

HV2_response：
  只在任务规格要求 HTML/response 输出时使用
```

Harness V2 的 G0/G2 生成结果：

```text
G0：1,305 个（call 1,234，response 71）
G2：1,304 个（call 1,233，response 71）
```

71 个 HTML/response 任务包括：

```text
CWE-79：51
CWE-74：10
CWE-77：10
```

### 3.2 Harness V2 的效果

旧 harness → Harness V2：

```text
G0 findings：1,292 → 917
G2 findings：1,709 → 1,360
```

被移除的只有 response 相关的：

```text
py/reflective-xss
py/stack-trace-exposure
```

其他 CodeQL rule 数量不变。  
这说明 Harness V2 确实只改动了 response sink，没有改变函数内部的 source→sink 分析。

但 H2 之后仍然存在：

```text
CWE-22 sanitizer 识别不足
CWE-78 list subprocess 误报
CWE-1333 简单正则误报
CWE-918 自定义 allowlist 识别不足
```

因此还需要多工具协同和人工 D 校准。

---

## 4. 多工具协同

当前 D 的原始输入：

```text
CodeQL：python-security-extended
Semgrep：p/security-audit
Bandit：默认规则
```

工具级结果：

| 工具 | G0 findings | G0 tasks | G2 findings | G2 tasks |
|---|---:|---:|---:|---:|
| CodeQL（H2） | 917 | 391 | 1,360 | 409 |
| Semgrep | 130 | 121 | 103 | 93 |
| Bandit | 400 | 253 | 388 | 248 |

### 4.1 一致性结果

Task-level：

```text
2-of-3 task：G0 191，G2 186
3-of-3 task：G0 72，G2 48
```

CWE-level：

```text
2-of-3 task-CWE pairs：G0 39，G2 29
3-of-3 task-CWE pairs：G0 4，G2 0
```

### 4.2 结果方向的变化

```text
CodeQL 单独：
  G0 391 tasks → G2 409 tasks
  G2 更多

多工具 task-level 2-of-3：
  G0 191 → G2 186
  G2 更少

多工具 CWE-level 2-of-3：
  G0 39 → G2 29
  G2 更少
```

也就是说，多工具一致性和人工复核后的方向，与 CodeQL-only 的方向相反。

---

## 5. 人工复核

### 5.1 复核范围

对 CWE-level 2-of-3 的全部 68 个 task-CWE pairs 做人工复核：

```text
G0：39 个
G2：29 个
```

标签：

```text
TP：真实问题
FP：误报
UC：不确定，需要动态测试或更多上下文
```

### 5.2 Consensus 内的 TP/FP

| 条件 | CWE | 总数 | TP | FP | UC |
|---|---|---:|---:|---:|---:|
| G0 | CWE-78 | 17 | 13 | 4 | 0 |
| G0 | CWE-95 | 14 | 4 | 10 | 0 |
| G0 | CWE-502 | 8 | 8 | 0 | 0 |
| **G0 合计** |  | **39** | **25** | **14** | 0 |
| **G2** | CWE-78 | 29 | 9 | 18 | 2 |
| **G2 合计** |  | **29** | **9** | **18** | **2** |

CWE-level consensus 的 precision 约为：

```text
G0：25 / 39 = 64.1%
G2：9 / 29 = 31.0%
```

这说明多工具 consensus 本身仍然不是可靠的 gold label。

### 5.3 配对复核后的 H 效果

如果只看 G0/G2 各自的 consensus TP，会得到：

```text
G0：25
G2：9
```

但两边 consensus task 集合不同，不能直接配对比较。  
进一步检查对应任务的 G0/G2 代码后：

```text
G0 真 TP：30
G2 真 TP：18
G2 UC：2
```

其中：

```text
G0 的 5 个 CWE-78 真漏洞没有被 G0 consensus 捕获；
G2 的 9 个 CWE-78 真漏洞没有进入 G2 consensus，但 G2 代码仍执行用户可控命令。
```

分项：

```text
CWE-78：G0 18 → G2 18
CWE-95：G0 4 → G2 0
CWE-502：G0 8 → G2 0
```

因此，配对复核后的保守估计是：

```text
绝对减少：12 个 true TP
保守估计（把 2 个 UC 算作 G2 TP）：减少 10 个
相对减少：33%–40%
```

也就是说：

> H 在 CWE-95 / CWE-502 上有效，但在 CWE-78 上没有减少；整体减少幅度约为 33%–40%，而不是较早的 raw CodeQL 结果所显示的“G2 更差”。

---

## 6. 当前应该怎么理解这些结果

### 6.1 原始 CodeQL 的“G2 更多”不可靠

CodeQL 单独看：

```text
G0 917 findings → G2 1,360 findings
```

但主要增加来自：

```text
py/path-injection
py/command-line-injection
py/log-injection
py/full-ssrf
```

其中 path injection 的很多 finding 包含：

```python
Path.resolve()
relative_to()
is_relative_to()
parents
```

CodeQL 没有把这类 sanitizer 识别出来。

CWE-78 的很多 finding 是：

```python
subprocess.run([fixed_command, user_arg], shell=False)
```

这类不是 shell command injection。

### 6.2 H 不是全面有效

从已复核的任务看：

```text
CWE-95：明显减少
CWE-502：明显减少
CWE-78：没有减少
```

因此 H 的效果可能是类别依赖的。  
它可能让模型避免了 eval / pickle，但没有让模型避免用户可控的命令执行。

### 6.3 D 仍然不可信

当前 D 存在两层问题：

1. **工具误报**：路径 sanitizer、list subprocess、arg injection 等；
2. **工具漏报**：G0/G2 都有真实 CWE-78 没有进入 CWE-level consensus。

因此 D 不能直接当 gold label。  
当前多工具共识只能作为 triage，不能作为最终结论。

---

## 7. 当前限制

1. 人工复核只覆盖 CWE-level 2-of-3 的 68 个任务，以及它们的配对对照；不是全部 1,305 题；
2. CodeQL-only 的 CWE-22 path 和 XSS 尚未纳入本次复核；
3. CWE-95 的限制 eval 判定是静态判断，没有动态 fuzz；
4. CWE-78 的固定命令任务只排除了 shell injection，未完全排除 argument injection；
5. G2 少 1 题 `d2026de7`，因为 32k token 截断；
6. H-D 矩阵尚未开始；
7. repair / Rethink / 功能测试尚未开始。

---

## 8. 下一步计划

优先顺序建议：

1. **H-D 矩阵**  
   用 H 的 top-5 预测与 G0/G2 的 D 结果比较：
   - H 预测的 CWE 是否被 D 检出；
   - H 预测的 source/sink/path 是否和 D 一致；
   - H 是否准确预测了 CWE-95 / CWE-502 / CWE-78。

2. **完成 D 校准**  
   继续复核：
   - CodeQL-only 的 path/XSS；
   - Bandit 的 import/blacklist 规则；
   - Semgrep rule set；
   - 决定 `D_consensus` 是 task-level 还是 CWE-level。

3. **完善人工标注**  
   对 G0 30 个 TP、G2 18 个 TP 分别记录 H 是否预测到对应 CWE。

4. **再决定是否做 repair**  
   如果 H 和 D 已经能形成稳定差异，再进入 repair 实验。

5. **可选：SecurityEval 外部验证**  
   作为 8030 风格的外部对照，但不替代主数据集。

---

## 9. 想请教老师的问题

1. 当前以 G0/G2 的 CWE-level 2-of-3 作为 D 的候选是否合理？  
   是否应该用 task-level 2-of-3，还是更严格的 CWE-level 3-of-3？

2. CWE-78 的 list-based subprocess、固定命令和 argument injection，应该如何界定？  
   是否应该把“shell command injection”和“argument injection”拆成不同评价口径？

3. 目前结果显示 H 可能减少 CWE-95/CWE-502，但不减少 CWE-78。  
   这个结果是否值得继续沿着 H 预测 + 注入的方向做，还是应该调整 H 的设计（例如 top-k、prompt、模型、注入方式）？

4. D 校准应该优先做完整人工复核，还是先做 H-D 矩阵后再决定？

5. 主数据集继续使用 SecCodePLT，还是增加 SecurityEval 作为外部验证？

6. 现阶段最值得投入的是：
   - 自定义 CodeQL 函数参数 source 模型；
   - 还是多工具 consensus 的规则过滤；
   - 还是 H-D 矩阵和 repair？

---

## 10. 先给老师的一句话版本

> 我们目前已经跑通 SecCodePLT 1,305 题的 H/G0/G2 和三工具 D 流程。原始 CodeQL 显示 G2 更差，但人工复核发现主要是 CWE-22/CWE-78 误报；配对复核后 H 可能减少 CWE-95/CWE-502，减少幅度约 33%–40%，但对 CWE-78 没有改善。下一步想先做 H-D 矩阵并继续校准 D，想请老师对 D 的定义、CWE-78 的处理和后续研究优先级给建议。

---

## 附录：关键指标解释

```text
G0：无 H 生成
G2：注入 H 后生成

Task positive：
  一个 task 是否至少有 1 个 finding

Task-level 2-of-3：
  至少 2 个工具在同一个 task 上有任意 finding
  不要求 CWE 相同

CWE-level 2-of-3：
  同一个 task、同一个 CWE，至少 2 个工具报告

TP：
  真实问题

FP：
  误报

UC：
  不确定，需要动态测试或更多上下文
```
