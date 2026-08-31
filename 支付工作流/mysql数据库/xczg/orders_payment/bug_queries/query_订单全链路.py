#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
xczg 订单全链路查询工具
用途：输入一个订单号，自动查询该订单在主表、子表、支付表、退款表中的全部记录
适用场景：订单状态异常、金额不对、支付/退款未到账时排查

支持的订单号前缀：
  - ZT 开头  → 桌台订单（含商品、服务子单）
  - CZ 开头  → 储值订单
  - SPO 开头 → 台外商品订单

使用方式：
  python query_订单全链路.py --order_no ZT000002607061652829-1
  python query_订单全链路.py --order_no CZ202606231441444612
  python query_订单全链路.py --order_no ZT000002607061652829 --with-pay  # 同时查支付

环境变量：
  set DB_PASSWORD=你的密码
"""

import os
import sys
import pymysql
import json

DB_HOST = os.environ.get("DB_HOST", "121.40.243.17")
DB_PORT = int(os.environ.get("DB_PORT", "3306"))
DB_USER = os.environ.get("DB_USER", "linjiakun")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
DB_NAME = "xczg"


def get_conn():
    if not DB_PASSWORD:
        print("⚠️ 请先设置环境变量 DB_PASSWORD")
        sys.exit(1)
    return pymysql.connect(
        host=DB_HOST, port=DB_PORT, user=DB_USER, password=DB_PASSWORD,
        database=DB_NAME, charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=30, read_timeout=60,
    )


def safe_val(v):
    if v is None:
        return "NULL"
    if isinstance(v, (dict, list)):
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, bytes):
        return f"<bytes {len(v)}>"
    text = str(v)
    if len(text) > 80:
        text = text[:80] + "..."
    return text


def print_section(title, rows, max_rows=30):
    print(f"\n{'='*60}")
    print(f" {title} (共 {len(rows)} 条)")
    print('='*60)
    if not rows:
        print("  (无数据)")
        return
    cols = list(rows[0].keys())
    display = rows[:max_rows]
    # 表头
    print("  " + " | ".join(cols))
    print("  " + "-" * (len(" | ".join(cols)) + 4))
    for row in display:
        print("  " + " | ".join(safe_val(row.get(c)) for c in cols))
    if len(rows) > max_rows:
        print(f"  ... 仅显示前 {max_rows} 条")


def query_by_order_no(order_no, with_pay=False):
    conn = get_conn()
    try:
        with conn.cursor() as cursor:
            # 1. 桌台主订单（可能存在于 _0, _1, _2）
            for suffix in ['0', '1', '2']:
                cursor.execute(f"""
                    SELECT * FROM `store_desk_orders_{suffix}`
                    WHERE order_no = %s OR src_order_no = %s OR parent_no = %s
                    LIMIT 10
                """, (order_no, order_no, order_no))
                rows = cursor.fetchall()
                if rows:
                    print_section(f"store_desk_orders_{suffix} 桌台主订单", rows)

            # 2. 商品子订单
            for suffix in ['0', '1', '2']:
                cursor.execute(f"""
                    SELECT * FROM `store_desk_orders_product_{suffix}`
                    WHERE order_no = %s
                    LIMIT 10
                """, (order_no,))
                rows = cursor.fetchall()
                if rows:
                    print_section(f"store_desk_orders_product_{suffix} 商品子订单", rows)

            # 3. 服务子订单
            for suffix in ['0', '1', '2']:
                cursor.execute(f"""
                    SELECT * FROM `store_desk_orders_serve_{suffix}`
                    WHERE order_no = %s
                    LIMIT 10
                """, (order_no,))
                rows = cursor.fetchall()
                if rows:
                    print_section(f"store_desk_orders_serve_{suffix} 服务子订单", rows)

            # 4. 费用明细
            for suffix in ['0', '1', '2']:
                cursor.execute(f"""
                    SELECT * FROM `store_desk_orders_fee_{suffix}`
                    WHERE order_no = %s
                    LIMIT 10
                """, (order_no,))
                rows = cursor.fetchall()
                if rows:
                    print_section(f"store_desk_orders_fee_{suffix} 费用明细", rows)

            # 5. 支付管理
            for suffix in ['0', '1', '2']:
                cursor.execute(f"""
                    SELECT * FROM `store_desk_orders_payment_{suffix}`
                    WHERE order_no = %s
                    LIMIT 10
                """, (order_no,))
                rows = cursor.fetchall()
                if rows:
                    print_section(f"store_desk_orders_payment_{suffix} 订单支付明细", rows)

            # 6. 桌台记录
            for suffix in ['0', '1', '2']:
                cursor.execute(f"""
                    SELECT * FROM `store_desk_orders_desk_{suffix}`
                    WHERE order_no = %s
                    LIMIT 10
                """, (order_no,))
                rows = cursor.fetchall()
                if rows:
                    print_section(f"store_desk_orders_desk_{suffix} 桌台记录", rows)

            # 7. 球友记录
            for suffix in ['0', '1', '2']:
                cursor.execute(f"""
                    SELECT * FROM `store_desk_orders_golfer_{suffix}`
                    WHERE order_no = %s
                    LIMIT 10
                """, (order_no,))
                rows = cursor.fetchall()
                if rows:
                    print_section(f"store_desk_orders_golfer_{suffix} 球友记录", rows)

            # 8. 优惠券记录
            for suffix in ['0', '1', '2']:
                cursor.execute(f"""
                    SELECT * FROM `store_desk_orders_coupon_{suffix}`
                    WHERE order_no = %s
                    LIMIT 10
                """, (order_no,))
                rows = cursor.fetchall()
                if rows:
                    print_section(f"store_desk_orders_coupon_{suffix} 优惠券记录", rows)

            # 9. 储值订单
            cursor.execute("""
                SELECT * FROM `marketing_stored_orders`
                WHERE order_no = %s
                LIMIT 10
            """, (order_no,))
            rows = cursor.fetchall()
            if rows:
                print_section("marketing_stored_orders 储值订单", rows)
                # 储值支付明细
                cursor.execute("""
                    SELECT * FROM `marketing_stored_orders_payment`
                    WHERE order_no = %s
                    LIMIT 10
                """, (order_no,))
                print_section("marketing_stored_orders_payment 储值支付明细", cursor.fetchall())

            # 10. 订单关系（转台/并台）
            cursor.execute("""
                SELECT * FROM `store_desk_orders_relation`
                WHERE parent_no = %s OR order_no = %s
                LIMIT 10
            """, (order_no, order_no))
            rows = cursor.fetchall()
            if rows:
                print_section("store_desk_orders_relation 订单关系", rows)

            # 11. 支付订单 / 退款（可选）
            if with_pay:
                cursor.execute("""
                    SELECT * FROM `pay_order`
                    WHERE merchant_order_id = %s OR no = %s
                    LIMIT 10
                """, (order_no, order_no))
                print_section("pay_order 支付订单", cursor.fetchall())

                cursor.execute("""
                    SELECT * FROM `pay_refund`
                    WHERE merchant_order_id = %s OR merchant_refund_id = %s OR order_no = %s
                    LIMIT 10
                """, (order_no, order_no, order_no))
                print_section("pay_refund 退款订单", cursor.fetchall())

            # 12. 通知任务
            cursor.execute("""
                SELECT * FROM `pay_notify_task`
                WHERE merchant_order_id = %s
                   OR data_id IN (
                       SELECT id FROM pay_order WHERE merchant_order_id = %s OR no = %s
                   )
                LIMIT 10
            """, (order_no, order_no, order_no))
            rows = cursor.fetchall()
            if rows:
                print_section("pay_notify_task 支付通知任务", rows)

    finally:
        conn.close()


def main():
    import argparse
    parser = argparse.ArgumentParser(description="xczg 订单全链路查询")
    parser.add_argument("--order_no", required=True, help="订单号（如 ZT000002607061652829-1）")
    parser.add_argument("--with-pay", action="store_true", help="同时查询支付/退款表")
    args = parser.parse_args()

    print(f"🔍 开始查询订单: {args.order_no}")
    print(f"   连接: {DB_HOST}:{DB_PORT}/{DB_NAME}")
    query_by_order_no(args.order_no, args.with_pay)


if __name__ == "__main__":
    main()
