#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
xczg 超级赛事报名查询工具
用途：查询球友的赛事报名记录、报名状态、支付状态等

使用方式：
  python query_赛事报名.py --golfer_no GOLFER001
  python query_赛事报名.py --event_no EVENT20260714001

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
        print("请先设置环境变量 DB_PASSWORD")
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
    return str(v)


def print_section(title):
    print()
    print("=" * 60)
    print("  " + title)
    print("=" * 60)


def query_golfer_registrations(golfer_no):
    print_section("球友报名记录 - " + golfer_no)
    sql = """
        SELECT r.registration_no, r.event_no, e.event_name,
               r.status, r.payment_status, r.payment_price,
               r.team_name, r.group_name, r.seed_number,
               r.create_time, e.start_time AS event_start_time
        FROM super_event_registration r
        LEFT JOIN super_event_info e ON r.event_no = e.event_no
        WHERE r.golfer_no = %s
        ORDER BY r.create_time DESC
    """
    conn = get_conn()
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, [golfer_no])
            rows = cursor.fetchall()
            if not rows:
                print("  未找到报名记录")
                return
            status_names = {0: "待审核", 1: "已确认", 2: "已拒绝", 3: "已取消"}
            payment_names = {0: "未支付", 1: "已支付", 2: "已退款"}
            print()
            print("  共 " + str(len(rows)) + " 条报名记录")
            print()
            for row in rows:
                print("  报名编号：" + str(row['registration_no']))
                print("    球友编号：" + str(row['golfer_no']))
                print("    球友姓名：" + str(row['golfer_name'] or '未知'))
                print("    球友手机：" + str(row['golfer_mobile'] or '未知'))
                print("    报名状态：" + status_names.get(row['status'], '未知'))
                print("    支付状态：" + payment_names.get(row['payment_status'], '未知'))
                print("    支付金额：" + str(row['payment_price']) + " 元")
                if row['team_name']:
                    print("    团队名称：" + str(row['team_name']))
                if row['group_name']:
                    print("    分组：" + str(row['group_name']))
                if row['seed_number']:
                    print("    种子排位：" + str(row['seed_number']))
                print("    报名时间：" + str(row['create_time']))
                if row['event_start_time']:
                    print("    赛事开始：" + str(row['event_start_time']))
                print()
    finally:
        conn.close()


def query_registration_detail(registration_no):
    print_section("报名详情 - " + registration_no)
    sql = """
        SELECT r.*, e.event_name, e.event_type, e.status AS event_status
        FROM super_event_registration r
        LEFT JOIN super_event_info e ON r.event_no = e.event_no
        WHERE r.registration_no = %s
    """
    conn = get_conn()
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, [registration_no])
            row = cursor.fetchone()
            if not row:
                print("  未找到该报名记录")
                return
            for key, value in row.items():
                print("  " + str(key) + ": " + safe_val(value))
            if row.get('pay_order_id'):
                print_section("关联支付订单")
                pay_sql = """
                    SELECT id, order_no, price, status, create_time, update_time
                    FROM pay_order
                    WHERE id = %s
                """
                cursor.execute(pay_sql, [row['pay_order_id']])
                pay_row = cursor.fetchone()
                if pay_row:
                    status_names = {0: "未支付", 10: "支付成功", 20: "已退款", 30: "支付关闭"}
                    print("  支付订单 ID: " + str(pay_row['id']))
                    print("  商户订单号：" + str(pay_row['order_no']))
                    print("  支付金额：" + str(pay_row['price']/100) + " 元")
                    print("  支付状态：" + status_names.get(pay_row['status'], '未知'))
                    print("  创建时间：" + str(pay_row['create_time']))
                else:
                    print("  未找到关联的支付订单")
    finally:
        conn.close()


def query_event_registrations_summary(event_no):
    print_section("赛事报名汇总 - " + event_no)
    sql = """
        SELECT
          COUNT(DISTINCT id) AS total_count,
          SUM(CASE WHEN status = 0 THEN 1 ELSE 0 END) AS pending_count,
          SUM(CASE WHEN status = 1 THEN 1 ELSE 0 END) AS confirmed_count,
          SUM(CASE WHEN status = 2 THEN 1 ELSE 0 END) AS rejected_count,
          SUM(CASE WHEN status = 3 THEN 1 ELSE 0 END) AS cancelled_count,
          SUM(CASE WHEN payment_status = 1 THEN 1 ELSE 0 END) AS paid_count,
          SUM(CASE WHEN payment_status = 0 THEN 1 ELSE 0 END) AS unpaid_count,
          SUM(CASE WHEN payment_status = 1 THEN payment_price ELSE 0 END) AS total_revenue
        FROM super_event_registration
        WHERE event_no = %s
    """
    conn = get_conn()
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, [event_no])
            row = cursor.fetchone()
            if not row:
                print("  未找到该赛事的报名记录")
                return
            print()
            print("  总报名数：" + str(row['total_count']))
            print("  待审核：" + str(row['pending_count']))
            print("  已确认：" + str(row['confirmed_count']))
            print("  已拒绝：" + str(row['rejected_count']))
            print("  已取消：" + str(row['cancelled_count']))
            print()
            print("  已支付：" + str(row['paid_count']))
            print("  未支付：" + str(row['unpaid_count']))
            print("  总收入：" + str(row['total_revenue']) + " 元")
    finally:
        conn.close()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="xczg 超级赛事报名查询工具")
    parser.add_argument("--golfer_no", help="球友编号")
    parser.add_argument("--event_no", help="赛事编号")
    parser.add_argument("--registration_no", help="报名编号")
    parser.add_argument("--type", choices=["golfer", "detail", "summary"],
                        default="golfer", help="查询类型")
    args = parser.parse_args()
    if args.type == "golfer":
        if not args.golfer_no:
            print("请指定 --golfer_no")
            sys.exit(1)
        query_golfer_registrations(args.golfer_no)
    elif args.type == "detail":
        if not args.registration_no:
            print("请指定 --registration_no")
            sys.exit(1)
        query_registration_detail(args.registration_no)
    elif args.type == "summary":
        if not args.event_no:
            print("请指定 --event_no")
            sys.exit(1)
        query_event_registrations_summary(args.event_no)
