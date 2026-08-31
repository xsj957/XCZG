#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
supervisions 数据库全面分析脚本
重点关注：合同、账单、分账相关表
"""

import pymysql
import json
from collections import defaultdict

DB_CONFIG = {
    'host': '121.40.243.17',
    'port': 3306,
    'user': 'linjiakun',
    'password': 'Ljk@123456',
    'database': 'supervisions',
    'charset': 'utf8mb4'
}

def get_conn():
    return pymysql.connect(**DB_CONFIG, cursorclass=pymysql.cursors.DictCursor)

def get_all_tables():
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT TABLE_NAME, TABLE_COMMENT, TABLE_ROWS,
               ROUND(DATA_LENGTH/1024/1024, 2) as DATA_MB,
               ROUND(INDEX_LENGTH/1024/1024, 2) as INDEX_MB
        FROM INFORMATION_SCHEMA.TABLES
        WHERE TABLE_SCHEMA = 'supervisions'
        ORDER BY TABLE_NAME
    """)
    tables = cursor.fetchall()
    conn.close()
    return tables

def get_table_columns(table_name):
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT COLUMN_NAME, COLUMN_TYPE, IS_NULLABLE, COLUMN_DEFAULT, COLUMN_COMMENT
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_SCHEMA = 'supervisions' AND TABLE_NAME = %s
        ORDER BY ORDINAL_POSITION
    """, [table_name])
    cols = cursor.fetchall()
    conn.close()
    return cols

def get_enum_values(table_name, column_name):
    """获取枚举字段的分布"""
    conn = get_conn()
    cursor = conn.cursor()
    try:
        cursor.execute(f"SELECT `{column_name}`, COUNT(*) as cnt FROM `{table_name}` GROUP BY `{column_name}` ORDER BY cnt DESC")
        rows = cursor.fetchall()
        conn.close()
        return rows
    except:
        conn.close()
        return []

def get_sample_data(table_name, limit=3):
    conn = get_conn()
    cursor = conn.cursor()
    try:
        cursor.execute(f"SELECT * FROM `{table_name}` LIMIT {limit}")
        rows = cursor.fetchall()
        conn.close()
        return rows
    except:
        conn.close()
        return []

# 核心业务表（合同/账单/分账相关）
CORE_TABLES = [
    'sale_contract',      # 销售合同
    'sale_bill',          # 账单表
    'sale_deposit',       # 保证金表
    'sale_contract_bg',   # 变更合同
    'sale_contract_xy',   # 续签合同
    'sale_contract_yq',   # 延期合同
    'sale_notify_log',    # 推送日志
    'sale_push',          # 推送人
    'sale_push_currency', # 通用推送人
    'sale_push_map',      # 推送映射
    'sale_bill_edit_log', # 账单操作日志
    'sale_deposit_edit_log', # 保证金操作日志
    'sale_bill_pay_log',  # 账单支付流水
    'sale_merinfo',       # 俱乐部账单配置
    'club_top',           # 俱乐部表
]

def main():
    print("=" * 80)
    print("  supervisions 数据库全面分析报告")
    print("  重点：合同、账单、分账业务")
    print("=" * 80)

    # 1. 获取所有表
    tables = get_all_tables()
    print(f"\n=== 数据库概览 ===")
    print(f"总表数: {len(tables)}")
    total_rows = sum(t['TABLE_ROWS'] for t in tables if t['TABLE_ROWS'])
    total_mb = sum((t['DATA_MB'] or 0) + (t['INDEX_MB'] or 0) for t in tables)
    print(f"总数据量: 约 {total_rows:,} 行, {total_mb:.0f} MB")

    # 2. 分析核心表
    print(f"\n{'='*80}")
    print("  核心业务表分析（合同/账单/分账）")
    print(f"{'='*80}")

    for table_info in tables:
        tname = table_info['TABLE_NAME']
        if tname in CORE_TABLES:
            print(f"\n{'─'*60}")
            print(f"📋 {tname} - {table_info['TABLE_COMMENT'] or '无注释'}")
            print(f"   数据量: {table_info['TABLE_ROWS']:,} 行 | 数据: {table_info['DATA_MB']}MB | 索引: {table_info['INDEX_MB']}MB")
            print(f"{'─'*60}")

            # 获取字段
            cols = get_table_columns(tname)
            print(f"\n{'字段名':<25} {'类型':<20} {'可空':<5} {'默认值':<10} {'注释'}")
            print("-" * 100)
            for col in cols:
                nullable = 'YES' if col['IS_NULLABLE'] == 'YES' else 'NO'
                default = str(col['COLUMN_DEFAULT']) if col['COLUMN_DEFAULT'] is not None else 'NULL'
                comment = col['COLUMN_COMMENT'] or ''
                print(f"{col['COLUMN_NAME']:<25} {col['COLUMN_TYPE']:<20} {nullable:<5} {default:<10} {comment}")

            # 获取枚举字段分布
            enum_cols = [c for c in cols if c['COLUMN_TYPE'] in ('int', 'tinyint', 'smallint', 'bigint')
                        and c['COLUMN_NAME'] in ('mode', 'status', 'bill_status', 'bill_type',
                                                  'category', 'pay_method', 'type', 'enabled',
                                                  'add_type', 'sign_type', 'binded')]

            if enum_cols:
                print(f"\n   📊 枚举字段分布:")
                for col in enum_cols[:6]:  # 最多显示6个
                    values = get_enum_values(tname, col['COLUMN_NAME'])
                    if values:
                        dist = ', '.join([f"{v[col['COLUMN_NAME']]}={v['cnt']}" for v in values[:5]])
                        print(f"      {col['COLUMN_NAME']}: {dist}")

    # 3. 找出与分账相关的表
    print(f"\n{'='*80}")
    print("  分账相关表")
    print(f"{'='*80}")

    share_tables = [t for t in tables if 'share' in t['TABLE_NAME'].lower()
                   or '分账' in (t['TABLE_COMMENT'] or '')]

    if share_tables:
        for t in share_tables:
            print(f"\n📋 {t['TABLE_NAME']} - {t['TABLE_COMMENT']}")
            cols = get_table_columns(t['TABLE_NAME'])
            for col in cols:
                if col['COLUMN_COMMENT']:
                    print(f"   {col['COLUMN_NAME']}: {col['COLUMN_COMMENT']}")
    else:
        print("  未找到独立的分账表，分账逻辑可能在 sale_bill 表中（bill_type=4）")

    # 4. 业务关联分析
    print(f"\n{'='*80}")
    print("  业务关联关系")
    print(f"{'='*80}")
    print("""
  合同生命周期：
  ┌─────────────┐     ┌──────────────┐     ┌──────────────┐
  │ 新增合同     │────→│ 变更合同(bg)  │────→│ 续签合同(xy)  │
  │ add_type=0  │     │ add_type=1   │     │ add_type=2   │
  ──────┬──────┘     └──────────────┘     └──────────────┘
         │
         ↓ 生效后(enabled=1) + 保证金>0
  ┌──────────────┐
  │ 生成保证金账单 │──→ sale_deposit
  │ (不再推送)    │
  ──────────────┘
         │
         ↓ 按账单日生成
  ┌──────────────┐
  │ 生成月租账单   │──→ sale_bill (bill_type=0)
  └──────────────┘
         │
         ↓ 支付
  ┌──────────────┐
  │ 支付流水记录   │──→ sale_bill_pay_log
  └──────────────┘
         │
         ↓ 推送通知
  ┌──────────────┐
  │ 推送日志      │──→ sale_notify_log
  └──────────────┘

  分账模式(mode=6)：
  - 账单类型 bill_type=4 (计分系统分账账单)
  - 分账字段: share_count(分账设备数), share_no(分账编码)
  """)

if __name__ == '__main__':
    main()
