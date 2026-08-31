#!/bin/bash
# 磁盘检查脚本
# 用法：./check_disk.sh [告警阈值%]

THRESHOLD="${1:-90}"

echo "========================================="
echo "  磁盘使用检查"
echo "  告警阈值：${THRESHOLD}%"
echo "  检查时间：$(date '+%Y-%m-%d %H:%M:%S')"
echo "========================================="
echo ""

echo "=== 磁盘分区使用 ==="
df -h | awk -v threshold="$THRESHOLD" '
NR==1 {print; next}
{
    usage=$5
    gsub(/%/, "", usage)
    if (usage+0 >= threshold+0) {
        printf "\033[31m%s\033[0m\n", $0
    } else {
        print $0
    }
}'
echo ""

echo "=== 大目录 Top 10 ==="
du -sh /* 2>/dev/null | sort -rh | head -10
echo ""

echo "=== 大于 100M 的文件 Top 20 ==="
find / -type f -size +100M -exec ls -lh {} \; 2>/dev/null | \
    awk '{print $5, $9}' | \
    sort -rh | \
    head -20
echo ""

echo "=== 大于 50M 的日志文件 ==="
find / -name "*.log" -size +50M -exec du -sh {} \; 2>/dev/null | sort -rh | head -10
echo ""

echo "=== Inode 使用 ==="
df -i | awk '
NR==1 {print; next}
{
    usage=$5
    gsub(/%/, "", usage)
    if (usage+0 >= 80) {
        printf "\033[31m%s\033[0m\n", $0
    } else {
        print $0
    }
}'
echo ""

echo "=== 已删除但未释放的文件 ==="
DELETED_COUNT=$(lsof | grep deleted | wc -l)
if [ "$DELETED_COUNT" -gt 0 ]; then
    echo "发现 $DELETED_COUNT 个已删除但未释放的文件"
    lsof | grep deleted | head -10
else
    echo "无"
fi
echo ""

echo "=== 告警总结 ==="
ALERT=0
df -h | awk 'NR>1 {print $5}' | sed 's/%//' | while read usage; do
    if [ "$usage" -ge "$THRESHOLD" ]; then
        echo "⚠️  磁盘使用率 ${usage}% 超过阈值 ${THRESHOLD}%"
        ALERT=1
    fi
done

if [ "$ALERT" -eq 0 ]; then
    echo "✅ 磁盘使用正常"
fi
