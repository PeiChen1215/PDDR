# 本地环境记录

**日期：** 2026-12-22

| 项 | 状态/路径 |
|---|---|
| Python | `C:\Users\MR\AppData\Local\Programs\Python\Python314\python.exe` |
| CodeQL | `D:\Tools\codeql\codeql.exe`，2.19.1，已加入用户 PATH |
| CodeQL 查询套件 | `D:\Tools\codeql\qlpacks\codeql\python-queries\1.3.0\codeql-suites\python-security-extended.qls` |
| Docker CLI | `C:\Program Files\Docker\Docker\resources\bin\docker.exe`，已加入用户 PATH |
| Docker Desktop | 运行中；Linux containers；WSL 数据在 `D:\Docker\wsl` |
| WSL Ubuntu | 存在，但当前主流程可不用手动开 Ubuntu |
| 8030 仓库 | `D:\Gitproject\nuaa\_work\repos\LLM-Safe-Code-Gen` |
| PDDR 原始数据 | `D:\Gitproject\nuaa\PDDR\data\raw` |
| Rethink 测试（仓库副本） | `D:\Gitproject\nuaa\_work\repos\RethinkSecCodeEval` |
| DeepSeek API | 尚未设置 `DEEPSEEK_API_KEY` |

## 检查命令

在重开 VSCode 终端后：

```powershell
codeql version
docker version
docker info --format "{{.OSType}}"
python scripts/check_env.py
```

## 已知注意

- CodeQL 和 Docker 都已加入**用户 PATH**；旧终端可能还没刷新，需要重开 VSCode 终端。
- Docker Desktop 需保持运行；如果重启电脑，可能需要手动启动。
- Rethink 功能测试必须在 Docker 的 Linux 容器里跑；不要直接在 Windows 主机执行生成代码。
- Docker 的程序本体仍在 `C:\Program Files\Docker`（约 3.95 GB）；镜像/容器数据已迁到 `D:\Docker\wsl`。
- `DEEPSEEK_API_KEY` 不要写入仓库；使用 `.env` 或用户环境变量。
