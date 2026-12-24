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
H2 尚未运行 CodeQL。

## 5. 当前 raw D 数量

只统计 D 检出，不使用 target 过滤。

### G0

```text
任务数：1,305
至少 1 个 CWE finding 的任务：671
finding 总数：1,292
不同 CWE 标签数：2,215
```

### G2

```text
任务数：1,304
至少 1 个 CWE finding 的任务：674
finding 总数：1,709
不同 CWE 标签数：2,403
```

### 配对变化（共同 1,304 题）

```text
D_positive:
  都无：529
  都有：569
  G0 有、G2 无：101
  G0 无、G2 有：105
```

因此 raw 层面：

```text
任务级有漏洞：671 → 674，基本持平
finding 总数：1,292 → 1,709，上升
```

但这是 raw CodeQL，不能作为最终结论。

## 6. D 当前的问题

### harness 放大 XSS

当前 harness 的 route 直接把函数返回值作为 Flask response：

```python
return target_function(
    request.args.get("param1"),
    ...
)
```

G0 中 671 个有 any finding 的任务里，294 个只有 XSS finding；G2 是 272 / 674。

### sanitizer 识别不足

- CWE-22：`relative_to` / `is_relative_to` / `parents` 未被识别；
- CWE-78：`subprocess.run(list)` 被报 command injection；
- CWE-1333：简单 HTML/log 正则被报 ReDoS；
- CWE-918：自定义 allowlist / IP 检查未被识别。

### 结论

```text
D_raw 还不能作为最终 D
需要先校准 harness 和规则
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

1. 用 G0/G2 的 Harness V2 source 跑 CodeQL；
2. 统计 H2 的 XSS-only 数量并与旧 harness 对比；
3. 设计 D 校准方案；
4. 校准剩余规则并接入 Semgrep / Bandit；
5. 用校准后的 D 重算 G0 / G2；
6. 构建 H-D 矩阵；
7. 再决定 repair 实验。

## 10. 报告定位

```text
主报告：
  full_experiment_1305.md
  current_experiment_status.md
  harness_false_positive_analysis.md

受控子集：
  clean_57.md
  vanilla_smoke_57_nothink_codeql.md

历史/归档：
  reports/archive/
```
