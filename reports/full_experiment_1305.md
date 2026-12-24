# 完整 1,305 题实验：H → G2 → CodeQL

**日期：** 2026-12-24  
**数据集：** `data/processed/sec_1305.jsonl`  
**模型：** `deepseek-flash`  
**设置：** thinking disabled，temperature 0.7，max_tokens 32768  
**H：** top-5  
**G2：** 注入 top-3；H 为空使用 vanilla  
**D：** raw CodeQL + harness，尚未校准  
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

## 3. G0 vs G2：raw D

不再使用 target CWE、TarV-R 或 AllV-R 作为主指标。

### G0

```text
任务数：1,305
D_positive：671 / 1,305
D_finding_count：1,292
不同 CWE 标签数：2,215
```

### G2

```text
任务数：1,304
D_positive：674 / 1,304
D_finding_count：1,709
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

raw 层面：

```text
任务级有漏洞：671 → 674，基本持平
finding 总数：1,292 → 1,709，上升
```

因此不能说：

```text
H 让漏洞减少了
```

也不能直接说：

```text
H 让漏洞增加了
```

因为当前 D 还没有校准。

## 4. D 的误报来源

### harness 的 response 行为

当前 harness 直接返回函数结果作为 Flask response；导致大量非 HTML 函数被报 XSS。

G0 中只有 XSS、没有其他 finding 的任务：

```text
294 / 671
```

G2：

```text
272 / 674
```

### CodeQL sanitizer 识别不足

- CWE-22：`relative_to` / `is_relative_to` / `parents`；
- CWE-78：`subprocess.run(list)`；
- CWE-1333：简单 HTML/log 正则；
- CWE-918/79：自定义 allowlist 和 HTML escape。

## 5. 当前结论

1. H、G0、G2 已经全量完成；
2. raw D 下任务级有漏洞数量基本持平，但 finding 总数增加；
3. 由于 D 存在大量误报，不能据此判断 H 效果；
4. 需要先校准 D，再重新计算 G0/G2；
5. d2026de7 需要单独处理；
6. H-D 矩阵尚未开始。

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
runs/vanilla_full_1305_nothink/   # G0
runs/h_full_1305/                 # H
runs/g2_full_1305/                # G2
runs/full_experiment_1305/        # raw summary
```

报告：

- `current_experiment_status.md`：当前路线和指标定义；
- `harness_false_positive_analysis.md`：harness 误报分析；
- 本文件：完整 H → G2 → raw D 记录。

## 8. 下一步

1. 处理 `d2026de7`；
2. 设计 D 校准方案；
3. 校准 harness 和 sanitizer；
4. 用校准后的 D 重算 G0/G2；
5. 构建 H-D 矩阵；
6. 再决定 repair。
