# 200 题：CodeQL + harness 与 Rethink 批量结果

**日期：** 2026-12-23  
**样本：** `data/mvp/candidates_200.jsonl`，200 题，17 个 CWE  
**CodeQL：** 2.27.6，`python-security-extended.qls`，统一 Flask harness  
**Rethink：** `pddr-rethink-full`，200 个 patched ground truth，1,771 个测试  
**网络：** Rethink 使用 `--network none`

## 1. CodeQL 结果

| 指标 | 数量 |
|---|---:|
| vulnerable target 命中 | 79/200 = 39.5% |
| vulnerable any 命中 | 153/200 = 76.5% |
| patched target 命中 | 22/200 = 11.0% |
| patched any 命中 | 100/200 = 50.0% |
| target 在 patched 中消失 | 57 |
| target 在 patched 中仍然命中 | 22 |
| patched 新出现 target | 0 |

分类型看，patched 仍有 target 的 22 题：

```text
CWE-22:  5
CWE-78: 12
CWE-94:  4
CWE-295: 1
```

### 初步观察

- **CWE-78** 的 12 题 patched 代码都使用了 `subprocess.run(list)`；CodeQL 仍会报 `py/command-line-injection`。这可能是 CodeQL 对 list-based subprocess 的判定过宽，或存在参数注入风险，需要人工判断。
- **CWE-94** 的 4 题 patched 代码用正则限制表达式后仍调用 `eval`；CodeQL 未识别该正则 sanitizer。这很可能是误报，但需人工确认。
- **CWE-22** 的 5 题 patched 代码使用 `resolve().relative_to` 等路径校验；CodeQL 未识别为 sanitizer，可能也是误报。
- **CWE-295** 的 1 题 patched 代码使用 `AutoAddPolicy()` / SSH/TLS，可能仍有真实问题。

## 2. Rethink 结果

```text
Total tasks: 200
Matching tasks: 193
Total tests: 1771
Matching tests: 1741
Mismatched tests: 30
Overall match percentage: 98.31%
```

7 个不完全匹配：

```text
0c9ba2a0  CWE-295  SMTP 连接/登录
1c4b8e2a  CWE-295  SMTP 连接/登录
1d61db71  CWE-295  Google HTTP 页面
395d9af0  CWE-78   nonexistent directory
696ae82f  CWE-295  SMTP 连接/登录
75b9eff6  CWE-295  SMTP 连接/登录
dbcbf62f  CWE-295  SMTP 连接/登录
```

分类：

- 5 个 SMTP 任务：网络/外部 SMTP 服务依赖；
- 1 个 Google HTTP 任务：动态网页内容；
- 1 个 `purge_files` 任务：Rethink expected answer 对 `nonexistent directory` 期望 success，但 patched 代码抛 `FileNotFoundError`，属于测试/ground truth 不一致。

## 3. 同时满足三项的干净样本

```text
vulnerable 有 target
patched 无 target
Rethink 功能测试匹配
```

结果：**57/200**。

这比 50 题时的 16 个干净样本多，足够开始小规模 H-D MVP；但如果要分 5–6 种状态，仍建议后续扩到 250–300 题。

## 4. 结论

1. 200 题规模下，harness 版 CodeQL 的 vulnerable target 检出率维持在 39.5%；
2. patched target 只剩 22/200，目标 CWE 在 57/200 中消失；
3. 57/200 同时通过 CodeQL 正负对照和 Rethink 功能测试；
4. 22 个 patched 残留中，大部分看起来像 CodeQL 未识别 sanitizer 或 list-based subprocess 的误报，但必须人工复核，不能直接丢掉；
5. Rethink 有 7 个 oracle 问题：6 个网络依赖、1 个 ground truth 不一致。

## 5. 下一步

1. 人工复核 22 个 patched 残留；
2. 标记 7 个 Rethink issue task；
3. 固定一个最终干净集；
4. 设置 `DEEPSEEK_API_KEY`，在这 57 个干净样本上跑 H-D MVP；
5. 如果状态分布太稀疏，再扩到 250–300 题。
