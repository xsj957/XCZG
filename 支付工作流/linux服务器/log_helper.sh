#!/bin/bash
# xczg 日志排查助手脚本
# 用法：复制到 Linux 服务器 /opt/xczg/xczg-server/logs/ 目录下执行
# chmod +x log_helper.sh
# ./log_helper.sh [命令] [参数]

LOG_DIR="/opt/xczg/xczg-server/logs"
DATE=$(date +%Y-%m-%d)

# 颜色
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

usage() {
    echo "xczg 日志排查助手"
    echo ""
    echo "用法:"
    echo "  $0 recent [N]                    # 最近 N 条 error 日志，默认 50"
    echo "  $0 follow                        # 实时追踪 error 日志"
    echo "  $0 grep <关键字> [日期]          # 按关键字搜索，默认当天"
    echo "  $0 trace <traceId> [日期]        # 按 traceId 查链路"
    echo "  $0 order <order_no> [日期]       # 按订单号查日志"
    echo "  $0 user <userId> [日期]          # 按用户ID查日志"
    echo "  $0 time <开始时间> <结束时间> [日期]  # 按时间范围查 error"
    echo "  $0 stats [日期]                  # 统计当天 ERROR 类型 Top10"
    echo "  $0 slow [N]                      # 查找慢接口（假设日志有 cost=）"
    echo ""
    echo "示例:"
    echo "  $0 order ZT0000202607061952126"
    echo "  $0 trace abc123 2026-07-06"
    echo "  $0 time '2026-07-06 14:00' '2026-07-06 14:30'"
    echo "  $0 stats 2026-07-05"
}

# 获取 error 日志文件列表
get_error_logs() {
    local d=${1:-$DATE}
    ls $LOG_DIR/supervisions-server.log.$d.*.error.log 2>/dev/null
}

# 获取所有日志文件列表
get_all_logs() {
    local d=${1:-$DATE}
    ls $LOG_DIR/supervisions-server.log.$d.*.log 2>/dev/null
}

cmd_recent() {
    local n=${1:-50}
    local log_files=$(get_error_logs)
    if [ -z "$log_files" ]; then
        echo -e "${RED}未找到当天 error 日志${NC}"
        exit 1
    fi
    echo -e "${GREEN}最近 $n 条 error 日志：${NC}"
    tail -n $n $log_files
}

cmd_follow() {
    local log_files=$(get_error_logs)
    if [ -z "$log_files" ]; then
        echo -e "${RED}未找到当天 error 日志${NC}"
        exit 1
    fi
    # 取最新的一个分片
    local latest=$(echo "$log_files" | sort | tail -1)
    echo -e "${GREEN}实时追踪: $latest${NC}"
    tail -f $latest
}

cmd_grep() {
    local keyword=$1
    local d=${2:-$DATE}
    if [ -z "$keyword" ]; then
        echo "请提供关键字"
        usage
        exit 1
    fi
    local log_files=$(get_all_logs $d)
    if [ -z "$log_files" ]; then
        echo -e "${RED}未找到 $d 的日志${NC}"
        exit 1
    fi
    echo -e "${GREEN}搜索 [$keyword] 在 $d 日志中：${NC}"
    grep --color=auto -C 2 "$keyword" $log_files
}

cmd_trace() {
    local trace_id=$1
    local d=${2:-$DATE}
    if [ -z "$trace_id" ]; then
        echo "请提供 traceId"
        exit 1
    fi
    cmd_grep "traceId=$trace_id" $d
}

cmd_order() {
    local order_no=$1
    local d=${2:-$DATE}
    if [ -z "$order_no" ]; then
        echo "请提供订单号"
        exit 1
    fi
    cmd_grep "$order_no" $d
}

cmd_user() {
    local user_id=$1
    local d=${2:-$DATE}
    if [ -z "$user_id" ]; then
        echo "请提供 userId"
        exit 1
    fi
    cmd_grep "userId=$user_id" $d
}

cmd_time() {
    local start=$1
    local end=$2
    local d=${3:-$DATE}
    if [ -z "$start" ] || [ -z "$end" ]; then
        echo "请提供开始时间和结束时间"
        echo "示例: $0 time '2026-07-06 14:00' '2026-07-06 14:30'"
        exit 1
    fi
    local log_files=$(get_error_logs $d)
    if [ -z "$log_files" ]; then
        echo -e "${RED}未找到 $d 的 error 日志${NC}"
        exit 1
    fi
    echo -e "${GREEN}$d $start ~ $end 的 error 日志：${NC}"
    awk "/$start/,/$end/" $log_files
}

cmd_stats() {
    local d=${1:-$DATE}
    local log_files=$(get_error_logs $d)
    if [ -z "$log_files" ]; then
        echo -e "${RED}未找到 $d 的 error 日志${NC}"
        exit 1
    fi
    echo -e "${GREEN}$d ERROR 类型 Top10：${NC}"
    grep -oP '(?<=\b)[A-Za-z]+Exception(?=:|\b)' $log_files | sort | uniq -c | sort -rn | head -10
    echo ""
    echo -e "${GREEN}$d ERROR 总数：${NC}"
    grep -c "ERROR" $log_files
}

cmd_slow() {
    local n=${1:-20}
    local d=$DATE
    local log_files=$(get_all_logs $d)
    if [ -z "$log_files" ]; then
        echo -e "${RED}未找到 $d 的日志${NC}"
        exit 1
    fi
    echo -e "${GREEN}$d 最慢的 $n 条接口调用（需日志包含 cost=）：${NC}"
    grep -oP 'cost=\d+' $log_files | sed 's/cost=//' | sort -n | tail -$n
}

# 主入口
case "$1" in
    recent)
        cmd_recent $2
        ;;
    follow)
        cmd_follow
        ;;
    grep)
        cmd_grep $2 $3
        ;;
    trace)
        cmd_trace $2 $3
        ;;
    order)
        cmd_order $2 $3
        ;;
    user)
        cmd_user $2 $3
        ;;
    time)
        cmd_time "$2" "$3" $4
        ;;
    stats)
        cmd_stats $2
        ;;
    slow)
        cmd_slow $2
        ;;
    *)
        usage
        ;;
esac
