# PDDR 文档索引

| 文件 | 内容 |
|---|---|
| [01_design.md](01_design.md) | 设计实现报告 v0.5（原 HCR，现 PDDR） |
| [02_mvp_plan.md](02_mvp_plan.md) | 20 题最小 MVP 方案 |
| [03_data_and_tests.md](03_data_and_tests.md) | 数据与功能测试可用性检查 |
| [04_prior_art.md](04_prior_art.md) | 系统查新报告 |
| [05_environment.md](05_environment.md) | 本地环境、路径与检查命令 |
| [06_dataset_manifest.md](06_dataset_manifest.md) | 已下载数据、来源 commit、校验和与数量核对 |
| [07_mvp_candidates.md](07_mvp_candidates.md) | 20 题 MVP 候选集与抽样策略 |
| [08_codeql_harness.md](08_codeql_harness.md) | CodeQL source 问题与 Flask 审计 harness |
| [09_rethink_environment.md](09_rethink_environment.md) | Rethink 完整 Docker 运行环境 |

当前状态：

- 研究设计已收敛到函数级、单轮、双主 RQ（预防 + 修复）；
- CodeQL 2.27.6 已安装到 `D:\Tools\codeql-2.27.6\codeql`；旧 2.19.1 保留在 `D:\Tools\codeql`；
- Docker 数据盘已迁到 `D:\Docker\wsl`；
- 待设置 `DEEPSEEK_API_KEY`；
- 原始数据已下载：SecCodePLT 1,345 + Rethink 1,201 测试；CodeQL 覆盖 771、17 CWE；
- `data/processed/pool_771.jsonl` 已生成；
- 20 题 MVP 候选集 `data/mvp/candidates.jsonl` 已生成，待 CodeQL/Rethink 审计；
- 8030 的 867/1,071 版本差异不作为当前主池阻塞项；
- 待 20 题审计后的 base pool。

**规则：** 当前阶段文档只用 Markdown，不生成/不交付 docx。

