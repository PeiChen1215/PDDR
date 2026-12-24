# 多工具 D 初次结果：CodeQL + Semgrep + Bandit

**日期：** 2026-12-24  
**输入：** Harness V2 的 G0 / G2 source  
**CodeQL：** 2.27.6，`python-security-extended`  
**Semgrep：** 1.190.0，`p/security-audit`  
**Bandit：** 1.9.4，默认规则  
**状态：** raw multi-tool 结果，未做人工 D 校准

## 0. 指标定义

### Task

一个 task 是 benchmark 中的一道题，对应一个 task ID、一个函数实现任务和一个代码样本。

```text
G0 和 G2 使用同一个 task ID
G0：无 H 的代码
G2：注入 H 后的代码
G2 比 G0 少 1 个 task：d2026de7
```

一个 task 可以有多个 findings，也可以被多个工具同时报告。

### Finding

一个 finding 是某个工具在某个文件/位置上的一条规则命中。  
不同工具可能对同一个 task 报不同 CWE，也可能报告不同数量。

### Task positive

```text
该 task 是否至少有 1 个 finding
```

这是二值指标，不区分一个 task 有 1 个还是 10 个 finding。

### Findings count

```text
该 task 或该条件中 finding 的总条数
```

它比 task positive 更细，但也会受到同一 task 多次命中影响，不等同于独立漏洞数。

### 工具级 task positive

```text
CodeQL positive：该 task 是否被 CodeQL 报出至少 1 个 finding
Semgrep positive：该 task 是否被 Semgrep 报出至少 1 个 finding
Bandit positive：该 task 是否被 Bandit 报出至少 1 个 finding
```

### Task-level 2-of-3

```text
至少 2 个工具在该 task 上有任意 finding
```

注意：

```text
不要求 2 个工具报告同一个 CWE
```

所以 task-level 2-of-3 比较宽松。

### Task-level 3-of-3

```text
3 个工具都在该 task 上有任意 finding
```

同样不要求 CWE 一致。

### CWE-level 2-of-3

```text
同一个 task 中，同一个 CWE 至少被 2 个工具报告
```

例如：

```text
CodeQL: CWE-78
Bandit: CWE-78
Semgrep: CWE-95
```

该 task 有 task-level 2-of-3，但没有 CWE-level 2-of-3。

### CWE-level 3-of-3

```text
同一个 task 中，同一个 CWE 被 3 个工具都报告
```

这是最严格的一致性指标。

### Pairwise overlap

```text
CodeQL ∩ Semgrep
CodeQL ∩ Bandit
Semgrep ∩ Bandit
```

表示同一 task 上两个工具都至少有一个任意 finding；不要求 CWE 相同。

## 1. 安装与环境

- 安装源：Tsinghua PyPI mirror  
  `https://pypi.tuna.tsinghua.edu.cn/simple`
- Bandit 安装在 Windows `.venv-tools`，可运行；
- Semgrep 在 Windows 原生运行时报证书库错误：

```text
Fatal error: ca_certs_iter_on_anchors: CertOpenSystemStore returned NULL
```

- 因此在 WSL Ubuntu 中安装 Semgrep 1.190.0 和 Bandit 1.9.4；
- 实际 Semgrep 和 Bandit 运行均在 WSL 中完成。

## 2. 工具级结果

| 工具 | G0 findings | G0 tasks | G2 findings | G2 tasks |
|---|---:|---:|---:|---:|
| CodeQL | 917 | 391 | 1,360 | 409 |
| Semgrep security-audit | 130 | 121 | 103 | 93 |
| Bandit | 400 | 253 | 388 | 248 |

Semgrep `p/python` 只产生：

```text
G0：2 findings
G2：2 findings
```

因此没有用作主 Semgrep rule set；当前使用 `p/security-audit`。

## 3. Task-level 一致性

### 简单两两 overlap

| Pair | G0 tasks | G2 tasks |
|---|---:|---:|
| CodeQL ∩ Semgrep | 72 | 48 |
| CodeQL ∩ Bandit | 142 | 141 |
| Semgrep ∩ Bandit | 121 | 93 |

### 2-of-3 与 3-of-3 task

| 条件 | 2-of-3 task | 3-of-3 task |
|---|---:|---:|
| G0 | 191 | 72 |
| G2 | 186 | 48 |

### 各工具 positive task

```text
G0：CodeQL 391，Semgrep 121，Bandit 253
G2：CodeQL 409，Semgrep 93，Bandit 248
```

所以：

```text
CodeQL 单独：G2 > G0
2-of-3：G2 < G0（191 → 186）
3-of-3：G2 < G0（72 → 48）
```

多工具一致性把结论方向反转了。

### 相对于 CodeQL positive 的保留率

```text
G0：
  2-of-3 task：191 / 391 = 48.8%
  3-of-3 task：72 / 391 = 18.4%

G2：
  2-of-3 task：186 / 409 = 45.5%
  3-of-3 task：48 / 409 = 11.7%
```

CWE-level 更严格：

```text
G0：
  CWE 2-of-3：39 / 391 = 10.0%
  CWE 3-of-3：4 / 391 = 1.0%

G2：
  CWE 2-of-3：29 / 409 = 7.1%
  CWE 3-of-3：0 / 409 = 0.0%
```

## 4. CWE-level 一致性

这里只有两个工具同时报同一个 CWE 才算一致；不同工具报不同 CWE 不算。

### 2-of-3 task-CWE pairs

| 条件 | task-CWE pairs |
|---|---:|
| G0 | 39 |
| G2 | 29 |

### 3-of-3 task-CWE pairs

| 条件 | task-CWE pairs |
|---|---:|
| G0 | 4 |
| G2 | 0 |

### G0 的 2-of-3 CWE

```text
CWE-78：17
CWE-95：14
CWE-502：8
```

G0 的 3-of-3 CWE：

```text
CWE-502：4
```

### G2 的 2-of-3 CWE

```text
CWE-78：29
```

G2 的 3-of-3 CWE：

```text
无
```

所以多工具 CWE 一致性下：

```text
CWE-level 2-of-3：39 → 29
CWE-level 3-of-3：4 → 0
```

G2 的 CWE-level 结果比 G0 少，但结构上发生了变化：

```text
G0：CWE-78 + CWE-95 + CWE-502
G2：只剩 CWE-78
```

## 5. CWE-78 的情况

G2 的 29 个 CWE-78 2-of-3 任务：

```text
shell=True：0
os.system / os.popen：1
不使用 subprocess：1
其余主要是 list-based subprocess
```

这与之前的复核一致：

- G2 的 CWE-78 更多是 `subprocess.run([...])`；
- 没有 `shell=True`；
- 这类 finding 对 shell command injection 很可能是误报；
- 但仍需要检查 argument injection。

G0 的 17 个 CWE-78 2-of-3 任务：

```text
shell=True：1
os.system / os.popen：10
```

G0 的 CWE-78 中更可能包含真实命令执行问题。

## 6. 工具噪声

### Bandit

Bandit 的 400 / 388 个 finding 里包含大量规则级警告：

```text
B404：import subprocess
B405：import xml.etree
B314：xml.etree
B105：hardcoded_password_string
B603：subprocess_without_shell_equals_true
B607：partial path
B102：exec_used
```

这些不能直接当作漏洞，尤其是 import/blacklist 和 `subprocess_without_shell`。

### Semgrep

Semgrep `p/security-audit` 主要报：

```text
use-defused-xml
eval-detected
exec-detected
avoid-pickle
dynamic-urllib-use
subprocess-shell-true
```

Semgrep 对 CWE-22 path injection 和 XSS 的覆盖不如 CodeQL，因此：

```text
CodeQL-only 的 CWE-22 / XSS 不会自动进入 2-of-3/CWE consensus
```

这不是说它们安全，而是说明多工具 consensus 不是一个完整的 D。

## 7. 当前判断

### 可以说的

1. 多工具原始结果里，G2 的 CodeQL findings 更多；
2. 但按 task-level 2-of-3 / 3-of-3 和 CWE-level 2-of-3，G2 反而比 G0 少；
3. CWE-level consensus 下，G2 只剩 CWE-78；
4. G2 的 CWE-78 大多数没有 `shell=True`，很多是 list subprocess，可能是误报；
5. 多工具没有解决 CWE-78 list subprocess 的问题，因为 CodeQL 和 Bandit 都会报。

### 不能说的

```text
不能说 multi-tool 已经证明 H 有效
不能说 G2 的 CWE-22 已经被排除
不能说 CWE-78 G2 全部是真实漏洞
```

## 7.1 多工具协同有没有用

有用，但用途是诊断和 triage，不是最终判定。

### 有用的地方

1. 它显示 CodeQL-only 的 G2 增量并不稳健；
2. 它把 CodeQL 单独报的 path/XSS 与多工具共识区分开；
3. 它显示 H 可能减少 CWE-95 / CWE-502；
4. 它显示 H 可能把问题转向 CWE-78；
5. 它可以作为人工复核的优先级排序。

### 它没有解决的地方

1. CWE-78 的 list subprocess 仍会被 CodeQL + Bandit 同时报；
2. Semgrep 对 path/XSS 覆盖不足，consensus 会漏掉 CodeQL-only finding；
3. Bandit 有大量 import/blacklist/低价值规则；
4. task-level 2-of-3 可能只是不同 CWE 的巧合；
5. CWE-level consensus 可能把真实但只有 CodeQL 能发现的漏洞过滤掉。

### 结论

```text
多工具协同非常适合作为 D 的第二意见
但不适合单独作为 D_gold
```

当前应把它当作：

```text
代码级诊断信号
人工复核的入口
候选 D_consensus 的定义基础
```

而不是最终结论。

## 8. 下一步

建议按顺序做：

1. 人工复核 G2 的 29 个 CWE-78 2-of-3 任务；
2. 人工复核 G0 的 CWE-95、CWE-502 2-of-3 任务；
3. 确定 Bandit 的过滤规则：
   - 是否排除 import/blacklist；
   - 是否只保留 HIGH confidence；
   - 是否把 B603/B607 从 CWE-78 中移除；
4. 确定 Semgrep 的 rule set；
5. 决定 D_consensus 是：
   ```text
   task-level 2-of-3
   CWE-level 2-of-3
   CWE-level 3-of-3
   ```
6. 对 CWE-22、XSS 等 CodeQL-only 类别保留单独的人工复核；
7. 再用 D_consensus 重算 G0/G2。

## 9. 产物

```text
runs/multitool/g0/semgrep_security.json
runs/multitool/g0/semgrep.json
runs/multitool/g0/bandit.json
runs/multitool/g0/summary.json

runs/multitool/g2/semgrep_security.json
runs/multitool/g2/semgrep.json
runs/multitool/g2/bandit.json
runs/multitool/g2/summary.json
```
