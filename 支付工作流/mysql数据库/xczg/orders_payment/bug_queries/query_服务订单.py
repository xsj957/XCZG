#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
查询服务订单 — store_desk_orders_serve_0/1/2
用途：查询桌台下的服务子订单（教练、陪练等）

使用方式：
  python query_服务订单.py --order_no ZT000002607061650549
  python query_服务订单.py --coach_name test_教练
  python query_服务订单.py --serve_status 3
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
    parser = argparse.ArgumentParser(description="查询服务子订单")
    parser.add_argument("--order_no", default="", help="所属订单号")
    parser.add_argument("--coach_name", default="", help="教练名称")
    parser.add_argument("--store_no", default="", help="门店编号")
    parser.add_argument("--serve_status", default="", help="服务状态")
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
            if args.coach_name:
                conditions.append("coach_name LIKE %s")
                params.append(f"%{args.coach_name}%")
            if args.store_no:
                conditions.append("store_no = %s")
                params.append(args.store_no)
            if args.serve_status:
                conditions.append("serve_status = %s")
                params.append(args.serve_status)

            where = " AND ".join(conditions) if conditions else "1=1"

            results = []
            for suffix in ['0', '1', '2']:
                sql = f"""
                    SELECT id, order_no, sub_no, coach_no, coach_name, coach_type,
                           serve_price_type, serve_time, charging_price, pause_time,
                           serve_status, refund_price, golfer_no, desk_no,
                           sub_final, first_pay_time, create_time
                    FROM `store_desk_orders_serve_{suffix}`
                    WHERE {where}
                    ORDER BY create_time DESC
                    LIMIT {args.limit}
                """
                cursor.execute(sql, tuple(params))
                rows = cursor.fetchall()
                for r in rows:
                    r['table'] = f'store_desk_orders_serve_{suffix}'
                results.extend(rows)

            results.sort(key=lambda x: x['create_time'], reverse=True)
            results = results[:args.limit]

            if not results:
                print("（无数据）")
                return

            print(f"\n服务子订单查询结果（共 {len(results)} 条）：\n")
            for r in results:
                print(f"[{r['table']}] 子订单 {r['sub_no'] or '-'}")
                print(f"  所属订单: {r['order_no']}")
                print(f"  教练: {r['coach_name']} ({r['coach_no']}), 类型: {r['coach_type']}")
                print(f"  计费方式: {r['serve_price_type']}, 服务时长: {r['serve_time']}分钟, 计费价格: {r['charging_price']}")
                print(f"  暂停: {r['pause_time']}分钟, 退款: {r['refund_price']}, 状态: {r['serve_status']}")
                print(f"  创建时间: {r['create_time']}")
                print()

    finally:
        conn.close()


if __name__ == "__main__":
    run()
