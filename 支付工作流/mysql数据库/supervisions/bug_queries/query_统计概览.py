#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据统计概览 — 合同/账单/保证金 各维度汇总
用途：快速查看各表数据量、状态分布、金额汇总，发版前后对比用

使用方式：
  python query_统计概览.py --all
  python query_统计概览.py --contracts
  python query_统计概览.py --bills
  python query_统计概览.py --deposits
  python query_统计概览.py --push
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


def run():
    if not DB_PASSWORD:
        print("⚠️ 请设置环境变量 DB_PASSWORD")
        sys.exit(1)

    parser = argparse.ArgumentParser(description="数据统计概览")
    parser.add_argument("--all", action="store_true", help="查看所有模块汇总")
    parser.add_argument("--contracts", action="store_true", help="查看合同统计")
    parser.add_argument("--bills", action="store_true", help="查看账单统计")
    parser.add_argument("--deposits", action="store_true", help="查看保证金统计")
    parser.add_argument("--push", action="store_true", help="查看推送统计")
    args = parser.parse_args()

    if not any([args.all, args.contracts, args.bills, args.deposits, args.push]):
        args.all = True  # 默认全部

    conn = pymysql.connect(
        host=DB_HOST, port=DB_PORT, user=DB_USER, password=DB_PASSWORD,
        database=DB_NAME, charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=30, read_timeout=60,
    )

    try:
        with conn.cursor() as cursor:
            # ── 1. 合同统计 ──
            if args.all or args.contracts:
                print(f"\n{'═'*60}")
                print(f" sale_contract 合同统计")
                print(f"{'═'*60}")

                cursor.execute("SELECT COUNT(*) AS cnt FROM sale_contract")
                print(f"  总合同数: {cursor.fetchone()['cnt']}")

                cursor.execute("""
                    SELECT enabled, COUNT(*) AS cnt, SUM(total_deposit) AS deposit_sum
                    FROM sale_contract GROUP BY enabled
                """)
                rows = cursor.fetchall()
                print(f"  按生效状态:")
                for r in rows:
                    st = "未生效" if r['enabled'] == 0 else "已生效"
                    print(f"    {st}: {r['cnt']} 条, 押金合计={r['deposit_sum']}")

                cursor.execute("""
                    SELECT sign_type, COUNT(*) AS cnt, SUM(total_deposit) AS deposit_sum
                    FROM sale_contract GROUP BY sign_type ORDER BY sign_type
                """)
                rows = cursor.fetchall()
                print(f"  按签约类型:")
                st_map = {0: "未知(历史)", 1: "首次签约", 2: "到期续签", 3: "政策续签"}
                for r in rows:
                    print(f"    {st_map.get(r['sign_type'], '?')}: {r['cnt']} 条, 押金合计={r['deposit_sum']}")

                cursor.execute("""
                    SELECT mode, COUNT(*) AS cnt, SUM(total_deposit) AS deposit_sum
                    FROM sale_contract GROUP BY mode ORDER BY mode
                """)
                rows = cursor.fetchall()
                print(f"  按合作模式:")
                m_map = {1: "租赁(月租)", 2: "购买", 3: "年租", 4: "借用"}
                for r in rows:
                    print(f"    {m_map.get(r['mode'], '?')}: {r['cnt']} 条, 押金合计={r['deposit_sum']}")

                cursor.execute("""
                    SELECT add_type, COUNT(*) AS cnt
                    FROM sale_contract GROUP BY add_type ORDER BY add_type
                """)
                rows = cursor.fetchall()
                print(f"  按合同类型:")
                at_map = {0: "原合同", 1: "变更合同", 2: "续约合同"}
                for r in rows:
                    print(f"    {at_map.get(r['add_type'], '?')}: {r['cnt']} 条")

            # ── 2. 账单统计 ──
            if args.all or args.bills:
                print(f"\n{'═'*60}")
                print(f"📊 sale_bill 账单统计")
                print(f"{'═'*60}")

                cursor.execute("SELECT COUNT(*) AS cnt, SUM(money) AS total FROM sale_bill")
                r = cursor.fetchone()
                print(f"  总账单数: {r['cnt']}, 金额合计: {r['total']}")

                cursor.execute("""
                    SELECT bill_type, status, COUNT(*) AS cnt, SUM(money) AS total
                    FROM sale_bill GROUP BY bill_type, status ORDER BY bill_type, status
                """)
                rows = cursor.fetchall()
                bt_map = {0: "月租", 1: "年租", 2: "购买", 3: "其它", 4: "分账"}
                st_map = {0: "待生效", 1: "待支付", 2: "已支付", 3: "已逾期",
                          4: "已停用", 5: "已终止", 6: "被变更取代"}
                print(f"  按类型×状态:")
                for r in rows:
                    print(f"    {bt_map.get(r['bill_type'], '?')} × {st_map.get(r['status'], '?')}: "
                          f"{r['cnt']} 条, 金额={r['total']}")

            # ─ 3. 保证金统计 ──
            if args.all or args.deposits:
                print(f"\n{'═'*60}")
                print(f"🔒 sale_deposit 保证金统计")
                print(f"{'═'*60}")

                cursor.execute("""
                    SELECT COUNT(*) AS cnt, SUM(money) AS total_money,
                           SUM(money_in) AS total_in,
                           SUM(money_refund) AS total_refund,
                           SUM(money_income) AS total_income
                    FROM sale_deposit
                """)
                r = cursor.fetchone()
                print(f"  总记录数: {r['cnt']}")
                print(f"  金额合计: {r['total_money']}")
                print(f"  入账合计: {r['total_in']}")
                print(f"  已退合计: {r['total_refund']}")
                print(f"  转收入合计: {r['total_income']}")

                cursor.execute("""
                    SELECT category, status, COUNT(*) AS cnt, SUM(money) AS total
                    FROM sale_deposit GROUP BY category, status ORDER BY category, status
                """)
                rows = cursor.fetchall()
                cat_map = {0: "月租", 1: "借用", 2: "保证金"}
                st_map = {0: "待生效", 1: "待支付", 2: "已支付"}
                print(f"  按类别×状态:")
                for r in rows:
                    print(f"    {cat_map.get(r['category'], '?')} × {st_map.get(r['status'], '?')}: "
                          f"{r['cnt']} 条, 金额={r['total']}")

            # ── 4. 推送统计 ──
            if args.all or args.push:
                print(f"\n{'═'*60}")
                print(f" 推送相关统计")
                print(f"{'═'*60}")

                cursor.execute("SELECT COUNT(*) AS cnt FROM sale_push")
                print(f"  sale_push 推送人: {cursor.fetchone()['cnt']}")

                cursor.execute("SELECT COUNT(*) AS cnt FROM sale_push_currency")
                print(f"  sale_push_currency 通用推送人: {cursor.fetchone()['cnt']}")

                cursor.execute("SELECT COUNT(*) AS cnt FROM sale_push_map")
                print(f"  sale_push_map 映射: {cursor.fetchone()['cnt']}")

                cursor.execute("SELECT COUNT(*) AS cnt FROM sale_notify_log")
                print(f"  sale_notify_log 推送日志: {cursor.fetchone()['cnt']}")

                cursor.execute("""
                    SELECT type, COUNT(*) AS cnt FROM sale_notify_log GROUP BY type
                """)
                rows = cursor.fetchall()
                tp_map = {0: "微信公众号", 1: "邮箱"}
                for r in rows:
                    print(f"    {tp_map.get(r['type'], '?')}: {r['cnt']} 条")

            # ── 5. 关联表统计 ──
            if args.all:
                print(f"\n{'═'*60}")
                print(f"🔗 关联合同统计")
                print(f"{'═'*60}")

                for tbl, label in [
                    ("sale_contract_bg", "变更合同"),
                    ("sale_contract_xy", "续签合同"),
                    ("sale_contract_yq", "延期合同"),
                    ("sale_bill_edit_log", "账单操作记录"),
                    ("sale_deposit_edit_log", "保证金操作记录"),
                    ("sale_bill_pay_log", "支付流水"),
                    ("sale_merinfo", "俱乐部账单配置"),
                ]:
                    cursor.execute(f"SELECT COUNT(*) AS cnt FROM {tbl}")
                    print(f"  {label} ({tbl}): {cursor.fetchone()['cnt']} 条")

    finally:
        conn.close()


if __name__ == "__main__":
    run()
