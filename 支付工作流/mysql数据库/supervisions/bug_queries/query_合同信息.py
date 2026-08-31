#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
查询合同信息 — sale_contract / sale_contract_bg / sale_contract_xy / sale_contract_yq
用途：按合同编号、俱乐部ID、签约类型等条件查询合同及其关联的变更/续签/延期记录

使用方式：
  python query_合同信息.py --contract_no YZ20260701
  python query_合同信息.py --club_id 123
  python query_合同信息.py --contract_id 100
  python query_合同信息.py --sign_type 1
  python query_合同信息.py --recent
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


def run():
    if not DB_PASSWORD:
        print("⚠️ 请设置环境变量 DB_PASSWORD")
        sys.exit(1)

    parser = argparse.ArgumentParser(description="查询合同信息")
    parser.add_argument("--contract_no", default="", help="合同编号")
    parser.add_argument("--club_id", type=int, default=0, help="俱乐部ID")
    parser.add_argument("--contract_id", type=int, default=0, help="合同ID(sale_contract.id)")
    parser.add_argument("--sign_type", type=int, default=-1, help="签约类型: 1=首次签约, 2=到期续签, 3=政策续签")
    parser.add_argument("--mode", type=int, default=-1, help="合作模式: 1=租赁, 2=购买, 3=年租, 4=借用")
    parser.add_argument("--recent", action="store_true", help="查询最近10条合同")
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
            # ── 1. 查询 sale_contract 主表 ─
            conditions = []
            params = []
            if args.contract_no:
                conditions.append("contract_no = %s")
                params.append(args.contract_no)
            if args.club_id:
                conditions.append("club_id = %s")
                params.append(args.club_id)
            if args.contract_id:
                conditions.append("id = %s")
                params.append(args.contract_id)
            if args.sign_type >= 0:
                conditions.append("sign_type = %s")
                params.append(args.sign_type)
            if args.mode >= 0:
                conditions.append("mode = %s")
                params.append(args.mode)

            where = " AND ".join(conditions) if conditions else "1=1"
            if args.recent and not conditions:
                order = "ORDER BY id DESC"
            else:
                order = "ORDER BY id DESC"

            sql = f"""
                SELECT id, club_id, contract_no, mode, sign_type, add_type, enabled,
                       device_count, month_money, charging_begin_time, bill_day,
                       charging_end_time, month, month_payed, total_money, total_deposit,
                       start_date, end_date, contract_money, total_device_money,
                       sale_note, manager, rent_name,
                       original_id, bill_begin_date, bill_json,
                       create_time, update_time
                FROM sale_contract
                WHERE {where}
                {order}
                LIMIT {args.limit}
            """
            cursor.execute(sql, tuple(params))
            contracts = cursor.fetchall()

            print(f"\n=== sale_contract 合同主表（{len(contracts)} 条）===")
            if not contracts:
                print("  （无数据）")
            else:
                for c in contracts:
                    print(f"\n  {'─'*60}")
                    print(f"  合同ID: {c['id']}  编号: {c['contract_no']}")
                    print(f"  俱乐部: {c['club_id']}  负责人: {c['manager']}")
                    print(f"  合作模式: {MODE_MAP.get(c['mode'], '?')}({c['mode']})")
                    print(f"  签约类型: {SIGN_TYPE_MAP.get(c['sign_type'], '?')}({c['sign_type']})")
                    print(f"  合同类型: {ADD_TYPE_MAP.get(c['add_type'], '?')}({c['add_type']})")
                    print(f"  生效状态: {ENABLED_MAP.get(c['enabled'], '?')}({c['enabled']})")
                    print(f"  设备数量: {c['device_count']}  每月缴费: {c['month_money']}")
                    print(f"  合同金额: {c['contract_money']}  收款总额: {c['total_money']}")
                    print(f"  押金总额: {c['total_deposit']}  设备总金额: {c['total_device_money']}")
                    print(f"  计费开始: {c['charging_begin_time']}  计费结束: {c['charging_end_time']}")
                    print(f"  合同周期: {c['start_date']} ~ {c['end_date']}")
                    print(f"  总期数: {c['month']}  已缴期数: {c['month_payed']}  账单日: {c['bill_day']}")
                    if c['original_id']:
                        print(f"  原合同ID: {c['original_id']}  账单生效: {c['bill_begin_date']}")
                    if c['sale_note']:
                        print(f"  活动备注: {c['sale_note']}")
                    if c['rent_name']:
                        print(f"  借用方: {c['rent_name']}")
                    print(f"  创建: {c['create_time']}  更新: {c['update_time']}")

                    # ── 2. 查询关联的押金/保证金账单 ─
                    cursor.execute("""
                        SELECT id, money, money_in, money_refund, money_income,
                               category, status, rent_name, note, create_time
                        FROM sale_deposit
                        WHERE contract_no = %s
                        ORDER BY id
                    """, (c['contract_no'],))
                    deposits = cursor.fetchall()
                    if deposits:
                        print(f"\n  [sale_deposit] 押金/保证金账单（{len(deposits)} 条）:")
                        for d in deposits:
                            cat_desc = {0: "月租", 1: "借用", 2: "保证金"}.get(d['category'], "?")
                            st_desc = {0: "待生效", 1: "待支付", 2: "已支付"}.get(d['status'], "?")
                            print(f"    id={d['id']} 金额={d['money']} 入账={d['money_in']} "
                                  f"已退={d['money_refund']} 转收入={d['money_income']} "
                                  f"类型={cat_desc} 状态={st_desc} 时间={d['create_time']}")
                    else:
                        print(f"\n  [sale_deposit] 押金/保证金账单: 无")

                    # ─── 3. 查询关联的费用账单 ─
                    cursor.execute("""
                        SELECT id, bill_no, bill_type, money, money_updated, status,
                               begin_date, end_date, add_content, create_time
                        FROM sale_bill
                        WHERE contract_id = %s
                        ORDER BY bill_no
                    """, (c['id'],))
                    bills = cursor.fetchall()
                    if bills:
                        print(f"\n  [sale_bill] 费用账单（{len(bills)} 条）:")
                        for b in bills:
                            bt_desc = {0: "月租", 1: "年租", 2: "购买", 3: "其它", 4: "分账"}.get(b['bill_type'], "?")
                            st_desc = {0: "待生效", 1: "待支付", 2: "已支付", 3: "已逾期",
                                       4: "已停用", 5: "已终止", 6: "被变更取代"}.get(b['status'], "?")
                            print(f"    id={b['id']} 期数={b['bill_no']} 类型={bt_desc} "
                                  f"金额={b['money']} 状态={st_desc} "
                                  f"周期={b['begin_date']}~{b['end_date']}")
                    else:
                        print(f"\n  [sale_bill] 费用账单: 无")

            # ─── 4. 查询变更合同 ─
            print(f"\n=== sale_contract_bg 变更合同 ===")
            cursor.execute("""
                SELECT contract_id, contract_no, total_deposit, start_date, end_date, create_time
                FROM sale_contract_bg
                ORDER BY create_time DESC
                LIMIT %s
            """, (args.limit,))
            bg_rows = cursor.fetchall()
            if bg_rows:
                for r in bg_rows:
                    print(f"  原合同ID={r['contract_id']} 编号={r['contract_no']} "
                          f"押金={r['total_deposit']} 周期={r['start_date']}~{r['end_date']}")
            else:
                print("  （无数据）")

            # ─── 5. 查询续签合同 ─
            print(f"\n=== sale_contract_xy 续签合同 ===")
            cursor.execute("""
                SELECT contract_id, contract_no, total_deposit, start_date, end_date, create_time
                FROM sale_contract_xy
                ORDER BY create_time DESC
                LIMIT %s
            """, (args.limit,))
            xy_rows = cursor.fetchall()
            if xy_rows:
                for r in xy_rows:
                    print(f"  原合同ID={r['contract_id']} 编号={r['contract_no']} "
                          f"押金={r['total_deposit']} 周期={r['start_date']}~{r['end_date']}")
            else:
                print("  （无数据）")

            # ─── 6. 查询延期合同 ─
            print(f"\n=== sale_contract_yq 延期合同 ===")
            cursor.execute("""
                SELECT contract_id, days, free_days, delay_pay, create_time
                FROM sale_contract_yq
                ORDER BY create_time DESC
                LIMIT %s
            """, (args.limit,))
            yq_rows = cursor.fetchall()
            if yq_rows:
                for r in yq_rows:
                    print(f"  原合同ID={r['contract_id']} 延期={r['days']}天 "
                          f"免费={r['free_days']}天 延期缴费={r['delay_pay']}")
            else:
                print("  （无数据）")

    finally:
        conn.close()


if __name__ == "__main__":
    run()
