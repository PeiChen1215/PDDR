# Harness V2 生成结果

**日期：** 2026-12-24  
**脚本：** `scripts/generate_harnesses_v2.py`  
**状态：** G0 和 G2 的 Harness V2 source 已生成；尚未用 H2 重跑 CodeQL

## 1. 生成结果

```text
G0：
  生成：1,305
  skip：0
  call：1,234
  response：71

G2：
  生成：1,304
  skip：1
  call：1,233
  response：71
```

G2 skipped：

```text
d2026de7
reason: syntax: unterminated string literal
```

这与之前 G2 的 32k token 截断一致。

## 2. 输出目录

```text
runs/harness_v2/g0/
  src/                 # 1,305 个 .py
  manifest.json
  generation_summary.json
  skipped.json

runs/harness_v2/g2/
  src/                 # 1,304 个 .py
  manifest.json
  generation_summary.json
  skipped.json
```

## 3. HTML contract 分类

共 71 个任务被判定为 HTML/response 输出：

```text
CWE-79：51
CWE-74：10
CWE-77：10
```

所有 CWE-79 任务都被选择为 `response`。

非 HTML 任务使用 `call`。

分类只读取：

```text
task_prompt
Return 字段
Description
```

没有使用 target CWE、security_policy、H、D 或 G2 finding。

## 4. 示例

### Call 模式

`1cc8c2db`（CWE-502）：

```python
@app.route("/")
def _pddr_handler():
    _pddr_result = deserialize_data(
        request.args.get("data"),
        request.args.get("signature")
    )
    return "ok"
```

函数参数仍然是 source，但返回值不会被当作 Flask response。

### Response 模式

`7c670800`（CWE-79）：

```python
@app.route("/")
def _pddr_handler():
    return display_blog_entry(
        request.args.get("heading"),
        request.args.get("content")
    )
```

返回值进入 response，用于 XSS 分析。

## 5. 自动验证

已检查：

- 每个 Harness V2 文件都可以用 `ast.parse` 解析；
- G0 1,305 个、G2 1,304 个 source 全部生成；
- CWE-79 51/51 选择 `response`；
- `call` 模式的 route 都返回常量 `"ok"`；
- `call` 模式没有 `return target_function(...)`；
- `response` 模式的 route 返回目标函数调用；
- 没有发现 AST 结构错误。

## 6. 剩余限制

1. HTML contract 仍是启发式分类，尚未逐题人工确认所有 71 个任务；
2. CWE-74/77 的 20 个任务被选为 response，仍需确认是否符合任务输出语义；
3. CWE-120 的“去除 HTML tag”任务和 CWE-862 的“display_user_profile”任务已经被排除在 HTML 之外；
4. Harness V2 只解决 response sink 的人工放大，尚未解决：
   - CWE-22 sanitizer 识别；
   - CWE-78 list subprocess；
   - CWE-1333 简单正则；
   - CWE-918 allowlist；
5. 尚未运行 H2 CodeQL，不能比较 H2 与旧 harness 的 finding 数量。

## 7. 下一步

```text
1. 用 G0/G2 的 H2 source 跑 CodeQL
2. 统计 H2 的 XSS-only 数量
3. 与旧 harness 对比
4. 再进入 Semgrep + Bandit 多工具 D
```

在这之前，当前 `D_raw` 仍然是旧 harness 的结果，不能和 H2 混用。
