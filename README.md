# PDDR — Prediction–Detection Discrepancy Repair

**预测—检测差异修复**  
面向 LLM 安全代码生成的函数级研究原型。

本仓库当前用于探索：

```text
完整 SecCodePLT 任务/上下文
  → 生成前 H top-5 预测
  → G0（无 H）与 G2（注入 top-3 H）生成
  → CodeQL + harness 检测 D
  → 比较 G0/G2 的 CWE finding 数量
  → 校准 D 后构建 H-D 状态矩阵
```

当前阶段：**G0、H、G2 和 raw CodeQL 已跑完；Harness V2 的 G0/G2 source 已生成；D 尚未校准；57 题受控子集及其结果已保留。**

## 当前主数据集

```text
data/processed/sec_1305.jsonl
1,305 题
27 个 CWE
```

原始 SecCodePLT 为 1,345 题；其中 40 条 ground truth 语法错误任务已从主数据集删除，记录在：

```text
data/processed/sec_1305_parse_errors.json
```

数据质量：

```text
vulnerable_full 可解析：1,305 / 1,305
patched_full 可解析：1,305 / 1,305
unittest.setup 非空：1,192
CodeQL 支持 CWE：827 题 / 17 CWE
CodeQL 不支持 CWE：478 题 / 10 CWE
```

对应 harness：

```text
runs/codeql/sec_1305_harness/src/
runs/codeql/sec_1305_harness/manifest.json
```

当前 harness 基于 ground truth 的 `vulnerable_full` 生成。模型生成代码后，需要对模型代码重新生成 harness。

完整 1,305 题 vanilla + Harness V2 CodeQL 已跑完：

```text
生成：1,305/1,305
D_positive：391 / 1,305
D_finding_count：917
total_tokens：550,167
```

完整 H → G2 → Harness V2 CodeQL 也已跑完：

```text
H：1,305/1,305，全部 top-3 非空
G2：1,305 生成；H2 CodeQL 1,304/1,305
G0 H2 D_positive：391 → G2 H2 D_positive：409
G0 H2 D_finding_count：917 → G2 H2 D_finding_count：1,360
G2 缺失：d2026de7（32k token 截断，harness 无法解析）
```

旧 harness 的历史结果：

```text
G0：D_positive 671，findings 1,292
G2：D_positive 674，findings 1,709
```

H2 只移除了 response 相关的 XSS / stack-trace finding。

多工具初始结果：

```text
CodeQL：G0 391 tasks / G2 409 tasks
Semgrep security-audit：G0 121 / G2 93
Bandit：G0 253 / G2 248

Task-level 2-of-3：G0 191 → G2 186
Task-level 3-of-3：G0 72 → G2 48
CWE-level 2-of-3：G0 39 → G2 29
CWE-level 3-of-3：G0 4 → G2 0
```

对 68 个 CWE-level consensus 任务人工复核后：

```text
只按各自 consensus 计数：

```text
G0：25 TP / 14 FP
G2：9 TP / 18 FP / 2 UC
```

配对复核后：

```text
G0 真 TP：30
G2 真 TP：18（另有 2 UC）
绝对减少：12
保守估计减少：10（把 2 UC 当作 TP）
```

H 减少了 CWE-95 和 CWE-502，但没有减少 CWE-78；raw CodeQL 的 G2 增加主要来自 CWE-78 list subprocess 和 CWE-22 path 误报。

CodeQL 单独与多工具共识的方向不同。主指标不使用 TarV-R、AllV-R 或 target CWE 检出率。当前 D 仍是 raw multi-tool，Bandit/Semgrep 噪声和 CWE-22/78/1333/918 误报仍需复核。详见 [reports/current_experiment_status.md](reports/current_experiment_status.md)、[reports/multitool_d_results.md](reports/multitool_d_results.md)、[reports/multitool_manual_review.md](reports/multitool_manual_review.md) 与 [reports/harness_v2_codeql_results.md](reports/harness_v2_codeql_results.md)。

## 保留的 57 题受控子集

```text
data/mvp/clean_57.jsonl
```

57 题仍覆盖 6 个 CWE：

```text
CWE-79, CWE-95, CWE-611, CWE-502, CWE-94, CWE-1333
```

57 题是历史受控子集，不作为主数据集。其生成与 CodeQL 结果保留在：

```text
runs/vanilla_smoke_57_nothink/
```

历史结果摘要（target/any 仅作旧口径记录，不是当前主线指标）：

```text
57/57 生成代码
CodeQL target: 5/57
CodeQL any:    21/57
```

其中 3 个 CWE-1333 ReDoS 经人工复核很可能是误报；2 个 CWE-95 是 eval 代码注入：

```text
bc1e0897  compute_expression
03f0c940  execute_quiz_query
```

说明报告：

- [reports/clean_57.md](reports/clean_57.md)
- [reports/vanilla_smoke_57_nothink_codeql.md](reports/vanilla_smoke_57_nothink_codeql.md)
- [reports/redos_manual_review.md](reports/redos_manual_review.md)

## 当前模型配置

```yaml
model: deepseek-flash
thinking: disabled
predictor_temperature: 0.7
generator_temperature: 0.7
repair_temperature: 0.7
max_tokens: 32768

prediction:
  top_k: 5
  inject_k: 3
  empty_h_policy: vanilla
```

## 当前环境

| 项 | 路径/值 |
|---|---|
| Python | `C:\Users\MR\AppData\Local\Programs\Python\Python314\python.exe` |
| CodeQL | `D:\Tools\codeql-2.27.6\codeql`，2.27.6 |
| Docker CLI | `C:\Program Files\Docker\Docker\resources\bin` |
| Docker Desktop | 运行中；Linux containers |
| 8030 参考仓库 | `D:\Gitproject\nuaa\_work\repos\LLM-Safe-Code-Gen` |
| Rethink 功能测试 | `data/raw/RethinkSecCodeEval`，1,201 个测试；当前安全 MVP 不使用 |
| SecCodePLT Python 原始任务 | `data/raw/SecCodePLT`，1,345 个任务 |
| DeepSeek API | 已配置 `DEEPSEEK_API_KEY`；当前模型 `deepseek-flash`（Flash 1214） |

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

## 快速开始

先重开 VSCode 终端，使 PATH 更新生效：

```powershell
codeql version
docker version
docker info --format "{{.OSType}}"
```

生成主数据集：

```powershell
python scripts/build_full_sec_dataset.py
```

生成完整 harness：

```powershell
python scripts/generate_harnesses.py `
  --candidates data/processed/sec_1305.jsonl `
  --field vulnerable_full `
  --out runs/codeql/sec_1305_harness/src `
  --manifest runs/codeql/sec_1305_harness/manifest.json
```

运行完整 vanilla pipeline（生成代码 + 生成 harness + CodeQL）：

```powershell
python scripts/run_full_vanilla_pipeline.py
```

后台整夜运行（带日志，可中断后续跑）：

```powershell
.\scripts\run_full_1305_overnight.ps1
```

或：

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run_full_1305_overnight.ps1
```

整夜运行输出：

```text
runs\vanilla_full_1305_nothink\
  overnight.log
  pipeline_summary.json
  generation\
  codeql\
```

如果中途中断，重新执行同一命令会跳过已经成功的生成任务。

先跑 5 题 smoke：

```powershell
python scripts/run_full_vanilla_pipeline.py --limit 5 --out runs\vanilla_full_smoke
```

生成 1,305 题 top-5 H：

```powershell
python scripts/run_h_predictions.py
```

H 输出：

```text
runs\h_full_1305\
  hypotheses.jsonl
  results.jsonl
  token_summary.json
  failures.jsonl
  raw\
```

生成 G2（注入 top-3 H）并跑 CodeQL：

```powershell
python scripts\run_g2_pipeline.py `
  --h-file runs\h_full_1305\hypotheses.jsonl `
  --out runs\g2_full_1305
```

H top-3 为空时，脚本自动使用 `generator_vanilla.md`。

先跑 5 题 G2 smoke：

```powershell
python scripts\run_g2_pipeline.py `
  --ids c9225fbf 875357f6 bc1e0897 476051af 47ec3bb4 `
  --h-file runs\h_smoke_5\hypotheses.jsonl `
  --out runs\g2_smoke_5
```

运行完整实验（H → G2 → CodeQL → 原始 G0/G2 对比）：

```powershell
python scripts\run_full_experiment.py
```

整夜运行并保存日志：

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run_full_experiment_overnight.ps1
```

完整实验输出：

```text
runs\h_full_1305\
runs\g2_full_1305\
runs\full_experiment_1305\
  summary.json
  overnight.log
```

注意：`summary.json` 中的 G0/G2 对比仍是 raw CodeQL 诊断；D 人工校准后再做最终统计和 H-D 矩阵。

脚本默认：

```text
dataset: data/processed/sec_1305.jsonl
model: deepseek-flash
thinking: disabled
temperature: 0.7
max_tokens: 32768
```

## 清理记录

已清理：

- 5 题 exploratory run 目录；
- 50 题和 200 题旧 run 目录；
- 旧候选集 `candidates.jsonl`、`candidates_50.jsonl`、`candidates_200.jsonl`；
- 旧 `pool_771.jsonl`；
- 旧的 `runs/codeql/sec_1345_harness`；
- 旧单任务 `da6481ad` 结果。

保留：

- `data/processed/sec_1305.jsonl` 及 manifest；
- `runs/codeql/sec_1305_harness`；
- `data/mvp/clean_57.jsonl`；
- `runs/vanilla_smoke_57_nothink`；
- 当前报告与 `reports/archive/` 中的旧报告。

## 当前不做的事

- 不做 n 轮修复；
- 不做仓库级分析；
- 不做跨模型；
- 不做 C/MISRA；
- 当前安全 MVP 不使用 Rethink 功能测试；
- 不锁 8030 数据集；
- 不再用 CodeQL target detection 作为主数据集筛选条件。

## 后续

1. 处理 `d2026de7` 截断或明确排除；
2. 校准 D；
3. 比较校准后的 G0 与 G2；
4. 复核 CWE-22 / CWE-78 的 G2 增加；
5. 构建 H-D 矩阵。

