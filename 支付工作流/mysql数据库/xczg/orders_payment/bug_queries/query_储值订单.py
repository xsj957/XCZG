#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
查询储值订单 — marketing_stored_orders
用途：查询会员储值充值订单（CZ 开头）

使用方式：
  python query_储值订单.py --order_no CZ202606231441444612
  python query_储值订单.py --golfer_name zcy
  python query_储值订单.py --store_no 143282 --status 2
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
    parser = argparse.ArgumentParser(description="查询储值订单")
    parser.add_argument("--order_no", default="", help="储值订单号")
    parser.add_argument("--golfer_no", default="", help="球友编号")
    parser.add_argument("--store_no", default="", help="门店编号")
    parser.add_argument("--status", default="", help="状态 1待支付 2已支付 3部分支付 4全部退款")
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
            if args.golfer_no:
                conditions.append("golfer_no = %s")
                params.append(args.golfer_no)
            if args.store_no:
                conditions.append("store_no = %s")
                params.append(args.store_no)
            if args.status:
                conditions.append("status = %s")
                params.append(args.status)

            where = " AND ".join(conditions) if conditions else "1=1"

            sql = f"""
                SELECT id, order_no, golfer_no, stored_name, stored_no,
                       recharge_type, stored_type, pay_money, stored_price,
                       give_price, tfk_given_price, stored_balance, real_pay_price,
                       status, pay_time, refund_price, refund_time, cashier, create_time
                FROM `marketing_stored_orders`
                WHERE {where}
                ORDER BY create_time DESC
                LIMIT {args.limit}
            """
            cursor.execute(sql, tuple(params))
            rows = cursor.fetchall()

            if not rows:
                print("（无数据）")
                return

            print(f"\n储值订单查询结果（共 {len(rows)} 条）：\n")
            for r in rows:
                print(f"订单号: {r['order_no']}")
                print(f"  球友: {r['golfer_no']}")
                print(f"  储值名称: {r['stored_name']} ({r['stored_no']})")
                print(f"  充值方式: {r['recharge_type']}, 储值类型: {r['stored_type']}")
                print(f"  订单金额: {r['pay_money']}, 储值金额: {r['stored_price']}, 实收: {r['real_pay_price']}")
                print(f"  通用赠送: {r['give_price']}, 台费赠送: {r['tfk_given_price']}, 储值后余额: {r['stored_balance']}")
                print(f"  状态: {r['status']}, 支付时间: {r['pay_time']}, 退款金额: {r['refund_price']}")
                print(f"  创建时间: {r['create_time']}")
                print()

                # 查询支付明细
                cursor.execute("""
                    SELECT id, pay_price, pay_type, pay_order_id, pay_time, payment_status, refund_price
                    FROM `marketing_stored_orders_payment`
                    WHERE order_no = %s
                    LIMIT 10
                """, (r['order_no'],))
                payments = cursor.fetchall()
                if payments:
                    print("  支付明细:")
                    for p in payments:
                        print(f"    [{p['payment_status']}] {p['pay_type']} {p['pay_price']} (pay_order_id={p['pay_order_id']})")
                print()

    finally:
        conn.close()


if __name__ == "__main__":
    run()
