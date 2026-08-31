#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
查询账单信息 — sale_bill / sale_bill_edit_log / sale_bill_pay_log
用途：按合同ID、账单类型、账单状态等条件查询账单明细及操作记录

使用方式：
  python query_账单信息.py --bill_id 100
  python query_账单信息.py --contract_id 50
  python query_账单信息.py --bill_type 3
  python query_账单信息.py --bill_no 1
  python query_账单信息.py --status 1
  python query_账单信息.py --recent
  python query_账单信息.py --contract_no YZ20260701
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


BILL_TYPE_MAP = {0: "月租账单", 1: "年租账单", 2: "购买账单", 3: "其它账单", 4: "分账账单"}
BILL_STATUS_MAP = {0: "待生效", 1: "待支付", 2: "已支付", 3: "已逾期",
                   4: "已停用", 5: "已终止", 6: "被变更取代"}
PAY_METHOD_MAP = {0: "系统缴费", 1: "微信支付", 2: "支付宝"}


def run():
    if not DB_PASSWORD:
        print("⚠️ 请设置环境变量 DB_PASSWORD")
        sys.exit(1)

    parser = argparse.ArgumentParser(description="查询账单信息")
    parser.add_argument("--bill_id", type=int, default=0, help="账单ID(sale_bill.id)")
    parser.add_argument("--contract_id", type=int, default=0, help="合同ID(sale_contract.id)")
    parser.add_argument("--contract_no", default="", help="合同编号")
    parser.add_argument("--bill_type", type=int, default=-1, help="账单类型: 0=月租, 1=年租, 2=购买, 3=其它, 4=分账")
    parser.add_argument("--bill_no", type=int, default=-1, help="期数")
    parser.add_argument("--status", type=int, default=-1, help="账单状态: 0~6")
    parser.add_argument("--recent", action="store_true", help="查询最近20条账单")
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
            # ─ 1. 查询 sale_bill
            conditions = []
            params = []
            if args.bill_id:
                conditions.append("id = %s")
                params.append(args.bill_id)
            if args.contract_id:
                conditions.append("contract_id = %s")
                params.append(args.contract_id)
            if args.contract_no:
                # 通过合同编号反查contract_id
                cursor.execute("SELECT id FROM sale_contract WHERE contract_no = %s", (args.contract_no,))
                row = cursor.fetchone()
                if row:
                    conditions.append("contract_id = %s")
                    params.append(row['id'])
                else:
                    print(f"️ 合同编号 '{args.contract_no}' 不存在")
                    return
            if args.bill_type >= 0:
                conditions.append("bill_type = %s")
                params.append(args.bill_type)
            if args.bill_no >= 0:
                conditions.append("bill_no = %s")
                params.append(args.bill_no)
            if args.status >= 0:
                conditions.append("status = %s")
                params.append(args.status)

            where = " AND ".join(conditions) if conditions else "1=1"
            sql = f"""
                SELECT id, contract_id, bill_no, bill_type, money, money_updated,
                       begin_date, end_date, day, status, money_delay, pay_time,
                       pay_money, pay_method, note, add_content, add_club_id,
                       last_notify_time, bill_payno, transaction_id,
                       update_by_yq_id, add_by_yq_id,
                       share_count, share_no, store_no,
                       create_time, update_time
                FROM sale_bill
                WHERE {where}
                ORDER BY id DESC
                LIMIT {args.limit}
            """
            cursor.execute(sql, tuple(params))
            bills = cursor.fetchall()

            print(f"\n=== sale_bill 账单明细（{len(bills)} 条）===")
            if not bills:
                print("  （无数据）")
            else:
                for b in bills:
                    print(f"\n  {'─'*60}")
                    print(f"  账单ID: {b['id']}  合同ID: {b['contract_id']}")
                    print(f"  期数: {b['bill_no']}  账单日: {b['day']}")
                    print(f"  类型: {BILL_TYPE_MAP.get(b['bill_type'], '?')}({b['bill_type']})")
                    print(f"  金额: {b['money']}  修改后金额: {b['money_updated'] or '-'}")
                    print(f"  状态: {BILL_STATUS_MAP.get(b['status'], '?')}({b['status']})")
                    print(f"  周期: {b['begin_date']} ~ {b['end_date']}")
                    print(f"  滞纳金: {b['money_delay']}")
                    if b['pay_money']:
                        print(f"  收款金额: {b['pay_money']}  支付时间: {b['pay_time']}")
                        print(f"  支付方式: {PAY_METHOD_MAP.get(b['pay_method'], '?')}({b['pay_method']})")
                        print(f"  账单号: {b['bill_payno']}  交易号: {b['transaction_id']}")
                    if b['add_content']:
                        print(f"  账单备注: {b['add_content']}")
                    if b['add_club_id']:
                        print(f"  关联俱乐部: {b['add_club_id']}")
                    if b['note']:
                        print(f"  备注: {b['note']}")
                    if b['last_notify_time']:
                        print(f"  上次推送: {b['last_notify_time']}")
                    if b['update_by_yq_id']:
                        print(f"  延期修改合同: {b['update_by_yq_id']}")
                    if b['add_by_yq_id']:
                        print(f"  延期新增合同: {b['add_by_yq_id']}")
                    if b['share_count']:
                        print(f"  分账设备数: {b['share_count']}  分账编码: {b['share_no']}")
                    if b['store_no']:
                        print(f"  门店编号: {b['store_no']}")
                    print(f"  创建: {b['create_time']}  更新: {b['update_time']}")

                    # ─── 操作记录 ─
                    cursor.execute("""
                        SELECT update_time, item, content, login_user
                        FROM sale_bill_edit_log
                        WHERE bill_id = %s
                        ORDER BY update_time DESC
                    """, (b['id'],))
                    logs = cursor.fetchall()
                    if logs:
                        print(f"\n  [sale_bill_edit_log] 操作记录（{len(logs)} 条）:")
                        for lg in logs:
                            print(f"    {lg['update_time']} | {lg['login_user']} | {lg['item']} | {lg['content']}")

                    # ── 支付流水
                    cursor.execute("""
                        SELECT pay_time, pay_method, pay_money, login_user
                        FROM sale_bill_pay_log
                        WHERE bill_id = %s
                        ORDER BY pay_time DESC
                    """, (b['id'],))
                    pays = cursor.fetchall()
                    if pays:
                        print(f"\n  [sale_bill_pay_log] 支付流水（{len(pays)} 条）:")
                        for p in pays:
                            print(f"    {p['pay_time']} | {p['login_user']} | "
                                  f"{p['pay_method']} | {p['pay_money']}")
                    else:
                        print(f"\n  [sale_bill_pay_log] 支付流水: 无")

                    # ── 推送日志
                    cursor.execute("""
                        SELECT id, content, revicers, send_time, type
                        FROM sale_notify_log
                        WHERE bill_id = %s
                        ORDER BY send_time DESC
                    """, (b['id'],))
                    notifies = cursor.fetchall()
                    if notifies:
                        print(f"\n  [sale_notify_log] 推送记录（{len(notifies)} 条）:")
                        for n in notifies:
                            tp = {0: "微信公众号", 1: "邮箱"}.get(n['type'], "?")
                            print(f"    {n['send_time']} | {tp} | 接收人: {n['revicers']} | {n['content']}")
                    else:
                        print(f"\n  [sale_notify_log] 推送记录: 无")

    finally:
        conn.close()


if __name__ == "__main__":
    run()
