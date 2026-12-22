# PDDR — Prediction–Detection Discrepancy Repair

**预测—检测差异修复**  
面向 LLM 安全代码生成的函数级研究原型。

本仓库用于先做一个 20 题左右的函数级最小 MVP，验证以下流程是否成立：

```text
任务/上下文
  → 生成前结构化漏洞预测 H
  → 生成代码
  → CodeQL 检测 D
  → 功能测试
  → 比较 H 与 D
  → 按差异状态构造修复反馈
  → 修复后再检测
```

当前阶段：**骨架 + 环境已就绪 + 原始数据已下载 + 待配置 DEEPSEEK_API_KEY / 待 50 题 base pool**。

### 当前关键发现

50 题（`data/mvp/candidates_50.jsonl`）用 CodeQL 2.27.6 扫描 ground truth vulnerable code：

```text
默认 threat model:          target 0/50, any 1/50
自动 Flask harness:         target 20/50, any 39/50
```

默认配置对孤立函数几乎无法提供 D；自动 harness 能显著提高检出，但仍有 30/50 target 未命中。详见 [reports/pilot50_codeql_default.md](reports/pilot50_codeql_default.md) 与 [reports/pilot50_codeql_harness.md](reports/pilot50_codeql_harness.md)。

50 题 patched 对照：

```text
CodeQL + harness：patched target 4/50
Rethink 功能测试：47/50 匹配（99.38% 测试通过）
同时满足 vulnerable 有 target、patched 无 target、Rethink 匹配：16/50
```

扩展到 200 题后：

```text
vulnerable target: 79/200
patched target: 22/200
target 在 patched 消失: 57
Rethink: 193/200 匹配
同时满足三项的干净样本: 57/200
```

57 题已单独提取：`data/mvp/clean_57.jsonl`。注意它只覆盖 6 个 CWE（79、95、611、502、94、1333），不是 17 个 CWE 全覆盖；论文中应报告这一筛选偏差。详见 [reports/clean_57.md](reports/clean_57.md) 与 [reports/pilot200_codeql_and_rethink.md](reports/pilot200_codeql_and_rethink.md)。

DeepSeek Flash 1214 的 5 题 vanilla smoke：

```text
target CWE: 0/5
Rethink 功能匹配: 1/5（24/60 tests）
```

模型生成的代码安全性倾向较好，但功能保真度不足；功能测试是当前主要瓶颈。详见 [reports/vanilla_smoke_flash.md](reports/vanilla_smoke_flash.md)。

---

## 当前环境

| 项 | 路径/值 |
|---|---|
| Python | `C:\Users\MR\AppData\Local\Programs\Python\Python314\python.exe` |
| CodeQL | `D:\Tools\codeql-2.27.6\codeql`，2.27.6，已加入用户 PATH（旧 2.19.1 保留） |
| Docker CLI | `C:\Program Files\Docker\Docker\resources\bin`，已加入用户 PATH |
| Docker Desktop | 运行中；Linux containers；WSL 数据在 `D:\Docker\wsl` |
| 8030 参考仓库 | `D:\Gitproject\nuaa\_work\repos\LLM-Safe-Code-Gen` |
| Rethink 功能测试 | `data/raw/RethinkSecCodeEval`，1,201 个测试，约 114 MB；Docker 镜像 `pddr-rethink-full` |
| SecCodePLT Python 原始任务 | `data/raw/SecCodePLT`，1,345 个任务，约 3.8 MB |
| DeepSeek API | 已配置 `DEEPSEEK_API_KEY`；当前模型 `deepseek-flash`（Flash 1214） |

---

## 目录结构

```text
PDDR/
  README.md
  docs/                 研究设计、MVP、数据测试、查新报告
  configs/              MVP 配置
  prompts/              predictor/generator/repair 模板
  src/pddr/             系统代码
  scripts/              check_env、数据准备、运行脚本
  data/                 raw / processed / tests / mvp
  runs/                 实验输出（git 忽略）
  reports/              MVP 与实验报告（Markdown）
  tests/                单元测试
```

---

## 快速开始

先重开 VSCode 终端，使 PATH 更新生效：

```powershell
codeql version
docker version
docker info --format "{{.OSType}}"
```

创建并安装 Python 环境：

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e .
```

配置 API key（PowerShell 示例；不要把 key 写入仓库）：

```powershell
$env:DEEPSEEK_API_KEY = "你的 key"
```

或写入用户环境变量后重启终端：

```powershell
[Environment]::SetEnvironmentVariable("DEEPSEEK_API_KEY", "你的 key", "User")
```

检查环境：

```powershell
python scripts/check_env.py
python scripts/audit_data.py
```

当前实测：CodeQL、Docker、8030 仓库、Rethink 仓库均 OK；仅 `DEEPSEEK_API_KEY` 未设置，所以 `check_env.py` 当前返回 `NOT READY`。数据审计结果：SecCodePLT 1,345、Rethink 1,201 测试、CodeQL 覆盖 771 题 / 17 CWE。`data/processed/pool_771.jsonl` 和 20 题候选 `data/mvp/candidates.jsonl` 已生成。

---

## 当前不做的事

- 不做 n 轮修复；
- 不做仓库级；
- 不做跨模型；
- 不做 C/MISRA；
- 不做完整第二检测器；
- 不锁 8030 数据集；MVP 先用 SecCodePLT + Rethink 测试，原因是有功能测试。

---

## 后续

1. 拿到 `DEEPSEEK_API_KEY`；
2. 跑 20 题 base pool，统计“功能通过 + 安全失败”数量；
3. 如果 ≥8，做小规模 Exp A/B；
4. 根据 MVP 结果决定是否扩到 40–60 题、加第二检测器、oracle/random H、token-matched 对照。

