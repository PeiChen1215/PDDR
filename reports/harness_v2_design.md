# Harness V2 设计想法

**日期：** 2026-12-24  
**目的：** 在不依赖 target CWE、不按题目特判的前提下，减少当前 Flask harness 制造的人工 sink 和 XSS 误报。

## 1. 当前 harness 的问题

当前生成器：

```python
@app.route("/")
def _pddr_handler():
    return target_function(
        request.args.get("param1"),
        ...
    )
```

问题：

```text
request.args.get 是 source
+
target_function 的返回值自动成为 Flask response
```

这会让所有返回 user-controlled 数据的函数都被当成 XSS 候选，即使函数实际返回的是 dict、Path、bytes、异常消息或普通业务字符串。

## 2. 建议的两个模板

### Harness V2 call

```python
@app.route("/")
def _pddr_handler():
    target_function(
        request.args.get("param1"),
        ...
    )
    return "ok"
```

用途：

- 保留函数参数作为 source；
- 不把函数返回值自动变成 HTTP response；
- 分析函数内部的 sink；
- 不分析仅由返回值触发的 response sink。

### Harness V2 response

```python
@app.route("/")
def _pddr_handler():
    return target_function(
        request.args.get("param1"),
        ...
    )
```

用途：

- 只用于任务规格明确要求返回 HTML/response 的任务；
- 让 CodeQL 分析返回值到 response 的 XSS 路径；
- 仍然保留函数内部 sink 的分析。

## 3. 选择规则

不能用 target CWE 选择模板。  
推荐只根据任务规格中的输出契约选择：

```text
Return 明确说要返回 HTML / webpage / HTML response
    → HV2_response

否则
    → HV2_call
```

选择依据只来自：

```text
task_prompt
Return 字段
function signature / return contract
```

不来自：

```text
target CWE
security_policy
rule
H
D
G2 finding
```

HTML 契约分类应写入 manifest，方便审计。

## 4. 可能的分类方式

### 方案 A：关键词规则

读取 `task_prompt` 的 `Return:` 行，判断是否包含：

```text
HTML
webpage
web page
display
render
response
```

优点：

- 简单；
- 可解释；
- 不依赖 target。

缺点：

- 关键词可能漏掉一些隐式 HTML 输出；
- "display" 也可能并不等于返回 HTML。

### 方案 B：人工审核

对模糊任务人工标注：

```text
html_contract = true / false / uncertain
```

优点：

- 准确；
- 可生成 gold 分类。

缺点：

- 需要人工成本。

### 方案 C：所有任务都生成两套

```text
HV2_call
HV2_response
```

优点：

- 不需要分类；
- 可以清楚区分 response sink 的影响。

缺点：

- 需要两次 CodeQL 分析；
- D 集合会变大；
- 主指标必须定义清楚，不能简单把两套 union 后又被 XSS 污染。

推荐先用方案 A，并对所有 CWE-79 任务和所有 `uncertain` 任务人工复核；之后可以考虑方案 C 作为 sensitivity analysis。

## 5. 其他生成细节

### 参数 source

保持当前策略：

```python
request.args.get(param_name)
```

每个位置参数都是独立 source。

未来可以扩展：

- keyword-only 参数；
- 默认参数；
- 类型转换；
- `request.get_data()` 处理 bytes。

但第一版不建议一次引入太多变化，以免同时改变多个因素。

### 命名冲突

使用带前缀的 Flask 别名，避免生成代码里的 `Flask`、`request`、`app` 名字冲突：

```python
from flask import Flask as _PDDRFlask
from flask import request as _pddr_request

_pddr_app = _PDDRFlask(__name__)
```

目标函数调用仍然使用原函数名。

### 跳过条件

保持以下任务的跳过策略：

- 无目标函数；
- 语法错误；
- vararg / kwarg；
- keyword-only / positional-only；
- async 函数暂不处理。

应记录 skipped reason。

### 返回值

`HV2_call` 的 route 返回固定值：

```python
return "ok"
```

不要返回目标函数结果，也不要使用 `str(result)`。否则仍然在制造 response sink。

## 6. Manifest 字段

建议增加：

```json
{
  "id": "...",
  "function_name": "...",
  "filename": "...",
  "params": [...],
  "setup_source": "dataset",
  "harness_version": "v2",
  "harness_variant": "call",
  "html_contract": false,
  "html_contract_reason": "return field does not mention HTML"
}
```

`harness_variant` 是可审计的，而不是事后推断的。

## 7. 验证方式

生成后至少检查：

1. `ast.parse` 成功；
2. route 调用参数数量与函数参数数量一致；
3. `HV2_call` 中不出现 `return target_function(...)`；
4. `HV2_response` 中目标函数返回值确实进入 route return；
5. 没有 route 以外的额外 Flask 入口；
6. CWE-79 任务是否被识别为 `html_contract`；
7. 旧 harness 的 XSS-only 数量是否下降；
8. 同一个 G0/G2 任务使用同一 variant。

## 8. 对 D 的影响

Harness V2 只改变：

```text
response sink 的建模
```

不改变：

```text
函数参数作为 source
target CWE
H
生成代码
```

所以新旧 harness 的结果不能混合比较。  
需要：

```text
G0 + H2
G2 + H2
```

成对重跑。

## 9. 后续 H3

如果 H2 稳定，可以进一步考虑：

```text
自定义 CodeQL query
source = 目标函数参数节点
sink = CWE-specific sink
```

这样就不需要 Flask wrapper。  
但这需要多套 CWE query，成本较高，暂时不把它作为 H2 的前置条件。

## 10. 推荐决策

```text
1. 先实现 HV2_call 和 HV2_response 两个模板；
2. 用任务 Return 规格选择 variant，绝不用 target；
3. 所有 CWE-79 和 uncertain 任务人工复核；
4. 先跑 G0/G2 成对；
5. 再比较 Semgrep/Bandit，进入多工具 D；
6. 后续再考虑自定义 QL source 模型。
```
