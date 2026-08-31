#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
查询保证金/押金信息 — sale_deposit / sale_deposit_edit_log
用途：按合同编号、俱乐部ID、类别、状态等条件查询保证金账单及操作记录

使用方式：
  python query_保证金信息.py --deposit_id 10
  python query_保证金信息.py --contract_no YZ20260701
  python query_保证金信息.py --club_id 123
  python query_保证金信息.py --category 2
  python query_保证金信息.py --status 1
  python query_保证金信息.py --recent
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


CATEGORY_MAP = {0: "月租", 1: "借用", 2: "保证金"}
STATUS_MAP = {0: "待生效", 1: "待支付", 2: "已支付"}


def run():
    if not DB_PASSWORD:
        print("️ 请设置环境变量 DB_PASSWORD")
        sys.exit(1)

    parser = argparse.ArgumentParser(description="查询保证金/押金信息")
    parser.add_argument("--deposit_id", type=int, default=0, help="保证金ID(sale_deposit.id)")
    parser.add_argument("--contract_no", default="", help="合同编号")
    parser.add_argument("--club_id", type=int, default=0, help="俱乐部ID")
    parser.add_argument("--category", type=int, default=-1, help="类别: 0=月租, 1=借用, 2=保证金")
    parser.add_argument("--status", type=int, default=-1, help="状态: 0=待生效, 1=待支付, 2=已支付")
    parser.add_argument("--recent", action="store_true", help="查询最近20条")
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
            # ── 1. 查询 sale_deposit ─
            conditions = []
            params = []
            if args.deposit_id:
                conditions.append("id = %s")
                params.append(args.deposit_id)
            if args.contract_no:
                conditions.append("contract_no = %s")
                params.append(args.contract_no)
            if args.club_id:
                conditions.append("club_id = %s")
                params.append(args.club_id)
            if args.category >= 0:
                conditions.append("category = %s")
                params.append(args.category)
            if args.status >= 0:
                conditions.append("status = %s")
                params.append(args.status)

            where = " AND ".join(conditions) if conditions else "1=1"
            sql = f"""
                SELECT id, money, rent_name, club_id, contract_no,
                       category, money_in, status, money_refund, money_income,
                       note, pay_order, has_move_to_new, create_time, update_time
                FROM sale_deposit
                WHERE {where}
                ORDER BY id DESC
                LIMIT {args.limit}
            """
            cursor.execute(sql, tuple(params))
            deposits = cursor.fetchall()

            print(f"\n=== sale_deposit 保证金/押金账单（{len(deposits)} 条）===")
            if not deposits:
                print("  （无数据）")
            else:
                for d in deposits:
                    print(f"\n  {'─'*60}")
                    print(f"  保证金ID: {d['id']}")
                    print(f"  合同编号: {d['contract_no']}  俱乐部: {d['club_id']}")
                    print(f"  支付方: {d['rent_name']}")
                    print(f"  类别: {CATEGORY_MAP.get(d['category'], '?')}({d['category']})")
                    print(f"  金额: {d['money']}")
                    print(f"  入账: {d['money_in']}  已退: {d['money_refund']}  转收入: {d['money_income']}")
                    print(f"  状态: {STATUS_MAP.get(d['status'], '?')}({d['status']})")
                    if d['note']:
                        print(f"  备注: {d['note']}")
                    if d['pay_order']:
                        print(f"  支付交易号: {d['pay_order']}")
                    if d['has_move_to_new']:
                        print(f"  已迁移到新押金单: 是")
                    print(f"  创建: {d['create_time']}  更新: {d['update_time']}")

                    # ─── 操作记录 ───
                    cursor.execute("""
                        SELECT update_time, item, content, login_user
                        FROM sale_deposit_edit_log
                        WHERE deposit_id = %s
                        ORDER BY update_time DESC
                    """, (d['id'],))
                    logs = cursor.fetchall()
                    if logs:
                        print(f"\n  [sale_deposit_edit_log] 操作记录（{len(logs)} 条）:")
                        for lg in logs:
                            print(f"    {lg['update_time']} | {lg['login_user']} | "
                                  f"{lg['item']} | {lg['content']}")
                    else:
                        print(f"\n  [sale_deposit_edit_log] 操作记录: 无")

            # ─── 2. 汇总统计 ───
            print(f"\n=== sale_deposit 汇总统计 ===")
            cursor.execute("""
                SELECT
                    COUNT(*) AS total,
                    SUM(money) AS total_money,
                    SUM(money_in) AS total_in,
                    SUM(money_refund) AS total_refund,
                    SUM(money_income) AS total_income,
                    SUM(CASE WHEN status = 0 THEN 1 ELSE 0 END) AS status_0,
                    SUM(CASE WHEN status = 1 THEN 1 ELSE 0 END) AS status_1,
                    SUM(CASE WHEN status = 2 THEN 1 ELSE 0 END) AS status_2,
                    SUM(CASE WHEN category = 0 THEN 1 ELSE 0 END) AS cat_monthly,
                    SUM(CASE WHEN category = 1 THEN 1 ELSE 0 END) AS cat_borrow,
                    SUM(CASE WHEN category = 2 THEN 1 ELSE 0 END) AS cat_guarantee
                FROM sale_deposit
            """)
            summary = cursor.fetchone()
            print(f"  总记录数: {summary['total']}")
            print(f"  金额合计: {summary['total_money']}")
            print(f"  入账合计: {summary['total_in']}")
            print(f"  已退合计: {summary['total_refund']}")
            print(f"  转收入合计: {summary['total_income']}")
            print(f"  状态分布: 待生效={summary['status_0']} 待支付={summary['status_1']} 已支付={summary['status_2']}")
            print(f"  类别分布: 月租={summary['cat_monthly']} 借用={summary['cat_borrow']} 保证金={summary['cat_guarantee']}")

    finally:
        conn.close()


if __name__ == "__main__":
    run()
