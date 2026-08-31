#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
查询桌台订单 — store_desk_orders_0/1/2
用途：按订单号、门店、桌台、状态等条件查询桌台主订单

使用方式：
  python query_桌台订单.py --order_no ZT000002607061652829
  python query_桌台订单.py --store_no 818257 --status 3
  python query_桌台订单.py --desk_name 卓铭恢复桌台 --limit 10
"""

import os
import sys
import pymysql

DB_HOST = os.environ.get("DB_HOST", "121.40.243.17")
DB_PORT = int(os.environ.get("DB_PORT", "3306"))
DB_USER = os.environ.get("DB_USER", "linjiakun")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
DB_NAME = "xczg"


def run():
    if not DB_PASSWORD:
        print("⚠️ 请设置环境变量 DB_PASSWORD")
        sys.exit(1)

    import argparse
    parser = argparse.ArgumentParser(description="查询桌台订单")
    parser.add_argument("--order_no", default="", help="订单号")
    parser.add_argument("--store_no", default="", help="门店编号")
    parser.add_argument("--desk_name", default="", help="桌台名称")
    parser.add_argument("--status", default="", help="订单状态：1待支付,3已支付,4部分退款,5全部退款,8已取消,10已关闭")
    parser.add_argument("--start_date", default="", help="开始日期，如 2026-07-06")
    parser.add_argument("--limit", type=int, default=20, help="返回条数")
    args = parser.parse_args()

    conn = pymysql.connect(
        host=DB_HOST, port=DB_PORT, user=DB_USER, password=DB_PASSWORD,
        database=DB_NAME, charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=30, read_timeout=60,
    )

    try:
        with conn.cursor() as cursor:
            conditions = []
            params = []
            if args.order_no:
                conditions.append("order_no = %s")
                params.append(args.order_no)
            if args.store_no:
                conditions.append("store_no = %s")
                params.append(args.store_no)
            if args.desk_name:
                conditions.append("desk_name LIKE %s")
                params.append(f"%{args.desk_name}%")
            if args.status:
                conditions.append("status = %s")
                params.append(args.status)
            if args.start_date:
                conditions.append("create_time >= %s")
                params.append(f"{args.start_date} 00:00:00")

            where = " AND ".join(conditions) if conditions else "1=1"

            results = []
            for suffix in ['0', '1', '2']:
                sql = f"""
                    SELECT remark, id, order_no, src_order_no, parent_no, status,
                           desk_name, desk_no, golfer_no, order_sum_money,
                           actual_pay_money, receive_pay_money, no_pay_money,
                           refund_money, pay_time, create_time, update_time
                    FROM `store_desk_orders_{suffix}`
                    WHERE {where}
                    ORDER BY create_time DESC
                    LIMIT {args.limit}
                """
                cursor.execute(sql, tuple(params))
                rows = cursor.fetchall()
                for r in rows:
                    r['table'] = f'store_desk_orders_{suffix}'
                results.extend(rows)

            results.sort(key=lambda x: x['create_time'], reverse=True)
            results = results[:args.limit]

            if not results:
                print("（无数据）")
                return

            print(f"\n查询结果（共 {len(results)} 条）：\n")
            for r in results:
                print(f"[{r['table']}] {r['order_no']}")
                print(f"  状态: {r['status']}, 桌台: {r['desk_name']}({r['desk_no']})")
                print(f"  球友: {r['golfer_no'] or '游客'}")
                print(f"  订单总额: {r['order_sum_money']}, 实收: {r['actual_pay_money']}, 应付: {r['receive_pay_money']}, 未付: {r['no_pay_money']}, 退款: {r['refund_money']}")
                print(f"  支付时间: {r['pay_time']}, 创建时间: {r['create_time']}")
                print(r)

    finally:
        conn.close()


if __name__ == "__main__":
    run()
