#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
xczg 超级赛事查询工具
用途：查询超级赛事相关的报名、比赛、积分等数据

使用方式：
  python query_赛事列表.py --store_no 732739
  python query_赛事列表.py --event_no EVENT20260714001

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


def query_event_list(store_no=None, status=None):
    print_section("赛事列表")
    sql = """
        SELECT id, event_no, event_name, event_type, status,
               store_no, start_time, end_time,
               max_participants, current_participants,
               entry_fee, prize_pool, create_time
        FROM super_event_info
        WHERE 1=1
    """
    params = []
    if store_no:
        sql += " AND store_no = %s"
        params.append(store_no)
    if status is not None:
        sql += " AND status = %s"
        params.append(status)
    sql += " ORDER BY create_time DESC LIMIT 50"

    conn = get_conn()
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, params)
            rows = cursor.fetchall()
            if not rows:
                print("  未找到赛事记录")
                return
            for row in rows:
                status_names = {0: "未开始", 1: "报名中", 2: "进行中", 3: "已结束", 4: "已取消"}
                type_names = {0: "未知", 1: "个人赛", 2: "团体赛", 3: "邀请赛"}
                print()
                print("  赛事编号：" + str(row["event_no"]))
                print("  赛事名称：" + str(row["event_name"]))
                print("  赛事类型：" + type_names.get(row["event_type"], "未知"))
                print("  赛事状态：" + status_names.get(row["status"], "未知"))
                print("  所属门店：" + str(row["store_no"] or "无"))
                print("  开始时间：" + str(row["start_time"] or "未设置"))
                print("  结束时间：" + str(row["end_time"] or "未设置"))
                print("  参赛人数：" + str(row["current_participants"]) + "/" + str(row["max_participants"]))
                print("  报名费用：" + str(row["entry_fee"]) + " 元")
                print("  奖金池：" + str(row["prize_pool"]) + " 元")
    finally:
        conn.close()


def query_event_detail(event_no):
    print_section("赛事详情 - " + event_no)
    sql = "SELECT * FROM super_event_info WHERE event_no = %s"
    conn = get_conn()
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, [event_no])
            row = cursor.fetchone()
            if not row:
                print("  未找到该赛事")
                return
            for key, value in row.items():
                print("  " + str(key) + ": " + safe_val(value))
    finally:
        conn.close()


def query_registration_list(event_no):
    print_section("报名列表 - " + event_no)
    sql = """
        SELECT r.registration_no, r.event_no,
               r.golfer_no, r.golfer_name, r.golfer_mobile,
               r.status, r.payment_status, r.payment_price,
               r.team_no, r.team_name, r.seed_number, r.group_name,
               r.create_time
        FROM super_event_registration r
        WHERE r.event_no = %s
        ORDER BY r.create_time ASC
    """
    conn = get_conn()
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, [event_no])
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
                print("  报名编号：" + str(row["registration_no"]))
                print("    球友编号：" + str(row["golfer_no"]))
                print("    球友姓名：" + str(row["golfer_name"] or "未知"))
                print("    球友手机：" + str(row["golfer_mobile"] or "未知"))
                print("    报名状态：" + status_names.get(row["status"], "未知"))
                print("    支付状态：" + payment_names.get(row["payment_status"], "未知"))
                print("    支付金额：" + str(row["payment_price"]) + " 元")
                if row["team_name"]:
                    print("    团队名称：" + str(row["team_name"]))
                if row["group_name"]:
                    print("    分组：" + str(row["group_name"]))
                print("    报名时间：" + str(row["create_time"]))
                print()
    finally:
        conn.close()


def query_score_ranking(event_no):
    print_section("积分排行榜 - " + event_no)
    sql = """
        SELECT s.*, r.golfer_name, r.team_name
        FROM super_event_score s
        LEFT JOIN super_event_registration r ON s.registration_no = r.registration_no
        WHERE s.event_no = %s
        ORDER BY s.total_score DESC, s.point_difference DESC, s.total_points DESC
        LIMIT 100
    """
    conn = get_conn()
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, [event_no])
            rows = cursor.fetchall()
            if not rows:
                print("  未找到积分记录")
                return
            print()
            header = "  排名    姓名      积分    胜    负    平    场次    净胜分"
            print(header)
            print("  " + "-" * 50)
            for i, row in enumerate(rows, 1):
                rank = row["rank"] or i
                name = (row["golfer_name"] or "未知")[:8]
                line = "  " + str(rank).ljust(4) + " " + name.ljust(10) + " " + str(row["total_score"]).ljust(6) + " " + str(row["wins"]).ljust(4) + " " + str(row["losses"]).ljust(4) + " " + str(row["draws"]).ljust(4) + " " + str(row["total_matches"]).ljust(6) + " " + str(row["point_difference"]).ljust(6)
                print(line)
    finally:
        conn.close()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="xczg 超级赛事查询工具")
    parser.add_argument("--store_no", help="门店编号")
    parser.add_argument("--event_no", help="赛事编号")
    parser.add_argument("--golfer_no", help="球友编号")
    parser.add_argument("--status", type=int, help="赛事状态筛选")
    parser.add_argument("--type", choices=["list", "detail", "registration", "score"],
                        default="list", help="查询类型")
    args = parser.parse_args()
    if args.type == "list":
        query_event_list(store_no=args.store_no, status=args.status)
    elif args.type == "detail":
        if not args.event_no:
            print("请指定 --event_no")
            sys.exit(1)
        query_event_detail(args.event_no)
    elif args.type == "registration":
        if not args.event_no:
            print("请指定 --event_no")
            sys.exit(1)
        query_registration_list(args.event_no)
    elif args.type == "score":
        if not args.event_no:
            print("请指定 --event_no")
            sys.exit(1)
        query_score_ranking(args.event_no)
