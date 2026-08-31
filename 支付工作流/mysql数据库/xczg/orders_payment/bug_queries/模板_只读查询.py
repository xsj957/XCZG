#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
xczg 数据库只读查询脚本模板
用途：Bug排查时快速查数据，复制此模板修改SQL即可
⚠️ 所有查询均为只读，禁止 INSERT/DELETE/UPDATE

使用方式：
  1. 复制此文件到 bug_queries/ 目录，改名为 bug_xxx_描述.py
  2. 修改 SQL 变量
  3. 运行：python bug_queries/bug_xxx_描述.py
"""

import os
import sys
import pymysql

# ─── 连接配置 ──────────────────────────────────────────
DB_HOST = os.environ.get("DB_HOST", "121.40.243.17")
DB_PORT = int(os.environ.get("DB_PORT", "3306"))
DB_USER = os.environ.get("DB_USER", "linjiakun")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "")  # ← 设置环境变量 DB_PASSWORD
DB_NAME = "xczg"

# ─── 你的查询SQL ────────────────────────────────────────
SQL = """
SELECT id, merchant_order_id, status, price/100 AS price_yuan, channel_code, create_time
FROM pay_order
WHERE create_time >= '2026-07-01' AND store_no = '732739'
ORDER BY create_time DESC
LIMIT 10
"""

# ─── 执行 ──────────────────────────────────────────────
def run():
    if not DB_PASSWORD:
        print("⚠️ 请设置环境变量 DB_PASSWORD")
        print("  Windows CMD:  set DB_PASSWORD=你的密码")
        print("  PowerShell:   $env:DB_PASSWORD='你的密码'")
        sys.exit(1)

    print(f"🔗 连接 {DB_HOST}:{DB_PORT}/{DB_NAME} ...")
    conn = pymysql.connect(
        host=DB_HOST, port=DB_PORT, user=DB_USER, password=DB_PASSWORD,
        database=DB_NAME, charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=30, read_timeout=60,
    )

    try:
        with conn.cursor() as cursor:
            cursor.execute(SQL)
            rows = cursor.fetchall()
            col_names = [desc[0] for desc in cursor.description]

            if not rows:
                print("（无数据）")
                return

            # 打印结果
            widths = {}
            for col in col_names:
                widths[col] = max(len(col), max(len(str(r.get(col, ""))) for r in rows[:30]))
                widths[col] = min(widths[col], 40)

            header = " | ".join(col.ljust(widths[col]) for col in col_names)
            sep = "-+-".join("-" * widths[col] for col in col_names)
            print(f"\n{header}\n{sep}")
            for row in rows[:30]:
                print(" | ".join(str(row.get(c, "NULL"))[:widths[c]].ljust(widths[c]) for c in col_names))
            print(f"\n共 {len(rows)} 行")

    finally:
        conn.close()

if __name__ == "__main__":
    run()
