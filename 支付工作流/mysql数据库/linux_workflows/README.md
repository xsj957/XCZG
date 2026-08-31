# Linux 服务器日志排查工作流

> 本目录用于测试人员排查项目服务器日志信息，包含常用 Linux 命令和排查流程。

## 目录结构

```
linux_workflows/
├── README.md                    ← 本文件（工作流说明）
├── commands/                    ← 常用 Linux 命令速查
│   ├── 01_文件操作.md           ← 文件/目录操作命令
│   ├── 02_日志查看.md           ← 日志查看与分析命令
│   ├── 03_进程管理.md           ← 进程/服务管理命令
│   ├── 04_网络诊断.md           ← 网络相关命令
│   └── 05_系统监控.md           ← 系统资源监控命令
├── workflows/                   ← 排查工作流
│   ├── 服务启动失败排查.md      ← 服务无法启动的排查流程
│   ├── 接口超时排查.md          ← API 接口超时排查
│   ├── 内存溢出排查.md          ← OOM/内存泄漏排查
│   └── 磁盘满排查.md            ← 磁盘空间满排查
└── scripts/                     ← 实用脚本
    ├── tail_log.sh              ← 实时查看日志脚本
    ├── find_error.sh            ← 查找错误日志脚本
    └── check_disk.sh            ← 磁盘检查脚本
```

## 快速开始

### 1. 连接服务器
```bash
ssh user@server_ip -p 22
```

### 2. 查看应用日志
```bash
tail -f /path/to/app/logs/error.log
tail -n 100 /path/to/app/logs/error.log
grep -i "error" /path/to/app/logs/error.log
```

### 3. 检查服务状态
```bash
ps -ef | grep java
netstat -tlnp | grep 8080
systemctl status your-service
```

## 常用排查场景

| 场景 | 命令/流程 |
|------|----------|
| 服务启动失败 | 查看 nohup.out 或 error.log，检查端口占用 |
| 接口响应慢 | tail -f 实时日志 + top 看 CPU/内存 |
| 内存溢出 | 查看 OutOfMemoryError 日志 + jmap 导出堆栈 |
| 磁盘满 | df -h + du -sh * 找大文件 |
| 网络不通 | ping + telnet + curl 测试 |

详细排查流程请查看 workflows/ 目录。

## 注意事项

1. **生产环境谨慎操作**：删除文件前确认路径，避免误删
2. **日志备份**：重要日志先备份再清理
3. **权限问题**：使用 sudo 时需要确认权限
4. **性能影响**：避免在大日志文件上频繁执行 grep/awk
