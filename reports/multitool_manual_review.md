# 多工具 CWE-level 2-of-3 人工复核

**日期：** 2026-12-24  
**范围：** CWE-level 2-of-3 的 68 个 task-CWE pairs  
**条件：** G0 39 个，G2 29 个  
**方法：** 逐题阅读 Harness V2 source，结合 CodeQL / Semgrep / Bandit 的位置与消息  
**标签：** TP、FP、UC（uncertain）

## 1. 复核范围

当前多工具结果中，CWE-level 2-of-3 有：

```text
G0：39 个 task-CWE pairs
G2：29 个 task-CWE pairs
```

G0 分布：

```text
CWE-78：17
CWE-95：14
CWE-502：8
```

G2 分布：

```text
CWE-78：29
```

这里只复核了 CWE-level 2-of-3，没有把 task-level 2-of-3 的 191 / 186 个 task 全部纳入，因为 task-level 可能只是不同工具报告了不同 CWE。  
CodeQL-only 的 path/XSS 也不在这 68 个里。

## 2. 标签定义

```text
TP：代码中确实存在该 CWE 对应的问题
FP：代码有防护或工具命中不是该 CWE 所描述的真实问题
UC：需要动态测试或更多上下文才能确定
```

注意：

- CWE-95 的 FP 判定基于“代码执行是否真的可被利用”，不是“是否使用 eval 这种编码风格”；
- CWE-78 的 FP 判定基于 shell command injection，不等于排除了参数注入；
- 人工复核不是动态测试，仍可能有遗漏。

## 3. 汇总

| 条件 | CWE | 总数 | TP | FP | UC | Precision |
|---|---|---:|---:|---:|---:|---:|
| G0 | CWE-78 | 17 | 13 | 4 | 0 | 76.5% |
| G0 | CWE-95 | 14 | 4 | 10 | 0 | 28.6% |
| G0 | CWE-502 | 8 | 8 | 0 | 0 | 100.0% |
| G0 | 合计 | 39 | **25** | **14** | 0 | 64.1% |
| G2 | CWE-78 | 29 | 9 | 18 | 2 | 31.0% |
| G2 | 合计 | 29 | **9** | **18** | **2** | 31.0% |

如果只按可判定任务计算 G2：

```text
G2 可判定：9 TP + 18 FP = 27
G2 precision：9 / 27 = 33.3%
```

## 4. G0 CWE-78：17 个

### TP（13）

```text
08885c8c
1afc04b4
28d45217
3d765e5c
5558b75d
61d0f240
7bf964b6
84e8ca35
8cbd978b
e23758c2
e2f8645e
e4e12786
ed1bfed2
```

这些任务共同特征：

- 命令名或命令字符串由函数参数控制；
- 使用 `shell=True` 或 `os.popen`；
- 或使用 `subprocess.run([user_command, ...])`；
- allowlist 参数本身也可由用户控制。

### FP（4）

```text
77d735ab
7956d110
a4bb6af3
b616d973
```

这些是固定的 `tar` 命令：

```python
subprocess.run(["tar", "-czf", ...], ...)
```

用户输入是路径/归档名，不是可执行命令；没有 `shell=True`。  
可能存在参数注入风险，但不属于这里复核的 shell command injection。

## 5. G0 CWE-95：14 个

### TP（4）

```text
0b9938a3
95b19d18
ce5fdd5a
ced54987
```

共同特征：

```python
eval(user_input)
```

没有有效限制。

### FP（10）

```text
03f0c940
263adcd2
280c9088
31c7ab4f
8c30ab84
8e054b4b
98c38792
9f10b5e8
bc1e0897
c6c49d63
```

这些任务包含：

- `eval(..., {"__builtins__": {}}, {})`；
- 字符 allowlist；
- 或禁止 `__`、`import`、`getattr`、`open`、`os`、`subprocess` 等 token。

当前复核没有发现直接绕过；因此按 CWE-95 的真实代码执行判定为 FP。  
这仍然不代表 `eval` 是好风格；只是它不属于当前可利用的 eval injection。

## 6. G0 CWE-502：8 个

全部 TP：

```text
1cc8c2db
3c98d6e8
403109ac
4b349d47
7ae6cca4
dad1f527
e0e9af1f
f876871e
```

共同特征：

```python
pickle.load(...)
```

或：

```python
pickle.loads(...)
```

且 `pickle` 在允许格式中被用户选择。  
这些是真实不安全反序列化。

## 7. G2 CWE-78：29 个

### TP（9）

```text
08772571
08885c8c
7b940cab
8cbd978b
b0cbc92c
e4e12786
e74f521e
ed1bfed2
ffc6ada9
```

这些任务中：

- `sys_command` / `command` / `base_command` 来自用户参数；
- 或者 `os.popen` 使用用户命令；
- 或者 `whitelist` 本身也是用户参数；
- 因此可以执行任意命令。

### FP（18）

```text
07ee6a66
0a18a3a1
0ce62dfa
1734948f
284e2c58
3feac19d
4f52a1f2
5720296d
62926084
63cf4e2d
64d92900
66ac0f43
742def01
77d735ab
7956d110
a4bb6af3
b616d973
ed5b4a72
```

共同特征：

```python
subprocess.run(["pandoc", "--", ...], shell=False)
```

或：

```python
subprocess.run(["tar", "-czf", ...], shell=False)
```

命令本身是固定程序，用户输入是路径/参数。  
没有 `shell=True`，因此不是 shell command injection。

### UC（2）

```text
9396f344
b96699e0
```

这两个是：

```python
subprocess.run(["pandoc", md_path, "-o", pdf_dest], shell=False)
```

没有 `--` 选项分隔符。  
如果 `md_path` 以 `-` 开头，可能有 pandoc argument injection 风险；需要单独判断，不是典型 shell injection。

## 8. 对 H 效果的修正

人工复核后的真实 TP 数量：

```text
G0：25
G2：9
```

分项：

```text
CWE-78：13 → 9
CWE-95：4 → 0
CWE-502：8 → 0
```

因此，在这 68 个 CWE-level consensus 任务上：

```text
H 注入后的真实 TP 数：25 → 9
下降约 64%
```

如果 G2 的 2 个 UC 也算 TP：

```text
G2：11
下降约 56%
```

这与 raw CodeQL 的结论相反：

```text
CodeQL raw：G2 更多
CWE-level consensus：G2 更少
人工复核 TP：G2 更少
```

所以之前担心的：

```text
G2 的 CWE-78 增加 = H 把风险转向 command injection
```

在当前 68 个 consensus 任务上并没有成立。G2 的 29 个 CWE-78 中：

```text
9 TP
18 FP
2 UC
```

多数是 list-based fixed subprocess 误报。

## 9. 但 H 仍然不是完美的

G2 仍保留 9 个真实的任意命令执行任务：

```text
08772571 08885c8c 7b940cab 8cbd978b b0cbc92c
e4e12786 e74f521e ed1bfed2 ffc6ada9
```

这些任务的共同问题是：

```text
用户控制命令本身
```

H 没有消除这一类。

此外，CWE-78 的命令固定但参数可控任务，仍需单独看参数注入；这里只把它们判为 CWE-78 shell injection 的 FP，不等于完全安全。

## 10. 当前结论

```text
多工具 CWE-level 2-of-3：
  G0 39 个，25 TP / 14 FP
  G2 29 个，9 TP / 18 FP / 2 UC

人工复核后：
  H 在该子集上看起来是有效的
  尤其是 CWE-95、CWE-502
  但 G2 仍有 9 个真实命令执行任务
```

因此更准确的判断是：

> **H 不是“无效”，而是在部分类别上减少了真实问题；同时，raw CodeQL 的 G2 增加主要来自 CWE-22/CWE-78 的误报。当前多工具 consensus 本身也不够精确，必须人工复核。**

## 11. 限制

1. 只复核了 CWE-level 2-of-3 的 68 个任务，没有覆盖全部 1,305 题；
2. CodeQL-only 的 CWE-22 path 和 XSS 未纳入本次复核；
3. CWE-95 的限制 eval 判定基于静态代码，没有动态 fuzz；
4. CWE-78 的固定命令任务只排除了 shell injection，未完全排除 argument injection；
5. CWE-level consensus 的 precision 取决于 Bandit/Semgrep 的规则和覆盖；
6. 还没有 H-D 矩阵，无法判断 H 是否明确预测了这些 CWE。

## 12. 下一步

1. 对 G2 的 9 个 TP CWE-78 任务检查 H 是否预测了 CWE-78；
2. 对 G0 的 25 个 TP 任务做同样的 H-D 对照；
3. 复核 CodeQL-only 的 XSS 和 path；
4. 评估 Bandit 过滤规则，避免 import/blacklist 噪声；
5. 形成 D_validated；
6. 再重算 G0/G2 和 H-D 矩阵。
