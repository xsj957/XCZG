#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
查询支付/退款订单 — pay_order / pay_refund
用途：查询订单在支付中心侧的数据，确认支付状态、退款状态、回调通知

使用方式：
  python query_支付退款.py --order_no ZT000002607061652829-1
  python query_支付退款.py --pay_order_id 6836
  python query_支付退款.py --channel_order_no WXO-P-P202412031926011
"""

import os
import sys
import pymysql

DB_HOST = os.environ.get("DB_HOST", "121.40.243.17")
DB_PORT = int(os.environ.get("DB_PORT", "3306"))
DB_USER = os.environ.get("DB_USER", "linjiakun")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
DB_NAME = "xczg"


def format_money_fen(fen):
    """分转元"""
    if fen is None:
        return "-"
    return f"{int(fen) / 100:.2f}"


def run():
    if not DB_PASSWORD:
        print("⚠️ 请设置环境变量 DB_PASSWORD")
        sys.exit(1)

    import argparse
    parser = argparse.ArgumentParser(description="查询支付/退款订单")
    parser.add_argument("--order_no", default="", help="商户订单号")
    parser.add_argument("--pay_order_id", type=int, default=0, help="pay_order 表 id")
    parser.add_argument("--channel_order_no", default="", help="渠道订单号")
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
            # 1. 查询 pay_order
            conditions = []
            params = []
            if args.order_no:
                conditions.append("merchant_order_id = %s")
                params.append(args.order_no)
            if args.pay_order_id:
                conditions.append("id = %s")
                params.append(args.pay_order_id)
            if args.channel_order_no:
                conditions.append("channel_order_no = %s")
                params.append(args.channel_order_no)

            where = " AND ".join(conditions) if conditions else "1=1"
            sql = f"""
                SELECT id, no, merchant_order_id, subject, channel_code, price,
                       status, refund_price, channel_order_no, success_time,
                       extension_id, create_time, update_time
                FROM `pay_order`
                WHERE {where}
                ORDER BY create_time DESC
                LIMIT {args.limit}
            """
            cursor.execute(sql, tuple(params))
            pay_orders = cursor.fetchall()

            print(f"\n=== pay_order 支付订单（{len(pay_orders)} 条）===")
            if not pay_orders:
                print("  （无数据）")
            else:
                for po in pay_orders:
                    print(f"\n  pay_order_id: {po['id']}, 订单号: {po['no']}")
                    print(f"  商户订单号: {po['merchant_order_id']}")
                    print(f"  商品: {po['subject']}, 渠道: {po['channel_code']}")
                    print(f"  支付金额: {format_money_fen(po['price'])} 元")
                    print(f"  状态: {po['status']} (0未支付 10支付成功 20已退款 30支付失败/支付关闭)")
                    print(f"  已退金额: {format_money_fen(po['refund_price'])} 元")
                    print(f"  渠道订单号: {po['channel_order_no']}")
                    print(f"  支付成功时间: {po['success_time']}")

                    # 查询扩展表
                    cursor.execute("""
                        SELECT id, no, channel_code, status, channel_notify_data
                        FROM `pay_order_extension`
                        WHERE order_id = %s
                        LIMIT 1
                    """, (po['id'],))
                    ext = cursor.fetchone()
                    if ext:
                        print(f"  扩展表: id={ext['id']}, no={ext['no']}, status={ext['status']}")

                    # 查询退款
                    cursor.execute("""
                        SELECT id, no, refund_price, status, success_time, reason
                        FROM `pay_refund`
                        WHERE order_id = %s
                        LIMIT 10
                    """, (po['id'],))
                    refunds = cursor.fetchall()
                    if refunds:
                        print(f"  退款记录 ({len(refunds)} 条):")
                        for r in refunds:
                            print(f"    [{r['status']}] {r['no']} 退 {format_money_fen(r['refund_price'])} 元, 原因: {r['reason']}, 时间: {r['success_time']}")
                    else:
                        print("  退款记录: 无")

                    # 查询通知任务
                    cursor.execute("""
                        SELECT id, type, status, notify_times, next_notify_time
                        FROM `pay_notify_task`
                        WHERE data_id = %s
                        LIMIT 5
                    """, (po['id'],))
                    notifies = cursor.fetchall()
                    if notifies:
                        print(f"  通知任务 ({len(notifies)} 条):")
                        for n in notifies:
                            print(f"    [{n['status']}] type={n['type']}, notify_times={n['notify_times']}, next={n['next_notify_time']}")
                    print()

    finally:
        conn.close()


if __name__ == "__main__":
    run()
