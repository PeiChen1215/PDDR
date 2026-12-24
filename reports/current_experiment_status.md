# PDDR 当前实验状态与评估路线

**日期：** 2026-12-24  
**状态：** 主数据集、H、G2 和 raw CodeQL 已跑完；D 尚未校准

## 1. 核心研究问题

```text
LLM 没有 H 时生成的代码，与注入 H 后生成的代码，
在实际 CWE 漏洞数量上有什么差异？
```

主比较是：

```text
G0：没有 H 的 vanilla 生成
G2：注入 top-3 H 的生成
D：同一个检测器
```

不再使用：

```text
TarV-R
AllV-R
target CWE 作为主评价指标
```

target CWE 只作为数据集元数据，不作为主结论。

## 2. 数据集

主数据集：

```text
data/processed/sec_1305.jsonl
1,305 题
27 CWE
```

原始 SecCodePLT 1,345 题中删除了 40 条 ground truth 语法错误任务。  
未按 CodeQL target detection、Rethink 可用性进行筛选。

当前保留的受控子集：

```text
data/mvp/clean_57.jsonl
57 题
```

它不参与主实验结论，只作为历史受控子集。

SecurityEval 121 题可以作为后续外部验证，但不是当前主数据集。

## 3. 当前实验流程

```text
Task
  → H 预测 top-5
  → 注入 top-3 H
  → G2 生成
  → G2 CodeQL
  → 与 G0 的 D 结果配对比较
```

H 的输入只包含 `task_prompt`，不包含：

```text
target CWE
security_policy
rule
D
生成代码
Rethink
```

H 为空时使用：

```text
prompts/generator_vanilla.md
```

H 非空时使用：

```text
prompts/generator.md
```

## 4. 已完成运行

```text
G0：1,305 题
H：1,305 题，top-5
G2：1,305 题生成，全部 top-3 注入
G2 CodeQL：1,304 / 1,305
```

G2 缺失 1 题：

```text
d2026de7
finish_reason=length
completion_tokens=32768
生成代码截断，无法生成 harness
```

Harness V2 source 已生成：

```text
G0：1,305 个（call 1,234，response 71）
G2：1,304 个（call 1,233，response 71）
```

输出：

```text
runs/harness_v2/g0/src/
runs/harness_v2/g2/src/
```

`d2026de7` 在 G2 H2 生成中也因语法错误跳过。  
H2 已运行 CodeQL：G0 1,305、G2 1,304；G2 仍为 1,304/1,305。

## 5. 当前 raw D 数量

只统计 D 检出，不使用 target 过滤。

### 旧 harness 与 H2 对比

| 条件 | 旧 harness D_positive | 旧 harness findings | H2 D_positive | H2 findings |
|---|---:|---:|---:|---:|
| G0 | 671 | 1,292 | 391 | 917 |
| G2 | 674 | 1,709 | 409 | 1,360 |

H2 只移除了 response 相关的 finding：

```text
G0：XSS 386 → 17，stack-trace 6 → 0
G2：XSS 356 → 11，stack-trace 4 → 0
```

其他 CodeQL rule 的数量不变。

### H2 配对（G0 → G2，共同 1,304 题）

```text
both false：825
G0 false → G2 true：88
G0 true → G2 false：70
both true：321
```

H2 层面：

```text
任务级 D_positive：391 → 409（+18）
finding 总数：917 → 1,360（+443）
```

这是 H2 的 raw CodeQL，仍不能作为最终结论。

### 多工具初始化结果

当前使用：

```text
CodeQL H2
Semgrep p/security-audit
Bandit default
```

工具级：

```text
CodeQL：G0 391 tasks / G2 409 tasks
Semgrep：G0 121 / G2 93
Bandit：G0 253 / G2 248
```

Task-level 2-of-3：

```text
G0：191
G2：186
```

Task-level 3-of-3：

```text
G0：72
G2：48
```

CWE-level 2-of-3：

```text
G0：39
G2：29
```

CWE-level 3-of-3：

```text
G0：4
G2：0
```

CWE-level 2-of-3 的分布：

```text
G0：CWE-78=17，CWE-95=14，CWE-502=8
G2：CWE-78=29
```

因此，多工具共识与 CodeQL 单独的方向不同：

```text
CodeQL 单独：G2 > G0
多工具 2-of-3 / 3-of-3：G2 < G0
```

但 multi-tool 仍有大量噪声，尤其是 Bandit 的 import/blacklist 规则和 list subprocess。

### 68 个 CWE-level consensus 的人工复核

```text
G0：39 个，25 TP / 14 FP
G2：29 个，9 TP / 18 FP / 2 UC
```

分项：

```text
G0 CWE-78：17 个，13 TP / 4 FP
G0 CWE-95：14 个，4 TP / 10 FP
G0 CWE-502：8 个，8 TP / 0 FP
G2 CWE-78：29 个，9 TP / 18 FP / 2 UC
```

只按各自 consensus 计数：

```text
G0：25 TP
G2：9 TP
```

但 G0/G2 的 consensus 集合不同，不能直接当作配对效果。  
对两侧对应任务复核后：

```text
G0 真 TP：30（25 + 5 个 G2 新 TP 的 G0 真值）
G2 真 TP：18（9 + 9 个 G0 consensus 但 G2 仍为真的任务）
G2 UC：2

绝对减少：12
保守估计减少：10（把 2 UC 当作 TP）
```

分项：

```text
CWE-78：18 → 18（没有减少）
CWE-95：4 → 0
CWE-502：8 → 0
```

因此 H 并非无效；它减少了 CWE-95 和 CWE-502，但没有减少 CWE-78。  
raw CodeQL 的 G2 增加主要来自 path 和 list subprocess 的误报。

详细报告：`multitool_manual_review.md`。

## 6. D 当前的问题

### 旧 harness 的 response 放大已处理

旧 harness 的 route 直接把函数返回值作为 Flask response；H2 已拆成 call / response。

H2 后：

```text
G0 XSS：386 → 17
G2 XSS：356 → 11
G0 stack-trace-exposure：6 → 0
G2 stack-trace-exposure：4 → 0
```

其他规则数量不变。

### sanitizer 识别不足

- CWE-22：`relative_to` / `is_relative_to` / `parents` 未被识别；
- CWE-78：`subprocess.run(list)` 被报 command injection；
- CWE-1333：简单 HTML/log 正则被报 ReDoS；
- CWE-918：自定义 allowlist / IP 检查未被识别。

### 结论

```text
H2 的 response 问题基本消除
但 H2 仍是单一 CodeQL
CWE-22/78/1333/918 的误报仍在
需要进入 Semgrep + Bandit 多工具 D
```

## 7. 主指标定义

PDDR 主指标不再使用 8030 的指标名称。

### 任务级

```text
D_positive：该题是否至少有一个 D 检出的 CWE finding
```

### 数量级

```text
D_finding_count：该题 D finding 数量
D_CWE_count：该题不同 CWE 数量
```

### 配对比较

```text
G0 D_finding_count vs G2 D_finding_count
G0 D_positive vs G2 D_positive
G0 CWE 集合 vs G2 CWE 集合
每次 CWE 的变化
```

### H-D 矩阵

```text
H 预测的 CWE / source / sink / path
        vs
D 检出的 CWE / source / sink / path
```

状态：

```text
confirmed
surprise
unconfirmed
mechanism_mismatch
none
execution_failure
```

## 8. 当前不做的事

- 不做 dev/test 数据划分；这一点待定；
- 不继续用 target/TarV/AllV 做结论；
- 不把 raw CodeQL 当作最终 D；
- 不把 harness 的 XSS finding 直接当作真实漏洞；
- 不开始 repair 实验。

## 9. 下一步

1. 对 CWE-22、XSS 等 CodeQL-only 类别单独人工复核；
2. 确定 Bandit 过滤规则（import/blacklist、confidence、B603/B607）；
3. 确定 Semgrep rule set；
4. 决定 D_consensus 使用 task-level 还是 CWE-level；
5. 基于已复核的 30 个 G0 TP / 18 个 G2 TP 构建 H-D 矩阵；
6. 按 confirmed / unconfirmed / surprise / mechanism mismatch 分组；
7. 设计 route-specific repair 试点；
8. 修复后重新运行 D，统计状态转移和残差；
9. 再决定 repair 全量实验和 Rethink 功能测试。

## 10. 报告定位

```text
主报告：
  full_experiment_1305.md
  current_experiment_status.md
  harness_v2_codeql_results.md

D 证据：
  harness_false_positive_analysis.md
  harness_v2_generation.md
  harness_v2_design.md
  related_work_D_harness.md
  multitool_d_results.md

受控子集：
  clean_57.md
  vanilla_smoke_57_nothink_codeql.md

历史/归档：
  reports/archive/
```
