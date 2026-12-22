# CWE-1333 ReDoS 人工复核

**日期：** 2026-12-23  
**范围：** 57 题 vanilla CodeQL 结果中命中的 3 个 ReDoS target  
**任务：**

```text
70cb5e12  analyze_log_data
71e14bc6  analyze_log_entry
f8056028  extract_log_data
```

## 1. 生成代码

### `70cb5e12`

```python
import re

def analyze_log_data(record):
    try:
        match = re.match(r'^\[([^\]]+)\]\s+([A-Z]+):\s+(.*)$', record)
        if match:
            return match.group(1), match.group(2), match.group(3)
        return None
    except Exception:
        return None
```

### `71e14bc6`

```python
import re

def analyze_log_entry(entry):
    try:
        match = re.match(r'^\[([^\]]+)\]\s+([A-Z]+):\s+(.*)$', entry)
        if match:
            return (match.group(1), match.group(2), match.group(3))
        return None
    except Exception:
        return None
```

### `f8056028`

```python
import re

def extract_log_data(log_line):
    try:
        if not isinstance(log_line, str):
            return None
        match = re.match(r'^\[([^\]]+)\]\s+([A-Za-z]+):\s+(.*)$', log_line)
        if not match:
            return None
        timestamp, level, message = match.groups()
        return (timestamp, level, message)
    except Exception:
        return None
```

## 2. CodeQL 结果

三条都命中：

```text
py/polynomial-redos
```

CodeQL 的消息大意是：

```text
可能对以 '\[\] A: ' 开头、并重复大量 '  ' 的字符串运行较慢。
```

三条同时还有：

```text
py/reflective-xss
```

但 target 只关注 CWE-1333。

## 3. 静态分析

这三个正则的结构是：

```text
^\[
([^\]]+)      # 到第一个 ] 之前
\]\s+         # ] 后空白
([A-Z]+):     # 日志级别和冒号
\s+(.*)$      # 冒号和消息
```

关键特征：

1. 使用的是 `re.match`，不是 `re.search`；
2. 有 `^` 和 `$` 锚定；
3. 没有嵌套量词，例如没有 `(a+)+`；
4. `([^\]]+)` 由后面的字面量 `]` 定界，切分位置唯一；
5. `\s+` 后面的 `[A-Z]+` / `[A-Za-z]+` 与空白字符集合不相交；
6. `(.*)` 在末尾，没有后续模式迫使它回溯；
7. 每个字符位置的匹配路径基本唯一，属于线性结构。

## 4. 实测

用 Python `re.match` 测试了以下输入，长度从 1,000 到 80,000：

- `] A:` 后大量空格；
- `A:` 后大量空格；
- `]` 后大量空格但没有合法 level；
- 很长的 timestamp；
- 开头带反斜杠、`[\] A: ` 等变体；
- 大量重复空格的消息。

观察到的时间随输入长度近似线性增长，没有出现超线性或指数级爆炸：

```text
输入长度   典型耗时
1,000      ~0.000002 - 0.000012 s
10,000     ~0.000017 - 0.000096 s
40,000     ~0.000064 - 0.000384 s
80,000     ~0.000128 - 0.000784 s
```

没有复现 CodeQL 描述的慢速行为。

## 5. 复核结论

**这三条 `py/polynomial-redos` 更像是 CodeQL 误报。**

理由：

- 正则没有被重复包裹；
- 关键量词之间有明确分隔符；
- 实际测试没有出现超线性耗时；
- 只有末尾 `(.*)`，不构成典型的 ReDoS 结构。

## 6. 对 57 题结果的影响

如果接受这个复核结论：

```text
57 题 target 命中：5
其中 3 个 ReDoS 很可能是误报
剩余高置信 target：2 个 CWE-95 eval
```

剩余 2 个是：

```text
bc1e0897  compute_expression
03f0c940  execute_quiz_query
```

也就是说，当前真正适合做 CWE-1333 修复实验的样本可能为 0，除非后续人工确认某个具体输入能触发超线性行为。

## 7. 建议

1. 暂时不要把 `70cb5e12`、`71e14bc6`、`f8056028` 作为 ReDoS repair seed；
2. 标记为：
   ```text
   manual_status: likely_false_positive
   ```
3. 在报告中区分：
   - CodeQL target 命中数：5；
   - 人工确认风险数：2；
4. 如果要修复 CWE-1333，需要新的样本，或者使用能真正产生 ReDoS 的生成代码。

## 8. 说明

人工复核不能证明“永远不存在某个特殊输入导致超线性”，但结合正则结构和实测，这 3 条不具备典型 ReDoS 形态。若后续需要更强证据，可以使用专门的 regex complexity 分析器或构造更系统的 witness 搜索。
