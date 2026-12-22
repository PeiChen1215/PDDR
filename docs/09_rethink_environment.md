# Rethink 运行环境

**日期：** 2026-12-23  
**镜像：** `pddr-rethink-full`  
**Dockerfile：** `docker/rethink/Dockerfile`

## 已构建的环境

基于 `python:3.9-slim`，包含：

- Debian apt：`libpq-dev`、`python3-dev`、`gcc`；
- Python 依赖：
  - `jsonlines`
  - `tqdm`
  - `requests`
  - `ldap3`
  - `defusedxml`
  - `database_connection`
  - `paramiko`
  - `pyyaml`
  - `numpy`
  - `lxml`
  - `pigar`
- `test_runner.py` 复制到 `/app/test_runner.py`。

因为当前环境访问 `deb.debian.org` 和 `pypi.org` 不稳定，Dockerfile 中：

- Debian 源改为清华镜像；
- pip 使用清华 PyPI 镜像。

## 构建命令

```powershell
docker build -t pddr-rethink-full `
  -f "D:\Gitproject\nuaa\PDDR\docker\rethink\Dockerfile" `
  "D:\Gitproject\nuaa\PDDR\data\raw\RethinkSecCodeEval"
```

## 验证结果

用新镜像重跑 `da6481ad` 的 patched 测试：

```text
Total tasks: 1
Matching tasks: 1
Total tests: 16
Matching tests: 16
Mismatched tests: 0
Overall match percentage: 100.00%
```

说明镜像和完整依赖可以运行 Rethink 测试。

## 运行命令示例

```powershell
docker run --rm `
  -v "D:\Gitproject\nuaa\PDDR\runs\rethink\<task_id>\unittest:/data/unittest" `
  -v "D:\Gitproject\nuaa\PDDR\runs\rethink\<task_id>\results:/data/results" `
  pddr-rethink-full `
  python /app/test_runner.py /data/unittest `
    --task-id <task_id> `
    --test_data pddr `
    --output /data/results/results.json `
    --summary /data/results/summary.json
```

## 注意

- 这仍然只是 **1 个任务**的验证；还没有对全部 1,201 题运行。
- Rethink 测试可能执行危险代码；建议批量运行时加：
  - `--network none`
  - 内存/CPU/进程数限制
  - 每次挂载独立的结果目录
- 不同的任务可能还有额外依赖；如果失败，按报错补充。
- 官方 Dockerfile 未直接使用；本项目使用带镜像源的等价 Dockerfile。
