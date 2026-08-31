#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
四种订单查询 — 商户后台「球友订单」四个 Tab 对应数据
用途：按订单类型查询桌台/商品/服务/储值订单

使用方式：
  python bug_queries/query_四种订单.py --type desk --store_no 732739 --limit 10
  python bug_queries/query_四种订单.py --type product --date 2026-07-06
  python bug_queries/query_四种订单.py --type serve --store_no 732739
  python bug_queries/query_四种订单.py --type stored --date 2026-07-06

订单类型:
  desk    → 桌台订单 (store_desk_orders_*)
  product → 商品订单 (store_desk_orders_product_*)
  serve   → 服务订单 (store_desk_orders_serve_*)
  stored  → 储值订单 (marketing_stored_orders)
"""

import os
import sys
import pymysql

DB_HOST = os.environ.get("DB_HOST", "121.40.243.17")
DB_PORT = int(os.environ.get("DB_PORT", "3306"))
DB_USER = os.environ.get("DB_USER", "linjiakun")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
DB_NAME = "xczg"


def print_header(title):
    print(f"\n{'='*60}")
    print(f" {title}")
    print('='*60)


def query_desk(cursor, store_no, order_no, status, start_date, end_date, limit):
    conditions = []
    params = []
    if store_no:
        conditions.append("store_no = %s")
        params.append(store_no)
    if order_no:
        conditions.append("order_no = %s")
        params.append(order_no)
    if status:
        conditions.append("status = %s")
        params.append(status)
    if start_date:
        conditions.append("create_time >= %s")
        params.append(f"{start_date} 00:00:00")
    if end_date:
        conditions.append("create_time <= %s")
        params.append(f"{end_date} 23:59:59")
    where = " AND ".join(conditions) if conditions else "1=1"

    results = []
    for suffix in ['0', '1', '2']:
        sql = f"""
            SELECT id, order_no, store_no, desk_name, desk_no, status,
                   order_sum_money, actual_pay_money, receive_pay_money,
                   no_pay_money, refund_money, pay_time, start_time, end_time,
                   open_desk_type, order_from, create_time
            FROM store_desk_orders_{suffix}
            WHERE {where}
            ORDER BY create_time DESC
            LIMIT {limit}
        """
        cursor.execute(sql, tuple(params))
        rows = cursor.fetchall()
        for r in rows:
            r['table'] = f'store_desk_orders_{suffix}'
        results.extend(rows)

    results.sort(key=lambda x: x['create_time'], reverse=True)
    results = results[:limit]

    print_header(f"桌台订单查询结果（共 {len(results)} 条）")
    status_map = {'0': '进行中', '1': '待支付', '3': '已支付', '4': '部分退款',
                  '5': '全部退款', '7': '暂停', '8': '已取消', '9': '支付中', '10': '已关闭'}
    for r in results:
        st = status_map.get(str(r['status']), r['status'])
        print(f"[{r['table']}] {r['order_no']}")
        print(f"  状态: {st} | 桌台: {r['desk_name']}({r['desk_no']})")
        print(f"  应收: {r['receive_pay_money']} | 实收: {r['actual_pay_money']} | "
              f"未付: {r['no_pay_money']} | 退款: {r['refund_money']}")
        print(f"  时间: {r['create_time']} ~ {r['end_time'] or '未结束'}")
        print()


def query_product(cursor, store_no, order_no, start_date, end_date, limit):
    conditions = []
    params = []
    if store_no:
        conditions.append("store_no = %s")
        params.append(store_no)
    if order_no:
        conditions.append("order_no = %s")
        params.append(order_no)
    if start_date:
        conditions.append("create_time >= %s")
        params.append(f"{start_date} 00:00:00")
    if end_date:
        conditions.append("create_time <= %s")
        params.append(f"{end_date} 23:59:59")
    where = " AND ".join(conditions) if conditions else "1=1"

    results = []
    for suffix in ['0', '1', '2']:
        sql = f"""
            SELECT id, order_no, store_no, product_name, product_num, unit_price,
                   product_price, refund_num, discount_price, sub_no,
                   sub_final, desk_no, create_time
            FROM store_desk_orders_product_{suffix}
            WHERE {where}
            ORDER BY create_time DESC
            LIMIT {limit}
        """
        cursor.execute(sql, tuple(params))
        rows = cursor.fetchall()
        for r in rows:
            r['table'] = f'store_desk_orders_product_{suffix}'
        results.extend(rows)

    results.sort(key=lambda x: x['create_time'], reverse=True)
    results = results[:limit]

    print_header(f"商品订单查询结果（共 {len(results)} 条）")
    for r in results:
        print(f"[{r['table']}] 子单 {r['sub_no']} | 订单 {r['order_no']}")
        print(f"  商品: {r['product_name']} x {r['product_num']}")
        print(f"  单价: {r['unit_price']} | 产品价: {r['product_price']} | 折扣: {r['discount_price']} | 已退: {r['refund_num']}")
        print(f"  时间: {r['create_time']}")
        print()


def query_serve(cursor, store_no, order_no, start_date, end_date, limit):
    conditions = []
    params = []
    if store_no:
        conditions.append("store_no = %s")
        params.append(store_no)
    if order_no:
        conditions.append("order_no = %s")
        params.append(order_no)
    if start_date:
        conditions.append("create_time >= %s")
        params.append(f"{start_date} 00:00:00")
    if end_date:
        conditions.append("create_time <= %s")
        params.append(f"{end_date} 23:59:59")
    where = " AND ".join(conditions) if conditions else "1=1"

    results = []
    for suffix in ['0', '1', '2']:
        sql = f"""
            SELECT id, order_no, store_no, coach_name, coach_type,
                   serve_price_type, serve_time, charging_price, pause_time,
                   serve_status, refund_price, golfer_no, desk_no,
                   sub_final, first_pay_time, create_time
            FROM store_desk_orders_serve_{suffix}
            WHERE {where}
            ORDER BY create_time DESC
            LIMIT {limit}
        """
        cursor.execute(sql, tuple(params))
        rows = cursor.fetchall()
        for r in rows:
            r['table'] = f'store_desk_orders_serve_{suffix}'
        results.extend(rows)

    results.sort(key=lambda x: x['create_time'], reverse=True)
    results = results[:limit]

    print_header(f"服务订单查询结果（共 {len(results)} 条）")
    for r in results:
        print(f"[{r['table']}] 子单 | 订单 {r['order_no']}")
        print(f"  教练: {r['coach_name']}({r['coach_type']}) | 计费方式: {r['serve_price_type']}")
        print(f"  服务时长: {r['serve_time']}分钟 | 计费价格: {r['charging_price']} | 暂停: {r['pause_time']}分钟")
        print(f"  时间: {r['create_time']}")
        print()


def query_stored(cursor, store_no, order_no, status, start_date, end_date, limit):
    conditions = []
    params = []
    if store_no:
        conditions.append("store_no = %s")
        params.append(store_no)
    if order_no:
        conditions.append("order_no = %s")
        params.append(order_no)
    if status:
        conditions.append("status = %s")
        params.append(status)
    if start_date:
        conditions.append("create_time >= %s")
        params.append(f"{start_date} 00:00:00")
    if end_date:
        conditions.append("create_time <= %s")
        params.append(f"{end_date} 23:59:59")
    where = " AND ".join(conditions) if conditions else "1=1"

    sql = f"""
        SELECT id, order_no, store_no, golfer_no, stored_name, stored_no,
               recharge_type, stored_type, pay_money, stored_price,
               give_price, tfk_given_price, stored_balance, real_pay_price,
               status, pay_time, refund_price, refund_time, create_time
        FROM marketing_stored_orders
        WHERE {where}
        ORDER BY create_time DESC
        LIMIT {limit}
    """
    cursor.execute(sql, tuple(params))
    rows = cursor.fetchall()

    print_header(f"储值订单查询结果（共 {len(rows)} 条）")
    status_map = {'1': '待支付', '2': '已支付', '3': '部分支付', '4': '全部退款',
                  '5': '部分退款', '6': '超时取消'}
    for r in rows:
        st = status_map.get(str(r['status']), r['status'])
        print(f"订单号: {r['order_no']}")
        print(f"  状态: {st} | 球友: {r['golfer_no']}")
        print(f"  储值: {r['stored_name']}({r['stored_no']}) | 类型: {r['stored_type']} | 充值方式: {r['recharge_type']}")
        print(f"  订单金额: {r['pay_money']} | 储值金额: {r['stored_price']} | 实收: {r['real_pay_price']}")
        print(f"  通用赠送: {r['give_price']} | 台费赠送: {r['tfk_given_price']} | 储值后余额: {r['stored_balance']}")
        print(f"  时间: {r['create_time']}")
        print()


def run():
    if not DB_PASSWORD:
        print("⚠️ 请设置环境变量 DB_PASSWORD")
        sys.exit(1)

    import argparse
    parser = argparse.ArgumentParser(description="查询四种订单")
    parser.add_argument("--type", required=True, choices=['desk', 'product', 'serve', 'stored'],
                        help="订单类型: desk/product/serve/stored")
    parser.add_argument("--store_no", default="", help="门店编号")
    parser.add_argument("--order_no", default="", help="订单号")
    parser.add_argument("--status", default="", help="订单状态")
    parser.add_argument("--start_date", default="", help="开始日期")
    parser.add_argument("--end_date", default="", help="结束日期")
    parser.add_argument("--limit", type=int, default=10, help="返回条数")
    args = parser.parse_args()

    conn = pymysql.connect(
        host=DB_HOST, port=DB_PORT, user=DB_USER, password=DB_PASSWORD,
        database=DB_NAME, charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=30, read_timeout=60,
    )

    try:
        with conn.cursor() as cursor:
            if args.type == 'desk':
                query_desk(cursor, args.store_no, args.order_no, args.status, args.start_date, args.end_date, args.limit)
            elif args.type == 'product':
                query_product(cursor, args.store_no, args.order_no, args.start_date, args.end_date, args.limit)
            elif args.type == 'serve':
                query_serve(cursor, args.store_no, args.order_no, args.start_date, args.end_date, args.limit)
            elif args.type == 'stored':
                query_stored(cursor, args.store_no, args.order_no, args.status, args.start_date, args.end_date, args.limit)
    finally:
        conn.close()


if __name__ == "__main__":
    run()
