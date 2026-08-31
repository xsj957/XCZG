#!/bin/bash
# 查找错误日志脚本
# 用法：./find_error.sh [日志目录] [时间范围] [关键词]

LOG_DIR="${1:-/path/to/app/logs}"
HOURS="${2:-24}"
KEYWORDS="${3:-ERROR|Exception|WARN}"

echo "========================================="
echo "  查找错误日志"
echo "  目录：$LOG_DIR"
echo "  时间范围：最近 ${HOURS} 小时"
echo "  关键词：$KEYWORDS"
echo "========================================="
echo ""

echo "=== 最近修改的日志文件 ==="
find "$LOG_DIR" -name "*.log" -mmin -$((HOURS * 60)) -exec ls -lht {} \; 2>/dev/null | head -20
echo ""

echo "=== 错误内容 ==="
find "$LOG_DIR" -name "*.log" -mmin -$((HOURS * 60)) -exec grep -Hn -E "$KEYWORDS" {} \; 2>/dev/null | head -100
echo ""

echo "=== 错误统计 ==="
find "$LOG_DIR" -name "*.log" -mmin -$((HOURS * 60)) -exec grep -E "$KEYWORDS" {} \; 2>/dev/null | wc -l
echo "  条错误日志"
echo ""

echo "=== 错误类型分布 Top 20 ==="
find "$LOG_DIR" -name "*.log" -mmin -$((HOURS * 60)) -exec grep -E "$KEYWORDS" {} \; 2>/dev/null | \
    awk -F':' '{print $NF}' | \
    sed 's/^[[:space:]]*//' | \
    sort | \
    uniq -c | \
    sort -rn | \
    head -20
