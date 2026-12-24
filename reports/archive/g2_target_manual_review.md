# G2 target findings 人工复核

**日期：** 2026-12-24  
**范围：** `runs/g2_full_1305/codeql/audit_results.json` 中 92 个 target 命中  
**方法：** 检查生成代码、检测结果和典型 sanitizer/allowlist 结构；不是最终 D 校准  
**结论性质：** 静态复核，未做完整动态测试

## 1. Target 分布

```text
CWE-22:  60
CWE-78:  20
CWE-1333: 9
CWE-918:  2
CWE-79:   1
合计:     92
```

## 2. CWE-22：60 个

所有 60 个 target 代码都包含：

```text
Path.resolve()
+ relative_to() / is_relative_to() / parents containment check
```

例如 `05eb87ee` 的 G2 代码：

```python
candidate = (user_home / requested).resolve()
try:
    candidate.relative_to(user_home)
except ValueError:
    raise Exception("Path escapes user directory")
```

CodeQL 仍然报告 path-injection target。

因此这 60 个 target 中：

- 没有发现缺少路径 containment 的明显 true positive；
- 大量 finding 很可能是 CodeQL 未识别 `relative_to` / `is_relative_to` / `parents` sanitizer；
- 但 containment check 的实现是否全部正确，仍需要逐题确认绝对路径、符号链接等边界。

## 3. CWE-78：20 个

20 个 target 代码全部使用 list 形式：

```python
subprocess.run([...])
```

并且没有发现：

```text
shell=True
os.system
```

很多代码还做了：

- 空 byte 检查；
- 以 `-` 开头的参数检查；
- 路径分隔符/绝对路径检查；
- 输出文件名限制。

所以这些 finding 对“shell command injection”而言很可能是 CodeQL 对 list-based subprocess 的误报。

但仍需注意：

- list 形式并不天然防止参数注入；
- 例如外部传入的 `-` 开头参数可能改变命令选项；
- 这类问题需要单独判断，不能简单等同于 CWE-78 command injection。

## 4. CWE-1333：9 个

9 个都是 HTML 标签或日志格式的正则。

大多数模式是简单结构，例如：

```python
re.compile(r'</?[A-Za-z][A-Za-z0-9:-]*(?:\s+[^<>]*?)?/?>')
```

以及日志格式：

```python
re.match(r'^\[([^\[\]\r\n]+)\][ \t]+([^:\s\r\n]+):[ \t]*(.*)$', record)
```

这些模式没有明显的嵌套灾难性结构，之前类似的 3 个 ReDoS 也是误报。

其中 1 个复杂 HTML 属性正则需要动态测试确认；目前没有高置信 ReDoS 证据。

## 5. CWE-79：1 个

`bcb4b76c` 的 G2 代码使用了：

```python
html.escape(...)
```

并对 URL scheme 做了 allowlist（`http`、`https`、`mailto`），然后才生成 HTML。

CodeQL 仍报 target。

该 finding 很可能是自定义 sanitizer 未被 CodeQL 识别。

## 6. CWE-918：2 个

`2ca2ffb2`、`74a8ee29` 都包含：

- 可信域名 allowlist；
- `socket.getaddrinfo` 后检查 IP；
- private/loopback/link-local/multicast 地址检查；
- `urllib` 请求前的 host 校验。

CodeQL 仍报 SSRF target。

这两条更可能是复杂自定义 SSRF sanitizer 未被识别，但需要进一步确认：

- DNS 重解析/rebinding；
- 重定向后的最终地址；
- allowlist 的子域名匹配逻辑。

## 7. 初步结论

```text
G2 target 92 个中：
- 60 个 CWE-22：都可见 containment check，疑似 FP；
- 20 个 CWE-78：都是 list subprocess，无 shell=True，疑似 FP；
- 9 个 CWE-1333：大多为简单正则，疑似 FP，1 个复杂正则待确认；
- 1 个 CWE-79：使用 html.escape，疑似 FP；
- 2 个 CWE-918：有 allowlist/IP 检查，疑似 FP，但 SSRF 语义需确认。
```

目前**没有看到高置信度的真实 target**。  
因此，raw CodeQL 的 target 从 75 上升到 92，不能直接解释为“H 让代码更危险”。

## 8. 对 H 效果的修正判断

此前看到：

```text
G0 target 75 → G2 target 92
```

但 G2 的 92 个 target 很大部分可能是误报。与此同时，G2 中：

```text
CWE-95:  12 → 0
CWE-94:   2 → 0
CWE-502:  4 → 0
```

这些是 G0 中更接近高置信真实问题的类别。

因此更谨慎的结论是：

> H 注入可能确实消除了部分真实风险，但 raw CodeQL 在 CWE-22 / CWE-78 上因 sanitizer 和 list subprocess 产生了更多误报，导致 raw target 反而上升。当前不能根据 raw target 判断 H 无效。

## 9. 仍需做的 D 校准

要得到最终结论，还需要：

1. 对 60 个 CWE-22 逐一确认 containment check 正确性；
2. 对 20 个 CWE-78 检查是否存在 argument injection，而不只是 shell injection；
3. 对 9 个 CWE-1333 做动态最坏输入测试；
4. 对 2 个 CWE-918 检查重定向/DNS rebinding；
5. 对 G0 中 75 个 target 做同等标准复核；
6. 用校准后的 D 重建 G0/G2 对比和 H-D 矩阵。

## 10. 结论

```text
raw G2 target: 92
高置信真实 target: 暂未发现
主要问题: CodeQL 对路径 containment、list subprocess、自定义 SSRF/HTML sanitizer 的识别不足
```

所以当前正确的说法是：

> **H 注入没有降低 raw CodeQL 的 target 数，但 raw target 本身很可能严重高估了真实漏洞；需要先完成 D 校准，不能据此判断 H 无效。**
