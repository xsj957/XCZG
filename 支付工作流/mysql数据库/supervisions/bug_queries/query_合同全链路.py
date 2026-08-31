#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
合同全链路追踪 — 按合同编号或合同ID追踪完整数据链路
用途：输入一个合同编号，查出该合同关联的所有数据（押金账单、费用账单、推送记录、操作日志、支付流水）

使用方式：
  python query_合同全链路.py --contract_no YZ20260701
  python query_合同全链路.py --contract_id 100
  python query_合同全链路.py --club_id 123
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

MODE_MAP = {1: "租赁(月租)", 2: "购买", 3: "年租", 4: "借用"}
SIGN_TYPE_MAP = {0: "未知(历史)", 1: "首次签约", 2: "到期续签", 3: "政策续签"}
ADD_TYPE_MAP = {0: "原合同(新增)", 1: "变更合同", 2: "续约合同"}
ENABLED_MAP = {0: "未生效", 1: "已生效"}
BILL_TYPE_MAP = {0: "月租账单", 1: "年租账单", 2: "购买账单", 3: "其它账单", 4: "分账账单"}
BILL_STATUS_MAP = {0: "待生效", 1: "待支付", 2: "已支付", 3: "已逾期",
                   4: "已停用", 5: "已终止", 6: "被变更取代"}
DEPOSIT_CAT_MAP = {0: "月租", 1: "借用", 2: "保证金"}
DEPOSIT_STATUS_MAP = {0: "待生效", 1: "待支付", 2: "已支付"}
NOTIFY_TYPE_MAP = {0: "微信公众号", 1: "邮箱"}


def run():
    if not DB_PASSWORD:
        print("⚠️ 请设置环境变量 DB_PASSWORD")
        sys.exit(1)

    parser = argparse.ArgumentParser(description="合同全链路追踪")
    parser.add_argument("--contract_no", default="", help="合同编号")
    parser.add_argument("--contract_id", type=int, default=0, help="合同ID(sale_contract.id)")
    parser.add_argument("--club_id", type=int, default=0, help="俱乐部ID(查该俱乐部所有合同链路)")
    args = parser.parse_args()

    if not args.contract_no and not args.contract_id and not args.club_id:
        print("⚠️ 请指定 --contract_no / --contract_id / --club_id 之一")
        sys.exit(1)

    conn = pymysql.connect(
        host=DB_HOST, port=DB_PORT, user=DB_USER, password=DB_PASSWORD,
        database=DB_NAME, charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=30, read_timeout=60,
    )

    try:
        with conn.cursor() as cursor:
            # ── 步骤1: 查合同主表 ──
            conditions = []
            params = []
            if args.contract_no:
                conditions.append("contract_no = %s")
                params.append(args.contract_no)
            if args.contract_id:
                conditions.append("id = %s")
                params.append(args.contract_id)
            if args.club_id:
                conditions.append("club_id = %s")
                params.append(args.club_id)

            where = " AND ".join(conditions)
            cursor.execute(f"""
                SELECT * FROM sale_contract WHERE {where} ORDER BY id
            """, tuple(params))
            contracts = cursor.fetchall()

            if not contracts:
                print("⚠️ 未找到匹配的合同")
                return

            print(f"📋 找到 {len(contracts)} 个合同，开始全链路追踪\n")

            for c in contracts:
                print(f"{'═'*70}")
                print(f"📄 合同: {c['contract_no']} (ID={c['id']})")
                print(f"{'═'*70}")
                print(f"  俱乐部: {c['club_id']}  负责人: {c['manager']}")
                print(f"  模式: {MODE_MAP.get(c['mode'], '?')}  "
                      f"签约: {SIGN_TYPE_MAP.get(c['sign_type'], '?')}  "
                      f"类型: {ADD_TYPE_MAP.get(c['add_type'], '?')}  "
                      f"生效: {ENABLED_MAP.get(c['enabled'], '?')}")
                print(f"  金额: 合同={c['contract_money']} 收款={c['total_money']} "
                      f"押金/保证金={c['total_deposit']} 设备={c['total_device_money']}")
                print(f"  周期: {c['start_date']} ~ {c['end_date']}  "
                      f"期数: {c['month_payed']}/{c['month']}  账单日: 每月{c['bill_day']}日")
                if c['original_id']:
                    print(f"  关联: 原合同ID={c['original_id']} 账单生效={c['bill_begin_date']}")

                # ── 步骤2: 押金/保证金账单 ──
                cursor.execute("""
                    SELECT * FROM sale_deposit WHERE contract_no = %s ORDER BY id
                """, (c['contract_no'],))
                deposits = cursor.fetchall()
                print(f"\n   sale_deposit 保证金账单（{len(deposits)} 条）:")
                if deposits:
                    for d in deposits:
                        print(f"    id={d['id']} 金额={d['money']} 入账={d['money_in']} "
                              f"已退={d['money_refund']} 转收入={d['money_income']} "
                              f"类别={DEPOSIT_CAT_MAP.get(d['category'], '?')} "
                              f"状态={DEPOSIT_STATUS_MAP.get(d['status'], '?')}")
                else:
                    print(f"    （无）")

                # ── 步骤3: 费用账单 ──
                cursor.execute("""
                    SELECT * FROM sale_bill WHERE contract_id = %s ORDER BY bill_no
                """, (c['id'],))
                bills = cursor.fetchall()
                print(f"\n  📊 sale_bill 费用账单（{len(bills)} 条）:")
                if bills:
                    for b in bills:
                        print(f"    id={b['id']} 期数={b['bill_no']} 类型={BILL_TYPE_MAP.get(b['bill_type'], '?')} "
                              f"金额={b['money']} 状态={BILL_STATUS_MAP.get(b['status'], '?')} "
                              f"周期={b['begin_date']}~{b['end_date']}")
                else:
                    print(f"    （无）")

                # ── 步骤4: 推送日志（关联sale_bill）
                bill_ids = [b['id'] for b in bills]
                if bill_ids:
                    placeholders = ",".join(["%s"] * len(bill_ids))
                    cursor.execute(f"""
                        SELECT * FROM sale_notify_log
                        WHERE bill_id IN ({placeholders})
                        ORDER BY send_time DESC
                    """, tuple(bill_ids))
                    notifies = cursor.fetchall()
                    print(f"\n  🔔 sale_notify_log 推送日志（{len(notifies)} 条）:")
                    if notifies:
                        for n in notifies:
                            print(f"    id={n['id']} bill_id={n['bill_id']} 类型={NOTIFY_TYPE_MAP.get(n['type'], '?')} "
                                  f"时间={n['send_time']} 接收人={n['revicers']}")
                    else:
                        print(f"    （无推送记录）")
                else:
                    print(f"\n  🔔 sale_notify_log 推送日志: 无关联账单，跳过")

                # ── 步骤5: 操作记录 ──
                # sale_bill_edit_log
                if bill_ids:
                    placeholders = ",".join(["%s"] * len(bill_ids))
                    cursor.execute(f"""
                        SELECT * FROM sale_bill_edit_log
                        WHERE bill_id IN ({placeholders})
                        ORDER BY update_time DESC
                    """, tuple(bill_ids))
                    edit_logs = cursor.fetchall()
                    print(f"\n  📝 sale_bill_edit_log 账单操作记录（{len(edit_logs)} 条）:")
                    if edit_logs:
                        for el in edit_logs:
                            print(f"    bill_id={el['bill_id']} 时间={el['update_time']} "
                                  f"操作人={el['login_user']} 项目={el['item']} 内容={el['content']}")
                    else:
                        print(f"    （无）")

                # sale_deposit_edit_log
                deposit_ids = [d['id'] for d in deposits]
                if deposit_ids:
                    placeholders = ",".join(["%s"] * len(deposit_ids))
                    cursor.execute(f"""
                        SELECT * FROM sale_deposit_edit_log
                        WHERE deposit_id IN ({placeholders})
                        ORDER BY update_time DESC
                    """, tuple(deposit_ids))
                    dep_logs = cursor.fetchall()
                    print(f"\n  📝 sale_deposit_edit_log 保证金操作记录（{len(dep_logs)} 条）:")
                    if dep_logs:
                        for el in dep_logs:
                            print(f"    deposit_id={el['deposit_id']} 时间={el['update_time']} "
                                  f"操作人={el['login_user']} 项目={el['item']} 内容={el['content']}")
                    else:
                        print(f"    （无）")

                # ── 步骤6: 支付流水 ─
                if bill_ids:
                    placeholders = ",".join(["%s"] * len(bill_ids))
                    cursor.execute(f"""
                        SELECT * FROM sale_bill_pay_log
                        WHERE bill_id IN ({placeholders})
                        ORDER BY pay_time DESC
                    """, tuple(bill_ids))
                    pay_logs = cursor.fetchall()
                    print(f"\n  💰 sale_bill_pay_log 支付流水（{len(pay_logs)} 条）:")
                    if pay_logs:
                        for pl in pay_logs:
                            print(f"    bill_id={pl['bill_id']} 时间={pl['pay_time']} "
                                  f"方式={pl['pay_method']} 金额={pl['pay_money']} 操作人={pl['login_user']}")
                    else:
                        print(f"    （无）")

                # ── 步骤7: 变更/续签/延期关联 ─
                print(f"\n  🔗 关联合同:")
                cursor.execute("""
                    SELECT contract_id, contract_no, total_deposit FROM sale_contract_bg
                    WHERE contract_id = %s
                """, (c['id'],))
                bg = cursor.fetchall()
                if bg:
                    for r in bg:
                        print(f"    [变更] id={r['contract_id']} 编号={r['contract_no']} 押金={r['total_deposit']}")
                else:
                    print(f"    [变更] 无")

                cursor.execute("""
                    SELECT contract_id, contract_no, total_deposit FROM sale_contract_xy
                    WHERE contract_id = %s
                """, (c['id'],))
                xy = cursor.fetchall()
                if xy:
                    for r in xy:
                        print(f"    [续签] id={r['contract_id']} 编号={r['contract_no']} 押金={r['total_deposit']}")
                else:
                    print(f"    [续签] 无")

                cursor.execute("""
                    SELECT contract_id, days, free_days, delay_pay FROM sale_contract_yq
                    WHERE contract_id = %s
                """, (c['id'],))
                yq = cursor.fetchall()
                if yq:
                    for r in yq:
                        print(f"    [延期] id={r['contract_id']} 延期={r['days']}天 免费={r['free_days']}天 缴费={r['delay_pay']}")
                else:
                    print(f"    [延期] 无")

                print()

    finally:
        conn.close()


if __name__ == "__main__":
    run()
