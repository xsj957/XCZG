#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
营收统计查询 — 商户后台「运营分析」对应数据
用途：按门店+日期查询实际应收、收款、退款、余额消费、储值统计等

使用方式：
  python bug_queries/query_营收统计.py --store_no 732739 --date 2026-07-06
  python bug_queries/query_营收统计.py --store_no 732739 --start_date 2026-07-01 --end_date 2026-07-06
  python bug_queries/query_营收统计.py --merchant_no MI000026040120548192 --date 2026-07-06
"""

import os
import sys
import json
import pymysql
from decimal import Decimal

DB_HOST = os.environ.get("DB_HOST", "121.40.243.17")
DB_PORT = int(os.environ.get("DB_PORT", "3306"))
DB_USER = os.environ.get("DB_USER", "linjiakun")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
DB_NAME = "xczg"


def json_serial(obj):
    if isinstance(obj, Decimal):
        return float(obj)
    if isinstance(obj, (bytes, bytearray)):
        return obj.decode('utf-8', errors='ignore')
    raise TypeError(f"Type {type(obj)} not serializable")


def query_revenue(cursor, store_no, date_str):
    """查询单日期营收总览（对应 store_statistics_finance + store_statistics_items）"""
    print(f"\n{'='*60}")
    print(f"📊 门店 {store_no}  日期 {date_str} 营收统计")
    print('='*60)

    # 1. 营收明细（按收入类型：台费/商品/服务/储值）
    cursor.execute("""
        SELECT type, SUM(income) AS income, SUM(refund) AS refund,
               SUM(receive) AS receive, SUM(discount) AS discount
        FROM store_statistics_items
        WHERE store_no = %s AND statistics_day = %s
        GROUP BY type
    """, (store_no, date_str))
    rows = cursor.fetchall()

    type_map = {1: '台费', 2: '商品', 3: '服务', 4: '储值', 5: '类型5(待确认)'}
    print("\n【收入分布】")
    total_income = Decimal('0')
    total_refund = Decimal('0')
    total_receive = Decimal('0')
    total_discount = Decimal('0')
    for r in rows:
        t = type_map.get(int(r['type']), f"类型{r['type']}")
        print(f"  {t:6s}: 收入={r['income'] or 0:>10.2f}  应收={r['receive'] or 0:>10.2f}  "
              f"退款={r['refund'] or 0:>10.2f}  优惠={r['discount'] or 0:>10.2f}")
        total_income += r['income'] or 0
        total_refund += r['refund'] or 0
        total_receive += r['receive'] or 0
        total_discount += r['discount'] or 0
    print(f"  {'合计':6s}: 收入={total_income:>10.2f}  应收={total_receive:>10.2f}  "
          f"退款={total_refund:>10.2f}  优惠={total_discount:>10.2f}")

    # 2. 支付渠道统计
    cursor.execute("""
        SELECT statistics_data FROM store_statistics_finance
        WHERE store_no = %s AND statistics_day = %s
        LIMIT 1
    """, (store_no, date_str))
    row = cursor.fetchone()
    if row and row['statistics_data']:
        data = json.loads(row['statistics_data'])
        print("\n【收款分布（按支付渠道）】")
        channels = []
        for k, v in data.items():
            if k.endswith(('_num', '_coupon', '_refund')) or k in ('app10', 'app_refund10'):
                continue
            channels.append((k, float(v or 0)))
        channels.sort(key=lambda x: x[1], reverse=True)
        total_channel = sum(v for _, v in channels)
        for name, amount in channels:
            if amount == 0:
                continue
            cnt = data.get(f'{name}_num', 0)
            refund = data.get(f'{name}_refund', 0)
            print(f"  {name:12s}: {amount:>10.2f}  笔数={cnt}  退款={refund}")
        print(f"  {'合计':12s}: {total_channel:>10.2f}")

    # 3. 储值统计
    cursor.execute("""
        SELECT stored_price, send_price, used_price, remain_price,
               desk_price, desk_send_price, desk_used_price, desk_remain_price,
               refund_price, czk_refund_price, desk_refund_price,
               czk_give_refund_price, desk_give_refund_price
        FROM store_statistics_stored
        WHERE store_no = %s AND statistics_day = %s
        LIMIT 1
    """, (store_no, date_str))
    row = cursor.fetchone()
    if row:
        print("\n【储值统计】")
        print(f"  通用卡: 储值={row['stored_price'] or 0:.2f}  赠送={row['send_price'] or 0:.2f}  "
              f"消费={row['used_price'] or 0:.2f}  剩余={row['remain_price'] or 0:.2f}  退款={row['czk_refund_price'] or 0:.2f}")
        print(f"  台费卡: 储值={row['desk_price'] or 0:.2f}  赠送={row['desk_send_price'] or 0:.2f}  "
              f"消费={row['desk_used_price'] or 0:.2f}  剩余={row['desk_remain_price'] or 0:.2f}  退款={row['desk_refund_price'] or 0:.2f}")

    # 4. 营业账单统计
    cursor.execute("""
        SELECT desk_total_amount, product_total_amount, service_total_amount,
               prepaid_total_amount, payment_count
        FROM store_statistics_bill
        WHERE store_no = %s AND statistics_day = %s AND statistics_type = 1
        LIMIT 1
    """, (store_no, date_str))
    row = cursor.fetchone()
    if row:
        print("\n【营业账单】")
        print(f"  桌台账单={row['desk_total_amount'] or 0:.2f}  商品账单={row['product_total_amount'] or 0:.2f}  "
              f"服务账单={row['service_total_amount'] or 0:.2f}  储值账单={row['prepaid_total_amount'] or 0:.2f}  "
              f"支付订单数={row['payment_count']}")


def query_range(cursor, store_no, start_date, end_date):
    """日期范围汇总"""
    print(f"\n{'='*60}")
    print(f"📊 门店 {store_no}  {start_date} ~ {end_date} 营收汇总")
    print('='*60)

    cursor.execute("""
        SELECT type, SUM(income) AS income, SUM(refund) AS refund,
               SUM(receive) AS receive, SUM(discount) AS discount
        FROM store_statistics_items
        WHERE store_no = %s AND statistics_day BETWEEN %s AND %s
        GROUP BY type
    """, (store_no, start_date, end_date))
    rows = cursor.fetchall()

    type_map = {1: '台费', 2: '商品', 3: '服务', 4: '储值', 5: '类型5(待确认)'}
    print("\n【收入分布】")
    total_income = Decimal('0')
    total_refund = Decimal('0')
    total_receive = Decimal('0')
    total_discount = Decimal('0')
    for r in rows:
        t = type_map.get(int(r['type']), f"类型{r['type']}")
        print(f"  {t:6s}: 收入={r['income'] or 0:>10.2f}  应收={r['receive'] or 0:>10.2f}  "
              f"退款={r['refund'] or 0:>10.2f}  优惠={r['discount'] or 0:>10.2f}")
        total_income += r['income'] or 0
        total_refund += r['refund'] or 0
        total_receive += r['receive'] or 0
        total_discount += r['discount'] or 0
    print(f"  {'合计':6s}: 收入={total_income:>10.2f}  应收={total_receive:>10.2f}  "
          f"退款={total_refund:>10.2f}  优惠={total_discount:>10.2f}")

    cursor.execute("""
        SELECT SUM(stored_price) AS czk_recharge, SUM(send_price) AS czk_gift,
               SUM(used_price) AS czk_used, SUM(remain_price) AS czk_remain,
               SUM(desk_price) AS tfk_recharge, SUM(desk_send_price) AS tfk_gift,
               SUM(desk_used_price) AS tfk_used, SUM(desk_remain_price) AS tfk_remain
        FROM store_statistics_stored
        WHERE store_no = %s AND statistics_day BETWEEN %s AND %s AND statistics_periods = 'day'
    """, (store_no, start_date, end_date))
    row = cursor.fetchone()
    if row:
        print("\n【储值汇总】")
        print(f"  通用卡: 充值={row['czk_recharge'] or 0:.2f}  赠送={row['czk_gift'] or 0:.2f}  "
              f"消费={row['czk_used'] or 0:.2f}  剩余={row['czk_remain'] or 0:.2f}")
        print(f"  台费卡: 充值={row['tfk_recharge'] or 0:.2f}  赠送={row['tfk_gift'] or 0:.2f}  "
              f"消费={row['tfk_used'] or 0:.2f}  剩余={row['tfk_remain'] or 0:.2f}")


def run():
    if not DB_PASSWORD:
        print("⚠️ 请设置环境变量 DB_PASSWORD")
        sys.exit(1)

    import argparse
    parser = argparse.ArgumentParser(description="营收统计查询")
    parser.add_argument("--store_no", default="", help="门店编号")
    parser.add_argument("--merchant_no", default="", help="商户编号")
    parser.add_argument("--date", default="", help="统计日期，如 2026-07-06")
    parser.add_argument("--start_date", default="", help="开始日期")
    parser.add_argument("--end_date", default="", help="结束日期")
    args = parser.parse_args()

    if not args.store_no and not args.merchant_no:
        print("⚠️ 请提供 --store_no 或 --merchant_no")
        sys.exit(1)

    conn = pymysql.connect(
        host=DB_HOST, port=DB_PORT, user=DB_USER, password=DB_PASSWORD,
        database=DB_NAME, charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=30, read_timeout=60,
    )

    try:
        with conn.cursor() as cursor:
            if args.store_no:
                if args.date:
                    query_revenue(cursor, args.store_no, args.date)
                elif args.start_date and args.end_date:
                    query_range(cursor, args.store_no, args.start_date, args.end_date)
                else:
                    print("⚠️ 请提供 --date 或 --start_date/--end_date")
            elif args.merchant_no:
                # 查该商户下所有门店
                cursor.execute("SELECT DISTINCT store_no FROM store_statistics_items WHERE merchant_no = %s LIMIT 50", (args.merchant_no,))
                stores = [r['store_no'] for r in cursor.fetchall()]
                print(f"商户 {args.merchant_no} 下有 {len(stores)} 个门店")
                for s in stores:
                    if args.date:
                        query_revenue(cursor, s, args.date)
                    elif args.start_date and args.end_date:
                        query_range(cursor, s, args.start_date, args.end_date)
    finally:
        conn.close()


if __name__ == "__main__":
    run()
