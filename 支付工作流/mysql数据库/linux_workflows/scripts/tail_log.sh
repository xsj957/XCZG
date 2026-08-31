#!/bin/bash
# 实时查看日志脚本
# 用法：./tail_log.sh [日志文件路径] [关键词]

LOG_FILE="${1:-/path/to/app/logs/app.log}"
KEYWORD="${2:-}"

if [ ! -f "$LOG_FILE" ]; then
    echo "错误：日志文件不存在 - $LOG_FILE"
    echo "用法：$0 [日志文件路径] [关键词]"
    echo "示例：$0 /var/log/app.log ERROR"
    exit 1
fi

echo "========================================="
echo "  实时查看日志：$LOG_FILE"
if [ -n "$KEYWORD" ]; then
    echo "  过滤关键词：$KEYWORD"
fi
echo "========================================="
echo "按 Ctrl+C 退出"
echo ""

if [ -n "$KEYWORD" ]; then
    tail -f "$LOG_FILE" | grep --line-buffered --color=always "$KEYWORD"
else
    tail -f "$LOG_FILE"
fi
