#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
xczg 数据库查询工具 — 日常排查 Bug / 验证数据
用途：快速执行只读 SQL 查询，输出结果到终端或保存为文件
特点：只允许 SELECT / SHOW / DESCRIBE / EXPLAIN，禁止 INSERT / DELETE / UPDATE

使用方式：
  方式一（交互式，直接写SQL）：
    python db_query.py --sql "SELECT * FROM pay_order WHERE id = 123"

  方式二（指定SQL文件）：
    python db_query.py --file sql_scripts/查支付订单.sql

  方式三（预设查询，按编号）：
    python db_query.py --preset pay_status        # 查支付状态分布
    python db_query.py --preset order_by_store     # 查门店订单量
    python db_query.py --list-presets              # 列出所有预设查询

  方式四（导出为CSV）：
    python db_query.py --sql "SELECT id,status FROM pay_order LIMIT 10" --csv output.csv

依赖：
    pip install pymysql
"""

import os
import sys
import re
import argparse
import csv
import pymysql
from datetime import datetime

# ─── 连接配置 ──────────────────────────────────────────────────
# 默认从环境变量读取，也可通过命令行覆盖
DEFAULT_HOST = os.environ.get("DB_HOST", "121.40.243.17")
DEFAULT_PORT = int(os.environ.get("DB_PORT", "3306"))
DEFAULT_USER = os.environ.get("DB_USER", "linjiakun")
DEFAULT_PASSWORD = os.environ.get("DB_PASSWORD", "")
DEFAULT_DATABASE = os.environ.get("DB_NAME", "xczg")


# ─── 安全检查 ──────────────────────────────────────────────────
FORBIDDEN_KEYWORDS = [
    "INSERT", "UPDATE", "DELETE", "DROP", "ALTER",
    "CREATE", "TRUNCATE", "REPLACE", "GRANT", "REVOKE",
    "LOAD_DATA", "RENAME", "LOCK", "UNLOCK",
]

ALLOWED_STARTS = ["SELECT", "SHOW", "DESCRIBE", "DESC", "EXPLAIN", "WITH"]


def is_safe_sql(sql):
    """检查 SQL 是否为只读操作"""
    sql_upper = sql.upper().strip()
    # 去掉注释
    sql_upper = re.sub(r'--.*$', '', sql_upper)
    sql_upper = re.sub(r'/\*.*?\*/', '', sql_upper, flags=re.DOTALL)
    sql_upper = sql_upper.strip()

    # 检查是否以允许的关键字开头
    first_word = sql_upper.split()[0] if sql_upper.split() else ""
    if first_word not in ALLOWED_STARTS:
        return False, f"SQL 必须以 {ALLOWED_STARTS} 开头，当前开头: {first_word}"

    # 检查是否包含禁止的关键字
    for kw in FORBIDDEN_KEYWORDS:
        # 用正则匹配独立关键字（避免误匹配如 SELECTED 中的 SELECT）
        pattern = r'\b' + kw + r'\b'
        if re.search(pattern, sql_upper):
            # WITH ... SELECT 子查询中可能出现，允许 WITH 开头的
            if first_word == "WITH" and kw == "SELECT":
                continue
            return False, f"SQL 包含禁止的关键字: {kw}"

    return True, "安全"


# ─── 预设查询 ──────────────────────────────────────────────────
PRESETS = {
    # ─── 支付相关 ───
    "pay_status": {
        "desc": "支付订单状态分布统计",
        "sql": "SELECT status, COUNT(*) AS cnt, SUM(price)/100 AS total_yuan FROM pay_order GROUP BY status ORDER BY cnt DESC",
    },
    "pay_recent": {
        "desc": "最近10条支付订单",
        "sql": "SELECT id, merchant_order_id, status, price/100 AS price_yuan, channel_code, create_time, update_time FROM pay_order ORDER BY create_time DESC LIMIT 10",
    },
    "pay_by_channel": {
        "desc": "按支付渠道统计订单量",
        "sql": "SELECT channel_code, COUNT(*) AS cnt, SUM(price)/100 AS total_yuan FROM pay_order GROUP BY channel_code ORDER BY cnt DESC",
    },
    "pay_fail": {
        "desc": "支付未成功的订单（最近20条）",
        "sql": "SELECT id, merchant_order_id, status, price/100 AS price_yuan, channel_code, create_time FROM pay_order WHERE status != 10 ORDER BY create_time DESC LIMIT 20",
    },
    "refund_status": {
        "desc": "退款订单状态分布",
        "sql": "SELECT status, COUNT(*) AS cnt, SUM(refund_price)/100 AS total_yuan FROM pay_refund GROUP BY status ORDER BY cnt DESC",
    },
    "refund_recent": {
        "desc": "最近10条退款记录",
        "sql": "SELECT id, merchant_order_id, status, refund_price/100 AS refund_yuan, channel_code, create_time FROM pay_refund ORDER BY create_time DESC LIMIT 10",
    },
    "notify_fail": {
        "desc": "支付通知未成功的记录",
        "sql": "SELECT id, data_id, status, notify_times, next_notify_time, merchant_order_id FROM pay_notify_task WHERE status != 10 ORDER BY next_notify_time DESC LIMIT 20",
    },

    # ─── 门店桌台相关 ───
    "order_by_store": {
        "desc": "各门店桌台订单量统计",
        "sql": "SELECT store_no, COUNT(*) AS cnt, SUM(order_sum_money) AS total_money FROM store_desk_orders_0 GROUP BY store_no ORDER BY cnt DESC LIMIT 20",
    },
    "desk_status": {
        "desc": "各门店桌台状态统计",
        "sql": "SELECT store_no, desk_status, COUNT(*) AS cnt FROM store_desk GROUP BY store_no, desk_status ORDER BY store_no, cnt DESC",
    },
    "order_recent": {
        "desc": "最近10条桌台订单",
        "sql": "SELECT id, order_no, store_no, desk_no, status, order_sum_money, actual_pay_money, create_time FROM store_desk_orders_0 ORDER BY create_time DESC LIMIT 10",
    },
    "order_pending": {
        "desc": "待支付桌台订单（最近20条）",
        "sql": "SELECT id, order_no, store_no, desk_name, desk_no, order_sum_money, create_time FROM store_desk_orders_0 WHERE status = '1' ORDER BY create_time DESC LIMIT 20",
    },
    "order_by_status": {
        "desc": "桌台订单状态分布",
        "sql": "SELECT status, COUNT(*) AS cnt FROM store_desk_orders_0 GROUP BY status ORDER BY cnt DESC",
    },
    "order_pay_channel": {
        "desc": "桌台订单支付方式分布",
        "sql": "SELECT pay_type, COUNT(*) AS cnt, SUM(payment_price) AS total FROM store_desk_orders_payment_0 WHERE payment_status = 'success' GROUP BY pay_type ORDER BY cnt DESC",
    },

    # ─── 球友会员 ───
    "golfer_count": {
        "desc": "各门店球友数量",
        "sql": "SELECT store_no, COUNT(*) AS cnt FROM store_golfer GROUP BY store_no ORDER BY cnt DESC",
    },
    "golfer_stored": {
        "desc": "有储值余额的球友TOP10",
        "sql": "SELECT id, golfer_name, golfer_mobile, balance, store_no FROM store_golfer WHERE balance > 0 ORDER BY balance DESC LIMIT 10",
    },

    # ─── 商品/服务订单 ───
    "product_recent": {
        "desc": "最近10条商品子订单",
        "sql": "SELECT id, order_no, product_name, product_num, product_price, sub_final, create_time FROM store_desk_orders_product_0 ORDER BY create_time DESC LIMIT 10",
    },
    "serve_recent": {
        "desc": "最近10条服务子订单",
        "sql": "SELECT id, order_no, coach_name, serve_time, charging_price, sub_final, create_time FROM store_desk_orders_serve_0 ORDER BY create_time DESC LIMIT 10",
    },

    # ─── 储值订单 ───
    "stored_recent": {
        "desc": "最近10条储值订单",
        "sql": "SELECT id, order_no, store_no, golfer_no, stored_name, pay_money, status, create_time FROM marketing_stored_orders ORDER BY create_time DESC LIMIT 10",
    },

    # ─── 营收统计 ───
    "revenue_today": {
        "desc": "昨日营收汇总(按收入类型)",
        "sql": "SELECT type, CASE type WHEN 1 THEN '台费' WHEN 2 THEN '商品' WHEN 3 THEN '服务' WHEN 4 THEN '储值' ELSE '其他' END AS type_name, SUM(income) AS income, SUM(receive) AS receive, SUM(refund) AS refund, SUM(discount) AS discount FROM store_statistics_items WHERE statistics_day = DATE_SUB(CURDATE(), INTERVAL 1 DAY) GROUP BY type",
    },
    "revenue_top_stores": {
        "desc": "昨日门店收入TOP10",
        "sql": "SELECT store_no, SUM(income) AS income, SUM(receive) AS receive, SUM(refund) AS refund FROM store_statistics_items WHERE statistics_day = DATE_SUB(CURDATE(), INTERVAL 1 DAY) GROUP BY store_no ORDER BY income DESC LIMIT 10",
    },
    "stored_balance_top": {
        "desc": "门店储值余额TOP10",
        "sql": "SELECT store_no, SUM(balance) AS czk_balance, SUM(balance_defeka) AS tfk_balance FROM store_golfer GROUP BY store_no ORDER BY czk_balance DESC LIMIT 10",
    },

    # ─── 营销相关 ───
    "coupon_stats": {
        "desc": "优惠券使用统计",
        "sql": "SELECT status, COUNT(*) AS cnt FROM marketing_coupon_golfer GROUP BY status ORDER BY cnt DESC",
    },
    "group_buy_stats": {
        "desc": "团购核销统计",
        "sql": "SELECT status, COUNT(*) AS cnt FROM marketing_group_buying_record GROUP BY status ORDER BY cnt DESC",
    },

    # ─── 系统运维 ───
    "login_recent": {
        "desc": "最近10条登录日志",
        "sql": "SELECT id, username, login_type, result, user_ip, create_time FROM system_login_log ORDER BY create_time DESC LIMIT 10",
    },
    "api_error": {
        "desc": "最近10条API异常日志",
        "sql": "SELECT id, user_id, application_name, request_method, request_url, exception_name, create_time FROM infra_api_error_log ORDER BY create_time DESC LIMIT 10",
    },
    "table_sizes": {
        "desc": "各表数据量TOP20",
        "sql": "SELECT TABLE_NAME, TABLE_ROWS, ROUND(DATA_LENGTH/1024/1024, 2) AS data_MB, ROUND(INDEX_LENGTH/1024/1024, 2) AS idx_MB FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_SCHEMA = 'xczg' ORDER BY DATA_LENGTH DESC LIMIT 20",
    },
}


# ─── 执行查询 ──────────────────────────────────────────────────
def run_query(host, port, user, password, database, sql, output_csv=None):
    """执行一条只读 SQL，返回结果"""
    safe, msg = is_safe_sql(sql)
    if not safe:
        print(f"⚠️ 安全检查失败: {msg}")
        print("本工具只允许 SELECT / SHOW / DESCRIBE / EXPLAIN 查询，禁止任何写入操作")
        return None

    conn = pymysql.connect(
        host=host, port=port, user=user, password=password,
        database=database, charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=30, read_timeout=60,
    )

    try:
        with conn.cursor() as cursor:
            cursor.execute(sql)
            rows = cursor.fetchall()
            col_names = [desc[0] for desc in cursor.description] if cursor.description else []

            if output_csv and rows:
                with open(output_csv, "w", newline="", encoding="utf-8-sig") as f:
                    writer = csv.DictWriter(f, fieldnames=col_names)
                    writer.writeheader()
                    writer.writerows(rows)
                print(f"✅ 已导出 {len(rows)} 行到 {output_csv}")

            return rows, col_names

    finally:
        conn.close()


def print_results(rows, col_names):
    """格式化打印查询结果"""
    if not rows:
        print("（无数据）")
        return

    # 计算每列宽度
    widths = {}
    for col in col_names:
        widths[col] = max(
            len(str(col)),
            max(len(str(row.get(col, "NULL"))) for row in rows[:50])  # 最多看50行算宽度
        )
        widths[col] = min(widths[col], 50)  # 最大列宽50

    # 打印表头
    header = " | ".join(str(col).ljust(widths[col]) for col in col_names)
    sep = "-+-".join("-" * widths[col] for col in col_names)
    print(f"\n{header}")
    print(sep)

    # 打印数据行（最多50行）
    display_rows = rows[:50]
    for row in display_rows:
        line = " | ".join(
            str(row.get(col, "NULL"))[:widths[col]].ljust(widths[col])
            for col in col_names
        )
        print(line)

    if len(rows) > 50:
        print(f"\n... 共 {len(rows)} 行，仅显示前 50 行")

    print(f"\n共 {len(rows)} 行, {len(col_names)} 列")


# ─── 主入口 ──────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(
        description="xczg 数据库只读查询工具（Bug排查/数据验证专用）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例：
  python db_query.py --sql "SELECT * FROM pay_order WHERE id = 1"
  python db_query.py --preset pay_status
  python db_query.py --file sql_scripts/查支付订单.sql --csv result.csv
  python db_query.py --list-presets
        """,
    )
    parser.add_argument("--host", default=DEFAULT_HOST, help="MySQL主机")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="MySQL端口")
    parser.add_argument("--user", default=DEFAULT_USER, help="MySQL用户名")
    parser.add_argument("--password", default=DEFAULT_PASSWORD, help="MySQL密码（建议用环境变量DB_PASSWORD）")
    parser.add_argument("--database", default=DEFAULT_DATABASE, help="数据库名")
    parser.add_argument("--sql", default="", help="直接执行的SQL语句")
    parser.add_argument("--file", default="", help="SQL文件路径")
    parser.add_argument("--preset", default="", help="预设查询名称")
    parser.add_argument("--list-presets", action="store_true", help="列出所有预设查询")
    parser.add_argument("--csv", default="", help="导出结果为CSV文件")
    parser.add_argument("--save-sql", default="", help="将当前SQL保存为文件")

    args = parser.parse_args()

    if args.list_presets:
        print("\n可用的预设查询：\n")
        for name, info in PRESETS.items():
            print(f"  {name:20s}  {info['desc']}")
            print(f"  {'':20s}  SQL: {info['sql'][:80]}...")
            print()
        return

    # 确定 SQL 来源
    sql = ""
    if args.sql:
        sql = args.sql
    elif args.file:
        try:
            with open(args.file, "r", encoding="utf-8") as f:
                sql = f.read().strip()
            print(f"📂 已读取SQL文件: {args.file}")
        except FileNotFoundError:
            print(f"❌ 文件不存在: {args.file}")
            sys.exit(1)
    elif args.preset:
        if args.preset in PRESETS:
            sql = PRESETS[args.preset]["sql"]
            print(f"📋 预设查询: {args.preset} — {PRESETS[args.preset]['desc']}")
        else:
            print(f"❌ 预设不存在: {args.preset}")
            print(f"可用预设: {', '.join(PRESETS.keys())}")
            sys.exit(1)
    else:
        print("❌ 请指定查询方式: --sql / --file / --preset")
        sys.exit(1)

    # 保存 SQL 到文件
    if args.save_sql:
        with open(args.save_sql, "w", encoding="utf-8") as f:
            f.write(sql)
        print(f"💾 SQL已保存: {args.save_sql}")

    # 执行查询
    print(f"🔗 连接 {args.host}:{args.port}/{args.database} ...")
    result = run_query(args.host, args.port, args.user, args.password, args.database, sql, args.csv)

    if result:
        rows, col_names = result
        print_results(rows, col_names)


if __name__ == "__main__":
    main()
