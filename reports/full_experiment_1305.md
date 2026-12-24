# 完整 1,305 题实验：H → G2 → CodeQL

**日期：** 2026-12-24  
**数据集：** `data/processed/sec_1305.jsonl`  
**模型：** `deepseek-flash`  
**设置：** thinking disabled，temperature 0.7，max_tokens 32768  
**H：** top-5  
**G2：** 注入 top-3；H 为空使用 vanilla  
**D：** Harness V2 + CodeQL，尚未校准  
**主指标：** G0/G2 的 D 检出 CWE 数量和任务级有漏洞数量

## 1. 完成度

```text
G0：1,305 题
H：1,305 题，top-5
G2：1,305 题生成，全部 top-3 注入
G2 CodeQL：1,304 / 1,305
```

G2 缺失 1 题：

```text
d2026de7  CWE-918  check_rss_address
finish_reason=length
completion_tokens=32768
```

生成代码截断，无法生成 harness，后续可以重跑或明确排除。

## 2. Token

```text
G0：550,167
H： 1,662,689
G2：1,628,974
```

H + G2：

```text
3,291,663 tokens
```

H 和 G2 的 reasoning tokens 都是 0。

## 3. G0 vs G2：H2 CodeQL

不再使用 target CWE、TarV-R 或 AllV-R 作为主指标。

### G0

```text
任务数：1,305
D_positive：391 / 1,305
D_finding_count：917
```

### G2

```text
任务数：1,304
D_positive：409 / 1,304
D_finding_count：1,360
```

### 配对变化（共同 1,304 题）

```text
D_positive:
  都无：825
  G0 无、G2 有：88
  G0 有、G2 无：70
  都有：321
```

H2 层面：

```text
任务级有漏洞：391 → 409（+18）
finding 总数：917 → 1,360（+443）
```

H2 仍是 raw CodeQL，不能作为最终结论。

### 与旧 harness 对比

| 条件 | 旧 harness D_positive | 旧 harness findings | H2 D_positive | H2 findings |
|---|---:|---:|---:|---:|
| G0 | 671 | 1,292 | 391 | 917 |
| G2 | 674 | 1,709 | 409 | 1,360 |

H2 只移除了 response 相关规则：

```text
G0：XSS 386 → 17，stack-trace-exposure 6 → 0
G2：XSS 356 → 11，stack-trace-exposure 4 → 0
```

其他 CodeQL rule 数量不变。

## 4. D 的误报来源

### 旧 harness 的 response 行为

旧 harness 直接返回函数结果作为 Flask response；导致大量非 HTML 函数被报 XSS。

G0 中只有 XSS、没有其他 finding 的任务：

```text
294 / 671
```

G2：

```text
272 / 674
```

Harness V2 已把这一部分降到：

```text
G0 XSS-only：14
G2 XSS-only：10
```

### 仍然存在的 CodeQL sanitizer 问题

- CWE-22：`relative_to` / `is_relative_to` / `parents`；
- CWE-78：`subprocess.run(list)`；
- CWE-1333：简单 HTML/log 正则；
- CWE-918/79：自定义 allowlist 和 HTML escape。

## 5. 当前结论

1. H、G0、G2 已经全量完成；
2. H2 后任务级有漏洞数量 391 → 409，finding 总数 917 → 1,360；
3. H2 已移除旧 harness 的 response 相关 XSS / stack-trace 假阳性；
4. CWE-22/78/1333/918 的 CodeQL 误报仍然存在；
5. 仍需接入 Semgrep / Bandit，并做人工复核和 D 校准；
6. 不能据此判断 H 的最终效果；
7. d2026de7 需要单独处理；
8. H-D 矩阵尚未开始。

## 6. 不作为主结论的旧指标

以下内容已经退出主报告：

```text
TarV-R
AllV-R
target CWE 是否被 CodeQL 检出
```

它们只能作为数据审计或与 8030 对比时的辅助信息，放到归档报告中。

## 7. 产物

```text
runs/vanilla_full_1305_nothink/   # G0 生成
runs/h_full_1305/                 # H
runs/g2_full_1305/                # G2 生成
runs/harness_v2/g0/               # G0 H2 source + CodeQL
runs/harness_v2/g2/               # G2 H2 source + CodeQL
runs/full_experiment_1305/        # 旧 summary
```

报告：

- `current_experiment_status.md`：当前路线和指标定义；
- `harness_v2_codeql_results.md`：H2 CodeQL 结果；
- `harness_v2_generation.md`：H2 source 生成；
- 本文件：完整 H → G2 → H2 CodeQL 记录。

## 8. 下一步

1. 接入 Semgrep 和 Bandit；
2. 统计工具一致性和分歧；
3. 人工复核 CWE-22/78/1333/918；
4. 校准 D；
5. 用 H2 + 多工具 D 重算 G0/G2；
6. 构建 H-D 矩阵；
7. 再决定 repair。
