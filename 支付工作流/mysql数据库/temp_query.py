#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""追踪一笔完整支付流程：从开台到支付成功"""
import pymysql

conn = pymysql.connect(
    host='121.40.243.17', port=3306, user='linjiakun', password='Ljk@123456',
    database='xczg', charset='utf8mb4',
    cursorclass=pymysql.cursors.DictCursor, connect_timeout=30, read_timeout=60,
)
cursor = conn.cursor()

# 选一笔订单追踪
order_no = 'ZT00002026052917274831-0003'

print(f"=== 追踪订单：{order_no} ===")
print()

# 1. 查桌台订单
print("【1】桌台订单 (store_desk_orders_0)")
cursor.execute("""
    SELECT order_no, status, order_sum_money, actual_pay_money, receive_pay_money,
           pay_time, start_time, end_time, create_time, update_time,
           open_desk_type, desk_name
    FROM store_desk_orders_0
    WHERE order_no = %s
""", (order_no,))
order = cursor.fetchone()
if order:
    for k, v in order.items():
        print(f"  {k}: {v}")
else:
    print("  未找到该桌台订单")
print()

# 2. 查 pay_order
print("【2】支付订单 (pay_order)")
cursor.execute("""
    SELECT id, no, merchant_order_id, channel_code,
           price/100 AS yuan, status, channel_order_no,
           success_time, create_time, update_time
    FROM pay_order
    WHERE merchant_order_id LIKE %s
    ORDER BY create_time ASC
""", (f"{order_no}%",))
rows = cursor.fetchall()
print(f"  共 {len(rows)} 条记录")
for i, r in enumerate(rows, 1):
    status_map = {0: '未支付', 10: '支付成功', 20: '已退款', 30: '已关闭'}
    s = status_map.get(r['status'], f"未知({r['status']})")
    print(f"  --- 第{i}条 ---")
    print(f"    id: {r['id']}")
    print(f"    no: {r['no']}")
    print(f"    merchant_order_id: {r['merchant_order_id']}")
    print(f"    channel_code: {r['channel_code']}")
    print(f"    price: {r['yuan']} 元")
    print(f"    status: {s} ({r['status']})")
    print(f"    channel_order_no: {r['channel_order_no']}")
    print(f"    success_time: {r['success_time']}")
    print(f"    create_time: {r['create_time']}")
print()

# 3. 查 pay_order_extension（只查确定存在的列）
print("【3】支付扩展信息 (pay_order_extension)")
try:
    cursor.execute("""
        SELECT id, order_id, channel_code, success_time, create_time
        FROM pay_order_extension
        WHERE order_id IN (SELECT id FROM pay_order WHERE merchant_order_id LIKE %s)
        ORDER BY create_time ASC
    """, (f"{order_no}%",))
    exts = cursor.fetchall()
    if exts:
        print(f"  共 {len(exts)} 条记录")
        for i, r in enumerate(exts, 1):
            print(f"  --- 第{i}条 ---")
            for k, v in r.items():
                print(f"    {k}: {v}")
    else:
        print("  无记录")
except Exception as e:
    print(f"  查询失败：{e}")
print()

# 4. 查 store_payment（支付流水表）
print("【4】支付流水 (store_payment)")
try:
    cursor.execute("SHOW TABLES LIKE 'store_payment'")
    if cursor.fetchone():
        cursor.execute("""
            SELECT *
            FROM store_payment
            WHERE order_no = %s OR order_no LIKE %s
            LIMIT 10
        """, (order_no, f"{order_no}%"))
        payments = cursor.fetchall()
        if payments:
            print(f"  共 {len(payments)} 条记录")
            for i, r in enumerate(payments, 1):
                print(f"  --- 第{i}条 ---")
                for k, v in r.items():
                    print(f"    {k}: {v}")
        else:
            print("  无记录")
    else:
        print("  表不存在")
except Exception as e:
    print(f"  查询失败：{e}")

conn.close()
