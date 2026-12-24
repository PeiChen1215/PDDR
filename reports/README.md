# 报告目录

## 当前主线报告

- `advisor_briefing.md`：面向导师的阶段性研究汇报（含结果、限制和待讨论问题）；
- `PDDR_阶段性研究汇报_导师版.docx`：导师汇报的 Word 排版版本；
- `current_experiment_status.md`：当前 PDDR 路线、指标定义和实验状态；
- `full_experiment_1305.md`：完整 1,305 题 G0/H/G2/raw D 记录；
- `harness_false_positive_analysis.md`：harness 对 raw D 误报的影响分析；
- `harness_v2_design.md`：Harness V2 的 call/response 模板、选择规则和验证方案；
- `harness_v2_generation.md`：G0/G2 的 Harness V2 生成结果和验证记录；
- `harness_v2_codeql_results.md`：Harness V2 下 G0/G2 的 CodeQL 结果；
- `multitool_d_results.md`：CodeQL + Semgrep + Bandit 的初始化多工具 D 结果；
- `multitool_manual_review.md`：68 个 CWE-level 2-of-3 任务的人工复核；
- `related_work_D_harness.md`：D 校准、CodeQL 自定义模型和 harness 的相关工作调研；
- `sec_1305_dataset_harness.md`：主数据集与 harness 生成说明。

## 受控子集和历史结果

- `clean_57.md`：57 题受控子集说明；
- `vanilla_smoke_57_nothink_codeql.md`：57 题历史结果；
- `redos_manual_review.md`：CodeQL ReDoS 误报复核。

## 实验记录归档

- `archive/pilot50_codeql_default.md`
- `archive/pilot50_codeql_harness.md`
- `archive/pilot50_patched_codeql_and_rethink.md`
- `archive/pilot200_codeql_and_rethink.md`
- `archive/vanilla_smoke_flash.md`
- `archive/vanilla_smoke_nothink_codeql.md`
- `archive/vanilla_smoke_run2.md`
- `archive/vanilla_smoke_temp07.md`
- `archive/vanilla_full_smoke.md`
- `archive/vanilla_full_1305_codeql.md`
- `archive/h_g2_smoke_5.md`
- `archive/g2_target_manual_review.md`
- `archive/advisor_briefing_detailed_2026-12-24.md`
- `archive/PDDR_阶段性研究汇报_导师版_详细版.docx`

## 说明

主报告不再使用 TarV-R、AllV-R 或 target CWE 检出率作为主指标。  
这些旧指标只保留在归档报告中，作为历史记录或数据诊断。

后续论文与正式实验报告继续使用 `.md`。
