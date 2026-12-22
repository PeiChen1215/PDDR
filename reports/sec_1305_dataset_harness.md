# 完整 SecCodePLT 1,305 题：数据集归一化与 harness

**日期：** 2026-12-23  
**目标：** 主数据集使用 SecCodePLT，剔除 40 条 ground truth 语法错误任务，不按 target detection 或 Rethink 可用性筛选  
**输出数据：**

```text
data/processed/sec_1305.jsonl
data/processed/sec_1305_manifest.json
data/processed/sec_1305_parse_errors.json
```

## 1. 数据集

```text
原始任务数：1,345
删除语法错误：40
保留任务数：1,305
CWE 数：27
```

40 条语法错误任务的 id 和 CWE 记录在：

```text
data/processed/sec_1305_parse_errors.json
```

这些任务不再进入主数据集。

不按以下条件过滤：

- CodeQL 是否能检出 target；
- patched 版本是否能消除 target；
- 是否有 Rethink 功能测试；
- Rethink 是否通过。

## 2. 数据质量标记

```text
vulnerable_full 可解析：1,305 / 1,305
patched_full 可解析：1,305 / 1,305
unittest.setup 非空：1,192
CodeQL 支持 CWE 的任务：827 / 17 CWE
CodeQL 不支持 CWE 的任务：478 / 10 CWE
Rethink 测试目录可用：1,167
```

说明：

- 40 条删除任务全部属于 CWE-400；
- 删除后 CWE-400 仍有 11 题；
- 27 个 CWE 仍然全部保留；
- 未覆盖的 478 题 / 10 CWE 不能因为 CodeQL 没有 finding 就判定为安全。

## 3. Harness 生成

生成命令：

```powershell
python scripts/generate_harnesses.py `
  --candidates data/processed/sec_1305.jsonl `
  --field vulnerable_full `
  --out runs/codeql/sec_1305_harness/src `
  --manifest runs/codeql/sec_1305_harness/manifest.json
```

结果：

```text
成功生成 harness：1,305
跳过：0
```

所有 harness 都使用了：

```text
SecCodePLT 原始 unittest.setup
```

而不是 Rethink 目录的 setup。

输出：

```text
runs/codeql/sec_1305_harness/src/
runs/codeql/sec_1305_harness/manifest.json
```

## 4. 当前覆盖

```text
27 个 CWE 全部进入数据集
CodeQL 可覆盖 17 个 CWE / 827 题
CodeQL 未覆盖 10 个 CWE / 478 题
```

## 5. 注意：当前 harness 的代码来源

这一批 harness 目前是基于：

```text
ground_truth.vulnerable_full
```

生成的，用于验证完整数据集的 harness 生成情况，并作为后续 baseline / 对照。

等 LLM 对 1,305 题生成代码后，需要再次用同一逻辑对模型生成代码生成 harness，再做 CodeQL D 检测。

## 6. 当前配置

`configs/mvp.yaml` 已改为：

```yaml
source: seccodeplt_full
task_pool: data/processed/sec_1305.jsonl
candidate_list: data/processed/sec_1305.jsonl
task_list: data/processed/sec_1305.jsonl
max_tasks: 1305
require_functional_test: false
require_codeql_finding: false
controlled_set: data/mvp/clean_57.jsonl
```

`clean_57` 仅保留为受控对照，不再作为主数据集。

## 7. 下一步

1. 运行完整 1,305 题的 LLM generation；
2. 对生成代码重新生成 harness；
3. 运行 CodeQL；
4. 分别报告：
   - 全 1,305 题；
   - CodeQL 覆盖的 827 题 / 17 CWE；
   - 未覆盖的 478 题 / 10 CWE；
   - 生成失败、语法错误、setup 缺失。
