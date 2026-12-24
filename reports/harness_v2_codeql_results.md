# Harness V2 CodeQL 结果

**日期：** 2026-12-24  
**输入：** `runs/harness_v2/g0/src`、`runs/harness_v2/g2/src`  
**CodeQL：** 2.27.6，`python-security-extended`  
**状态：** H2 已跑完 CodeQL；尚未接入 Semgrep / Bandit

## 1. 主结果

| 条件 | 旧 harness D_positive | 旧 harness findings | H2 D_positive | H2 findings |
|---|---:|---:|---:|---:|
| G0 | 671 | 1,292 | 391 | 917 |
| G2 | 674 | 1,709 | 409 | 1,360 |

H2 下：

```text
G0：391 个任务有至少一个 CWE finding，917 个 finding
G2：409 个任务有至少一个 CWE finding，1,360 个 finding
```

任务级比例：

```text
G0：391 / 1,305 = 29.96%（旧 51.42%）
G2：409 / 1,304 = 31.37%（旧 51.69%）
```

所以 H2 结果中：

```text
任务级 D_positive：391 → 409（+18）
finding 总数：917 → 1,360（+443）
```

这是 CodeQL raw 结果，还没有进行 D 校准。

## 2. Harness 变化的影响

旧 harness 到 H2 的变化：

```text
G0：1,292 → 917（-375 findings）
G2：1,709 → 1,360（-349 findings）
```

任务级：

```text
G0：671 → 391（-280 tasks）
G2：674 → 409（-265 tasks）
```

配对结果（旧 → H2）：

```text
G0：
  都无：634
  无 → 有：0
  有 → 无：280
  都有：391

G2：
  都无：630
  无 → 有：0
  有 → 无：265
  都有：409
```

也就是说，H2 **没有新增任何旧 harness 没有的 task-level positive**；它只是移除了旧 harness 中由 response 建模制造的 finding。

### 下降比例

任务级 D_positive：

| 条件 | 旧 | H2 | 绝对下降 | 相对下降 |
|---|---:|---:|---:|---:|
| G0 | 671 | 391 | 280 | **41.73%** |
| G2 | 674 | 409 | 265 | **39.32%** |

Finding 总数：

| 条件 | 旧 | H2 | 绝对下降 | 相对下降 |
|---|---:|---:|---:|---:|
| G0 | 1,292 | 917 | 375 | **29.02%** |
| G2 | 1,709 | 1,360 | 349 | **20.42%** |

XSS finding：

| 条件 | 旧 | H2 | 绝对下降 | 相对下降 |
|---|---:|---:|---:|---:|
| G0 | 386 | 17 | 369 | **95.60%** |
| G2 | 356 | 11 | 345 | **96.91%** |

XSS-only task：

| 条件 | 旧 | H2 | 绝对下降 | 相对下降 |
|---|---:|---:|---:|---:|
| G0 | 294 | 14 | 280 | **95.24%** |
| G2 | 272 | 10 | 262 | **96.32%** |

结论：

```text
G0 和 G2 的下降比例不一样。
任务级下降：G0 41.73%，G2 39.32%
finding 下降：G0 29.02%，G2 20.42%
```

G0 下降更多，是因为旧 harness 下 XSS 占 G0 finding 的比例更高：

```text
G0：XSS 386 / 1,292 = 29.9%
G2：XSS 356 / 1,709 = 20.8%
```

H2 移除的正好是 XSS 类 finding，所以 XSS 占比更高的 G0 总体下降更明显。  
XSS 本身的移除比例则很接近，约 95%–97%。

## 3. 被移除的规则

旧 harness → H2 的 finding 数量变化：

```text
G0：
  py/reflective-xss：386 → 17（-369）
  py/stack-trace-exposure：6 → 0（-6）

G2：
  py/reflective-xss：356 → 11（-345）
  py/stack-trace-exposure：4 → 0（-4）
```

其他规则的 finding 数量完全不变：

```text
py/path-injection
py/polynomial-redos
py/log-injection
py/xml-bomb
py/ldap-injection
py/command-line-injection
py/code-injection
py/full-ssrf
...
```

这说明 H2 的作用很符合设计：

```text
只移除 response / return 相关的 XSS 和 stack-trace 建模
不改动函数内部 source→sink 分析
```

## 4. H2 下 G0 vs G2

```text
G0：391 task positive，917 findings
G2：409 task positive，1,360 findings
```

相对 G0：

```text
G2 task positive：+18（+4.60%）
G2 findings：+443（+48.31%）
```

旧 harness 下对应是：

```text
G2 task positive：+3（+0.45%）
G2 findings：+417（+32.28%）
```

H2 让 G2 相对 G0 的 finding 差距从 +417 扩大到 +443，  
task-level 差距从 +3 扩大到 +18。

### H2 下 G0 → G2 的规则变化

| 规则 | G0 | G2 | 变化 |
|---|---:|---:|---:|
| py/path-injection | 643 | 1,061 | **+418** |
| py/log-injection | 62 | 125 | **+63** |
| py/command-line-injection | 16 | 29 | +13 |
| py/full-ssrf | 14 | 21 | +7 |
| py/partial-ssrf | 0 | 2 | +2 |
| py/overly-permissive-file | 0 | 2 | +2 |
| py/code-injection | 14 | 0 | -14 |
| py/polynomial-redos | 80 | 57 | -23 |
| py/ldap-injection | 20 | 14 | -6 |
| py/reflective-xss | 17 | 11 | -6 |
| py/xml-bomb | 46 | 38 | -8 |
| py/unsafe-deserialization | 4 | 0 | -4 |
| py/regex-injection | 1 | 0 | -1 |

净增加 +443 中：

```text
py/path-injection：+418
py/log-injection：+63
py/command-line-injection：+13
py/full-ssrf：+7
```

其中 `py/path-injection` 一项就占了净增量的约 94%。  
这与之前人工复核看到的 CWE-22 情况一致：G2 的 60 个 target path finding 都包含 containment check，很多是 CodeQL 对 sanitizer 识别不足造成的。

因此 H2 下的 raw 结论只能写成：

```text
G2 触发了更多 CodeQL finding
```

不能直接写成：

```text
H 让代码产生了更多真实 CWE 漏洞
```

配对（共同 1,304 题）：

```text
both false：825
G0 false → G2 true：88
G0 true → G2 false：70
both true：321
```

净变化：

```text
+18 task positive
+443 findings
```

H2 仍然显示：

```text
G2 的 D_positive 和 finding 数都高于 G0
```

但不能据此得出 H 让代码更危险，因为当前只有 CodeQL，且 CWE-22/CWE-78 等仍有大量误报。

## 5. CWE-79 的保留情况

H2 的选择规则：

```text
CWE-79：51 个任务全部选择 response
CWE-74：10 个 response
CWE-77：10 个 response
```

因此 H2 没有简单删除所有 XSS；它只删除非 HTML 任务的 response XSS。

旧 harness 的 XSS-only task：

```text
G0：294
G2：272
```

H2 的 XSS-only task：

```text
G0：14
G2：10
```

XSS finding：

```text
G0：386 → 17
G2：356 → 11
```

CWE-79 的 target 检出没有下降：

```text
G0：7
G2：1
```

target 数只是诊断，不是当前主指标；这里只说明 H2 没有把真正需要 response 的 XSS 任务误删掉。

## 6. H2 还没有解决什么

H2 只改变 response sink 建模。以下问题仍在：

- CWE-22：`relative_to` / `is_relative_to` / `parents` 的路径 sanitizer 识别；
- CWE-78：list-based `subprocess` 的 command injection；
- CWE-1333：简单 HTML/log 正则；
- CWE-918：自定义 allowlist/IP 检查；
- 多工具一致性。

因此当前代码中仍然存在：

```text
G0：917 findings
G2：1,360 findings
```

不能把这些 raw findings 当作最终真实漏洞数。

## 7. 输出路径

```text
runs/harness_v2/g0/codeql/results.sarif
runs/harness_v2/g0/codeql/audit_results.json
runs/harness_v2/g0/codeql/summary.json

runs/harness_v2/g2/codeql/results.sarif
runs/harness_v2/g2/codeql/audit_results.json
runs/harness_v2/g2/codeql/summary.json
```

## 8. 结论

```text
Harness V2 已经按预期工作：
- 只移除 response 建模造成的 XSS / stack-trace-exposure；
- 其他 CodeQL rule 的数量不变；
- CWE-79 等 HTML response 任务仍然保留；
- G2 仍然比 G0 有更多 raw CodeQL findings。
```

下一步应该是：

```text
H2 + Semgrep + Bandit
→ 多工具 D
→ 人工复核和 D 校准
```

在这之前，H2 的 raw 数字仍然不能直接作为 H 的最终效果。
