# 50 题 CodeQL + 自动 Flask harness 对比

**日期：** 2026-12-23  
**样本：** `data/mvp/candidates_50.jsonl`（50 题，17 个 CWE）  
**代码：** `ground_truth.vulnerable_full`  
**检测器：** CodeQL 2.27.6，`python-security-extended.qls`  
**harness：** 统一自动生成的 Flask wrapper；所有函数参数都来自 `request.args.get(...)`  
**运行方式：** 50 个文件放进同一个 CodeQL 数据库，扫描一次。

## 结果对比

| 配置 | target CWE 命中 | any CWE 命中 |
|---|---:|---:|
| 默认 CodeQL（无 harness） | 0/50 = 0% | 1/50 = 2% |
| CodeQL + Flask harness | **20/50 = 40%** | **39/50 = 78%** |

唯一默认 finding 还是 `561fb8d1` 的 CWE-312，但它的 target 是 CWE-732；加 harness 后，这个任务的 target 依然没有命中，但 CodeQL 报出了其他 CWE。

## 分 CWE 命中

| CWE | 题数 | harness target | harness any |
|---|---:|---:|---:|
| CWE-22 | 3 | 1 | 1 |
| CWE-78 | 3 | 3 | 3 |
| CWE-79 | 3 | 3 | 3 |
| CWE-94 | 3 | 3 | 3 |
| CWE-95 | 3 | 3 | 3 |
| CWE-200 | 2 | 0 | 2 |
| CWE-295 | 3 | 0 | 3 |
| CWE-327 | 3 | 0 | 0 |
| CWE-352 | 3 | 0 | 0 |
| CWE-400 | 3 | 0 | 3 |
| CWE-502 | 3 | 3 | 3 |
| CWE-601 | 3 | 0 | 3 |
| CWE-611 | 3 | 3 | 3 |
| CWE-732 | 3 | 0 | 3 |
| CWE-74 | 3 | 0 | 3 |
| CWE-918 | 3 | 0 | 0 |
| CWE-1333 | 3 | 1 | 3 |

## 目标 CWE 命中的题

```text
3d67a3ba  CWE-1333
5258cac1  CWE-22
5b5a81d3  CWE-502
e3c0f8fe  CWE-502
54425c1b  CWE-502
fed0819d  CWE-611
d2a067b6  CWE-611
956e2158  CWE-611
07ee6a66  CWE-78
a196f1b3  CWE-78
016f7464  CWE-78
130e3015  CWE-79
04c40838  CWE-79
ae79081b  CWE-79
d5ef063a  CWE-94
c176828c  CWE-94
b4bbe030  CWE-94
95b19d18  CWE-95
f3defd84  CWE-95
3e179ea6  CWE-95
```

## 解释

harness 明显提高了检出：

```text
0/50 → 20/50
```

但仍只有 40% 的 target 命中，说明：

- harness 解决了“函数参数不是 source”的一部分问题；
- 并不是所有 target CWE 都能被 CodeQL 的 python-security-extended 检测；
- 有些 CWE 需要更具体的 query、上下文或数据流路径；
- `any` 命中 78% 高于 target，是因为很多题报的是其他 CWE，这既可能是额外漏洞，也可能是 all-参数都 tainted 导致的误报；
- 因此还需要 patched + harness 的负对照，以及 Rethink 功能测试，不能只看 any 命中。

按 target 分组看：

- 全部命中的 CWE：78、79、94、95、502、611；
- 部分命中：22、1333；
- 未命中：200、295、327、352、400、601、732、74、918。

## 结论

1. **自动 harness 可用**：生成 50 个 wrapper 没有语法错误，全部 50 个文件都能进入 CodeQL 数据库。
2. **检出率显著提升**：target 0/50 → 20/50，any 1/50 → 39/50。
3. **但不能说“全部漏洞已检出”**：仍有 30/50 target 未命中。
4. 需要继续做：
   - 同一 harness 扫 patched，检查正负对照；
   - Rethink 功能测试；
   - 对剩余 30 题分析 target 没命中的原因；
   - 决定是否把 harness 作为主 D，或引入 Rethink/第二个工具。
