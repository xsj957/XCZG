#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
查询商品订单 — store_desk_orders_product_0/1/2
用途：查询桌台下的商品子订单（烧饼果子、茶水等）

使用方式：
  python query_商品订单.py --order_no ZT000002607061650549
  python query_商品订单.py --product_name 煎饼果子
  python query_商品订单.py --order_no ZT000002607061650549 --status 1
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
    parser = argparse.ArgumentParser(description="查询商品子订单")
    parser.add_argument("--order_no", default="", help="所属订单号")
    parser.add_argument("--product_name", default="", help="商品名称")
    parser.add_argument("--store_no", default="", help="门店编号")
    parser.add_argument("--status", default="", help="状态 0未完成 1完成")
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
            if args.product_name:
                conditions.append("product_name LIKE %s")
                params.append(f"%{args.product_name}%")
            if args.store_no:
                conditions.append("store_no = %s")
                params.append(args.store_no)
            if args.status:
                conditions.append("sub_final = %s")
                params.append(args.status)

            where = " AND ".join(conditions) if conditions else "1=1"

            results = []
            for suffix in ['0', '1', '2']:
                sql = f"""
                    SELECT id, order_no, sub_no, product_no, product_name, bar_code,
                           unit, unit_price, product_num, product_price, refund_num,
                           return_num, discount_price, reduced_price, golfer_no,
                           order_from, sub_final, create_time
                    FROM `store_desk_orders_product_{suffix}`
                    WHERE {where}
                    ORDER BY create_time DESC
                    LIMIT {args.limit}
                """
                cursor.execute(sql, tuple(params))
                rows = cursor.fetchall()
                for r in rows:
                    r['table'] = f'store_desk_orders_product_{suffix}'
                results.extend(rows)

            results.sort(key=lambda x: x['create_time'], reverse=True)
            results = results[:args.limit]

            if not results:
                print("（无数据）")
                return

            print(f"\n商品子订单查询结果（共 {len(results)} 条）：\n")
            for r in results:
                print(f"[{r['table']}] 子订单 {r['sub_no'] or '-'}")
                print(f"  所属订单: {r['order_no']}")
                print(f"  商品: {r['product_name']} ({r['product_no']})")
                print(f"  单价×数量: {r['unit_price']} × {r['product_num']} = {r['product_price']}")
                print(f"  已退数量: {r['refund_num']}, 退回数量: {r['return_num']}, 折扣: {r['discount_price']}")
                print(f"  球友: {r['golfer_no'] or '无'}, 状态: {r['sub_final']}, 来源: {r['order_from']}")
                print(f"  创建时间: {r['create_time']}")
                print()

    finally:
        conn.close()


if __name__ == "__main__":
    run()
