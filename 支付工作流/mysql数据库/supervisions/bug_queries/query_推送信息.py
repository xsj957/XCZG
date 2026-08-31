#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
查询推送信息 — sale_push / sale_push_currency / sale_push_map / sale_notify_log
用途：查看推送人配置、推送记录，验证押金账单推送是否被正确过滤

使用方式：
  python query_推送信息.py --push_list
  python query_推送信息.py --notify_log
  python query_推送信息.py --bill_id 100
  python query_推送信息.py --recent_notifies
  python query_推送信息.py --club_id 123
"""

import os
import sys
import pymysql
import argparse

DB_HOST = os.environ.get("DB_HOST", "121.40.243.17")
DB_PORT = int(os.environ.get("DB_PORT", "3306"))
DB_USER = os.environ.get("DB_USER", "linjiakun")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
DB_NAME = "supervisions"


TYPE_MAP = {0: "微信公众号", 1: "邮箱"}
BINDED_MAP = {0: "未绑定", 1: "已绑定"}


def run():
    if not DB_PASSWORD:
        print("⚠️ 请设置环境变量 DB_PASSWORD")
        sys.exit(1)

    parser = argparse.ArgumentParser(description="查询推送信息")
    parser.add_argument("--push_list", action="store_true", help="查看所有推送人配置")
    parser.add_argument("--notify_log", action="store_true", help="查看推送日志")
    parser.add_argument("--bill_id", type=int, default=0, help="账单ID(查该账单的推送记录)")
    parser.add_argument("--recent_notifies", action="store_true", help="查看最近20条推送日志")
    parser.add_argument("--club_id", type=int, default=0, help="俱乐部ID(查该俱乐部的推送人)")
    parser.add_argument("--limit", type=int, default=30, help="返回条数")
    args = parser.parse_args()

    conn = pymysql.connect(
        host=DB_HOST, port=DB_PORT, user=DB_USER, password=DB_PASSWORD,
        database=DB_NAME, charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=30, read_timeout=60,
    )

    try:
        with conn.cursor() as cursor:
            # ─ 1. sale_push 推送人 ─
            print(f"\n=== sale_push 推送人表 ===")
            if args.club_id:
                cursor.execute("SELECT * FROM sale_push WHERE club_id = %s", (args.club_id,))
            else:
                cursor.execute("SELECT * FROM sale_push ORDER BY id")
            pushes = cursor.fetchall()
            if pushes:
                for p in pushes:
                    print(f"  id={p['id']} 姓名={p['name']} 微信={p['wechat']} "
                          f"手机={p['mobile']} 俱乐部={p['club_id']} "
                          f"绑定={BINDED_MAP.get(p['binded'], '?')}")
            else:
                print("  （无数据）")

            # ── 2. sale_push_currency 通用推送人 ──
            print(f"\n=== sale_push_currency 通用推送人表 ===")
            if args.club_id:
                cursor.execute("SELECT * FROM sale_push_currency WHERE club_id = %s", (args.club_id,))
            else:
                cursor.execute("SELECT * FROM sale_push_currency ORDER BY id")
            currencies = cursor.fetchall()
            if currencies:
                for p in currencies:
                    print(f"  id={p['id']} 姓名={p['name']} 微信={p['wechat']} "
                          f"手机={p['mobile']} 俱乐部={p['club_id']} "
                          f"绑定={BINDED_MAP.get(p['binded'], '?')}")
            else:
                print("  （无数据）")

            # ─── 3. sale_push_map 推送人-俱乐部映射 ───
            print(f"\n=== sale_push_map 推送人-俱乐部映射 ===")
            cursor.execute("SELECT * FROM sale_push_map ORDER BY push_id")
            maps = cursor.fetchall()
            if maps:
                for m in maps:
                    print(f"  push_id={m['push_id']} → club_id={m['club_id']}")
            else:
                print("  （无数据）")

            # ─── 4. sale_notify_log 推送日志 ───
            print(f"\n=== sale_notify_log 推送日志 ===")

            if args.bill_id:
                cursor.execute("""
                    SELECT n.id, n.bill_id, n.content, n.revicers, n.send_time, n.type,
                           b.bill_no, b.bill_type, b.status AS bill_status
                    FROM sale_notify_log n
                    LEFT JOIN sale_bill b ON b.id = n.bill_id
                    WHERE n.bill_id = %s
                    ORDER BY n.send_time DESC
                """, (args.bill_id,))
            elif args.recent_notifies or args.notify_log:
                cursor.execute("""
                    SELECT n.id, n.bill_id, n.content, n.revicers, n.send_time, n.type,
                           b.bill_no, b.bill_type, b.status AS bill_status
                    FROM sale_notify_log n
                    LEFT JOIN sale_bill b ON b.id = n.bill_id
                    ORDER BY n.send_time DESC
                    LIMIT %s
                """, (args.limit,))
            else:
                cursor.execute("SELECT COUNT(*) AS cnt FROM sale_notify_log")
                cnt = cursor.fetchone()['cnt']
                print(f"  总推送记录数: {cnt}")
                cursor.execute("""
                    SELECT type, COUNT(*) AS cnt
                    FROM sale_notify_log
                    GROUP BY type
                """)
                type_stats = cursor.fetchall()
                for ts in type_stats:
                    tp = TYPE_MAP.get(ts['type'], "?")
                    print(f"  {tp}: {ts['cnt']} 条")
                return

            notifies = cursor.fetchall()
            if notifies:
                for n in notifies:
                    tp = TYPE_MAP.get(n['type'], "?")
                    bt = {0: "月租", 1: "年租", 2: "购买", 3: "其它", 4: "分账"}.get(n['bill_type'], "?")
                    print(f"  id={n['id']} bill_id={n['bill_id']} 类型={tp}")
                    print(f"  接收人: {n['revicers']}")
                    print(f"  内容: {n['content']}")
                    print(f"  时间: {n['send_time']}")
                    if n['bill_no']:
                        print(f"  关联账单: 期数={n['bill_no']} 类型={bt} 状态={n['bill_status']}")
                    print()
            else:
                print("  （无数据）")

    finally:
        conn.close()


if __name__ == "__main__":
    run()
