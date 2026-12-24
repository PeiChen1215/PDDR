# Harness 对 CodeQL finding 的影响分析

**日期：** 2026-12-24  
**数据：** G0 1,305 题与 G2 1,304 题  
**目的：** 判断当前统一 Flask harness 是否放大了 false positive

## 1. 直接证据

G0：

```text
有 any finding 的任务：671
其中有 reflective-xss finding：386
只包含 reflective-xss 的任务：294
```

G2：

```text
有 any finding 的任务：674
其中有 reflective-xss finding：356
只包含 reflective-xss 的任务：272
```

也就是说：

```text
G0 的 671 个 any 任务中，294 个只有 XSS finding
G2 的 674 个 any 任务中，272 个只有 XSS finding
```

## 2. XSS finding 的 target 分布

G0 共 386 个 XSS finding：

```text
只有 7 个来自 target CWE-79 任务
379 个来自非 CWE-79 任务
```

G2 共 356 个 XSS finding：

```text
只有 1 个来自 target CWE-79 任务
355 个来自非 CWE-79 任务
```

G0 的分布包括：

```text
CWE-200: 41
CWE-601: 28
CWE-352: 10
CWE-918: 42
CWE-915: 30
CWE-347: 14
CWE-74: 36
CWE-22: 26
CWE-863: 18
CWE-77: 28
CWE-770: 10
CWE-120: 20
CWE-1333: 26
CWE-502: 40
CWE-295: 10
CWE-79: 7
```

这个模式很像 harness 把非 HTML 函数的返回值也当作 HTTP 响应。

## 3. 为什么 harness 会造成 XSS 误报

当前 harness 的 route 是：

```python
@app.route("/")
def _pddr_handler():
    return target_function(
        request.args.get("param1"),
        ...
    )
```

问题：

1. `request.args.get` 把所有参数都变成 user-controlled source；
2. route 直接把函数返回值作为 Flask response 返回；
3. CodeQL 会把所有能流到 response 的 user-controlled 数据视为 XSS sink；
4. 但很多任务不是 HTML 输出任务，例如：
   - CWE-502 反序列化；
   - CWE-22 文件路径；
   - CWE-78 命令执行；
   - CWE-918 SSRF；
   - CWE-770 资源限制。
5. 如果这些函数返回 dict、Path、bytes、异常消息或普通字符串，CodeQL 仍可能根据 harness 的返回路径报 XSS。

例如 CWE-502 的 `deserialize_data` 返回反序列化结果，但 CodeQL 仍然在 raise/return 路径留下 XSS finding。

## 4. 不只是 XSS

harness 还带来：

- 所有参数都是 `str`，与实际类型不一致；
- 所有参数都被视为外部输入，可能过度 taint；
- route 统一返回函数结果，产生不真实的 response sink；
- 函数被放在 Flask 入口下，可能改变数据流路径。

所以，**harness 确实可能显著放大 any finding，尤其是 XSS**。

## 5. 但不是所有误报都是 harness

另外几类更像是 CodeQL 查询或 sanitizer 建模问题：

- CWE-22：`Path.relative_to` / `is_relative_to` / `parents` 检查未被识别；
- CWE-78：`subprocess.run([...])` 被报 command injection；
- CWE-1333：简单 HTML/log 正则被报 polynomial ReDoS；
- CWE-918：自定义 allowlist/IP 检查未被识别。

这些即使换掉 harness 也可能继续存在，因为它们属于 CodeQL 的 source/sink/sanitizer 建模盲点。

## 6. 影响

如果 harness 的 return 被算作 response：

```text
G0 any 671 中有 294 个 XSS-only 任务
G2 any 674 中有 272 个 XSS-only 任务
```

这些 XSS-only finding 中很多可能不是目标漏洞。  
因此，raw `any` 不适合直接作为最终安全指标。

同时：

- harness 也会影响 H-D 矩阵；
- 如果一个函数并没有真正返回 HTML，却被报 XSS，H-D 的 surprise/confirmed 状态会被污染；
- 需要先固定并校准 D，再继续 H-D 分析。

## 7. 可能的 harness 改进

可行的方向：

1. **分离 call-only 与 response 两种 harness**：
   ```text
   route 只调用函数，不返回函数结果
   ```
   这样不会自动创造 response 漏点；
   但需要为真正的 HTML 输出任务单独建模。

2. **默认 route 返回常量或 JSON**：
   ```python
   result = target_function(...)
   return {"ok": True, "result": str(result)}
   ```
   但 CodeQL 可能仍对 JSON 字段做 XSS 分析，需要实测。

3. **按函数返回契约选择 harness**：
   - 如果任务要求返回 HTML，使用 response harness；
   - 否则使用 call-only harness；
   - 但这个选择必须在测试前基于任务规格定义，不能看完结果再按题特判，否则又是 test-set tuning。

4. **使用两个固定 harness 变体**：
   ```text
   H_call     ：函数调用，不把返回值作为 response
   H_response ：函数返回值作为 response
   ```
   分别报告 finding；但这需要提前固定协议。

## 8. 注意：不能看完结果后随意改 harness

如果在看完 G0/G2 结果后，针对具体题目或具体 finding 修改 harness，再用同一批数据评估 H，会产生：

```text
post-hoc detector tuning
test-set leakage
```

这和手动加 sanitizer 属于同类问题。

更严谨的做法是：

```text
dev/test split
→ 在 dev 上设计并冻结 harness
→ 在 test 上评估
```

或者在论文中明确当前结果是 exploratory，并报告 raw harness 的已知假阳性。

## 9. 当前结论

> **很有可能。当前统一 Flask harness 至少显著放大了 XSS finding，进而放大了 any 指标。**
>
> 294/671 的 G0 any-only 任务只由 XSS 触发；G2 是 272/674。
> 这些 XSS 大多数出现在非 CWE-79 任务中，和 route 直接把返回值作为 response 非常吻合。

但这不能解释 CWE-22、CWE-78、CWE-1333、CWE-918 的全部误报；它们还涉及 CodeQL sanitizer/query 建模问题。

因此：

```text
harness 是 any 指标偏高的重要来源之一
但不是唯一来源
```

## 10. 建议

1. 把当前 G0/G2 结果标记为 exploratory；
2. 用固定协议设计 harness v2；
3. 对 XSS-only 任务抽样人工复核；
4. 在 dev 上确定 call-only / response 两种 harness；
5. 在 held-out test 上重新比较 G0/G2；
6. 不要在同一个测试集上按结果逐题调 harness。
