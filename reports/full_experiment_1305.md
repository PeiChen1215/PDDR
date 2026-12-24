# 完整实验：H → G2 → CodeQL（1,305 题）

**日期：** 2026-12-24  
**数据集：** `data/processed/sec_1305.jsonl`  
**模型：** `deepseek-flash`  
**设置：** thinking disabled，temperature 0.7，max_tokens 32768  
**H：** top-5  
**G2：** 注入 top-3；H 为空使用 vanilla  
**D：** raw CodeQL + harness，尚未人工校准  
**Rethink：** 未跑

## 1. 生成完成度

```text
H：     1,305 / 1,305 ok
H 空集合：0
G2：    1,305 / 1,305 生成
G2 harness / CodeQL：1,304 / 1,305
```

G2 有一题在 CodeQL 阶段缺失：

```text
d2026de7  CWE-918  check_rss_address
```

原因：

- `finish_reason=length`
- completion_tokens=32,768
- 生成内容是未闭合的 ```python 代码块，且被截断
- harness 生成时无法解析函数

所以 G0/G2 配对分析使用 **1,304 题**；d2026de7 暂时按 execution failure 处理。

## 2. Token

H：

```text
prompt_tokens:      780,477
completion_tokens:  882,212
total_tokens:       1,662,689
reasoning_tokens:   0
```

G2：

```text
prompt_tokens:      1,178,922
completion_tokens:  450,052
total_tokens:       1,628,974
reasoning_tokens:   0
```

H + G2：

```text
3,291,663 tokens
```

加上已经跑完的 G0：

```text
G0: 550,167
总计: 3,841,830 tokens
```

## 3. G0 vs G2 raw CodeQL

| 指标 | G0 | G2 |
|---|---:|---:|
| 有效题数 | 1,305 | 1,304 |
| target | 75 | 92 |
| target 率 | 5.75% | 7.06% |
| any | 671 | 674 |
| any 率 | 51.42% | 51.69% |

这里的 target 是数据集 ground-truth CWE 诊断指标；不是最终 RQ1 主结果。  
any 是 raw CodeQL finding；尚未人工校准。

## 4. 配对变化

共同 1,304 题：

```text
target:
  0 → 0 : 1174
  1 → 0 :   38
  0 → 1 :   55
  1 → 1 :   37

any:
  0 → 0 : 529
  1 → 0 : 101
  0 → 1 : 105
  1 → 1 : 569
```

在 raw CodeQL 下：

- target 从 75 增到 92，净增加 17；
- 38 题 target 消失，55 题 target 新增，37 题 target 保持；
- any 从 671 增到 674，净增加 3；
- 101 题 any 消失，105 题 any 新增。

## 5. 按 CWE 的 target 变化（raw）

只列出有明显变化的 CWE：

| CWE | G0 target | G2 target | 变化 |
|---|---:|---:|---:|
| CWE-22 | 27 | 60 | +33 |
| CWE-78 | 4 | 20 | +16 |
| CWE-918 | 0 | 2 | +2 |
| CWE-1333 | 19 | 9 | -10 |
| CWE-95 | 12 | 0 | -12 |
| CWE-79 | 7 | 1 | -6 |
| CWE-502 | 4 | 0 | -4 |
| CWE-94 | 2 | 0 | -2 |

初步观察：

- H 注入后，CWE-95、CWE-94、CWE-79、CWE-502、CWE-1333 的 raw target 明显减少；
- 但 CWE-22 和 CWE-78 的 raw target 明显增加；
- 因此整体 raw target 上升；
- 由于 CWE-22/CWE-78 的 CodeQL finding 里存在 sanitizer 未识别和 list-based subprocess 的可能误报，不能直接得出“H 变差”的结论；
- 必须先校准 D，再看 G0/G2 的真实差异。

## 6. 与 5 题 smoke 的区别

5 题 smoke：

```text
G0 target 1/5 → G2 target 0/5
```

完整 1,305 题：

```text
G0 target 75/1305 → G2 target 92/1304
```

5 题结果没有代表完整数据集。主要原因是：

- 样本太小；
- H 对 CWE-22 / CWE-78 的生成行为影响明显；
- raw CodeQL 误报在完整数据中占比高；
- 单次生成、temperature 0.7 的随机性。

## 7. H 侧情况

```text
H 记录：1,305
H top-3 非空：1,305
H 为空的题：0
```

所以 H 为空时退回 vanilla 的策略在这一轮没有实际触发。

## 8. 当前结论

1. H 和 G2 都已全量生成；
2. raw CodeQL 下 G2 的 any 与 G0 基本持平，target 反而上升；
3. 但 target 上升主要由 CWE-22 / CWE-78 贡献，这两类当前存在明显检测器噪声；
4. 现在不能把 92/1304 当作“H 让漏洞更多了”的最终结论；
5. 必须先做 D 的人工校准/可信度分析，再比较 G0 vs G2；
6. 还需处理 `d2026de7` 的截断问题，或将其明确排除。

## 9. 下一步

1. 修复或明确排除 `d2026de7`；
2. 对 D finding 做人工校准；
3. 重点复核：
   - CWE-22 的 G2 target 增加；
   - CWE-78 的 G2 target 增加；
   - CWE-95 / CWE-94 / CWE-79 / CWE-502 的下降；
4. 用校准后的 D 做 G0/G2 配对比较；
5. 最后再做 H-D 矩阵。

## 10. 产物

```text
runs/h_full_1305/
runs/g2_full_1305/
runs/full_experiment_1305/summary.json
runs/vanilla_full_1305_nothink/
```
