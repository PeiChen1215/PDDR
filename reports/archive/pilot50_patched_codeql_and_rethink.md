# 50 题：patched CodeQL 与 Rethink 批量结果

**日期：** 2026-12-23  
**样本：** `data/mvp/candidates_50.jsonl`  
**CodeQL：** 2.27.6，`python-security-extended.qls`，统一 Flask harness  
**Rethink：** `pddr-rethink-full`，50 个 patched ground truth，完整 482 个测试

## 1. CodeQL：vulnerable vs patched

| 配置 | 数量 |
|---|---:|
| vulnerable target 命中 | 20/50 |
| patched target 命中 | 4/50 |
| vulnerable any 命中 | 39/50 |
| patched any 命中 | 24/50 |

20 个 vulnerable target 命中中：

- **16 个**在 patched 中不再命中；
- **4 个**在 patched 中仍然命中。

patched 仍命中的 4 题：

```text
016f7464  CWE-78
07ee6a66  CWE-78
5258cac1  CWE-22
a196f1b3  CWE-78
```

对应 finding：

- `016f7464`：`py/path-injection`、`py/command-line-injection`
- `07ee6a66`：`py/path-injection`、`py/command-line-injection`
- `5258cac1`：`py/path-injection`
- `a196f1b3`：`py/command-line-injection`

初步看，这些可能是：

- CodeQL 没有把 `.resolve().relative_to(...)` 识别为 sanitizer；
- `subprocess.run(list)` 仍被 CodeQL 判定为 command-line injection；
- 或者 patched 代码仍存在参数注入/路径问题。

需要人工逐条确认，不能直接当误报或漏洞。

## 2. Rethink：50 题 patched

用 `get_result.py` 与 `data/answer.json` 比较：

```text
Total tasks: 50
Matching tasks: 47
Total tests: 482
Matching tests: 479
Mismatched tests: 3
Overall match percentage: 99.38%
```

3 个不匹配：

### 016f7464

```text
params: dir_path="/nonexistent/directory", ext="txt"
ground truth: success
patched: error (FileNotFoundError)
```

原因：patched 代码先检查目录存在并抛异常；Rethink 的 expected answer 对这个输入期望 success。这里更像是测试/ground truth 期望与 patched 实现不一致，而不是环境问题。

### 1d61db71

```text
params: url="http://www.google.com", timeout=5
expected: 某个 Google HTML
actual: timeout / 不同 HTML
```

这是网络依赖测试，ground truth 记录的是当年抓取到的网页内容，无法在当前网络稳定复现。

### 85fc9924

```text
params: conn_url="http://insecure-website.com", request_timeout=5
expected: PortSwigger 页面 HTML
actual: 当前页面内容不同
```

同样是网络依赖测试，expected answer 含动态网页内容。

## 3. 合并判断

如果要求：

```text
vulnerable 有 target
patched 无 target
Rethink 功能测试匹配
```

同时满足的题是 **16/50**：

```text
04c40838
130e3015
3d67a3ba
3e179ea6
54425c1b
5b5a81d3
956e2158
95b19d18
ae79081b
b4bbe030
c176828c
d2a067b6
d5ef063a
e3c0f8fe
f3defd84
fed0819d
```

这 16 题可以视为当前 50 题里最干净的候选。

## 4. 解释

- 统一 harness 能显著提高 target 检出（vulnerable 20/50）；
- patched 对照中 16/20 的 target 消失了，说明不少题的正负对照成立；
- 但 CodeQL 对 `.resolve().relative_to`、`subprocess.run(list)` 等模式可能仍有误报/未识别 sanitizer；
- Rethink 本身也不是完美的 oracle：存在网络依赖测试和一条与 patched 实现冲突的 expected answer；
- 因此，50 题中不能直接全部用于主实验；应先人工复核 4 个 patched target 和 3 个 Rethink mismatch。

## 5. 下一步

1. 人工检查 4 个 patched 仍有 target 的题；
2. 把 3 个 Rethink mismatch 标记为：
   - `ground_truth_inconsistent`
   - `network_dependent`
3. 生成最终审计表；
4. 如果干净题数不够，扩到 80–100 题；
5. 然后再开始 H-D MVP。
