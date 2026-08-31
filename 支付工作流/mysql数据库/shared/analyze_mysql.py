#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MySQL 数据库结构分析工具
用途：连接 MySQL 数据库，分析指定库中所有表的结构、索引、数据量和样本数据
特点：不导出整个数据库，只读取元数据和少量样本行，速度快、风险低
输出：Markdown 格式的分析报告

使用方式：
  方式一（命令行）：
    python analyze_mysql.py --host 127.40.242.17 --port 3306 --user root --password xxx --database xczg

  方式二（环境变量）：
    set DB_HOST=127.40.242.17
    set DB_PORT=3306
    set DB_USER=root
    set DB_PASSWORD=xxx
    set DB_NAME=xczg
    python analyze_mysql.py

  方式三（只分析特定表）：
    python analyze_mysql.py --tables infra_api_access_log,infra_api_error_log

依赖：
    pip install pymysql
"""

import os
import sys
import argparse
import pymysql
from datetime import datetime
from collections import defaultdict


def get_connection(host, port, user, password, database):
    """建立 MySQL 连接"""
    return pymysql.connect(
        host=host,
        port=port,
        user=user,
        password=password,
        database=database,
        charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=30,
        read_timeout=60,
    )


def get_tables(conn, database):
    """获取数据库中所有表名"""
    with conn.cursor() as cursor:
        # SHOW TABLES 不接受参数化查询，库名需用反引号包裹
        cursor.execute(f"SHOW TABLES FROM `{database}`")
        key = f"Tables_in_{database}"
        return [row[key] for row in cursor.fetchall()]


def get_table_status(conn, database):
    """获取所有表的状态信息（行数、大小、引擎等）"""
    with conn.cursor() as cursor:
        # SHOW TABLE STATUS 不接受参数化查询，库名需用反引号包裹
        cursor.execute(f"SHOW TABLE STATUS FROM `{database}`")
        rows = cursor.fetchall()
        return {row['Name']: row for row in rows}


def get_columns(conn, database, table):
    """获取表的所有列定义"""
    with conn.cursor() as cursor:
        cursor.execute(
            """
            SELECT
                COLUMN_NAME,
                DATA_TYPE,
                CHARACTER_MAXIMUM_LENGTH,
                NUMERIC_PRECISION,
                NUMERIC_SCALE,
                IS_NULLABLE,
                COLUMN_DEFAULT,
                COLUMN_COMMENT,
                COLUMN_KEY,
                EXTRA,
                ORDINAL_POSITION
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s
            ORDER BY ORDINAL_POSITION
            """,
            (database, table),
        )
        return cursor.fetchall()


def get_indexes(conn, database, table):
    """获取表的所有索引信息"""
    with conn.cursor() as cursor:
        cursor.execute(
            """
            SELECT
                INDEX_NAME,
                COLUMN_NAME,
                NON_UNIQUE,
                SEQ_IN_INDEX,
                INDEX_TYPE
            FROM INFORMATION_SCHEMA.STATISTICS
            WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s
            ORDER BY INDEX_NAME, SEQ_IN_INDEX
            """,
            (database, table),
        )
        return cursor.fetchall()


def get_sample(conn, table, limit=3):
    """获取表的样本数据"""
    with conn.cursor() as cursor:
        cursor.execute(f"SELECT * FROM `{table}` LIMIT %s", (limit,))
        return cursor.fetchall()


def safe_format_value(value, max_length=200):
    """安全格式化样本值，避免 BLOB/长文本破坏输出"""
    if value is None:
        return "NULL"
    if isinstance(value, bytes):
        return f"<bytes len={len(value)}>"
    text = str(value)
    if len(text) > max_length:
        text = text[:max_length] + "..."
    # Markdown 表格中需要转义 |
    text = text.replace("|", "\\|").replace("\n", " ").replace("\r", " ")
    return text


def format_size(bytes_size):
    """将字节转换为可读大小"""
    if bytes_size is None:
        return "-"
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if bytes_size < 1024:
            return f"{bytes_size:.2f} {unit}"
        bytes_size /= 1024
    return f"{bytes_size:.2f} PB"


def build_index_summary(indexes):
    """整理索引信息，按索引名分组"""
    grouped = defaultdict(list)
    for idx in indexes:
        grouped[idx['INDEX_NAME']].append(idx)

    lines = []
    for idx_name, cols in grouped.items():
        cols_sorted = sorted(cols, key=lambda x: x['SEQ_IN_INDEX'])
        col_names = " + ".join(c['COLUMN_NAME'] for c in cols_sorted)
        unique = "唯一" if cols_sorted[0]['NON_UNIQUE'] == 0 else "非唯一"
        idx_type = cols_sorted[0]['INDEX_TYPE']
        lines.append(f"- `{idx_name}`：{col_names} ({unique}, {idx_type})")
    return "\n".join(lines) if lines else "无索引"


def analyze_database(conn, database, tables_filter=None, sample_limit=3, skip_sample=False):
    """分析整个数据库，生成报告内容"""
    all_tables = get_tables(conn, database)
    table_status = get_table_status(conn, database)

    if tables_filter:
        all_tables = [t for t in all_tables if t in tables_filter]

    print(f"共发现 {len(all_tables)} 个表，开始分析...")

    sections = []
    total_size = 0
    total_rows = 0

    # 汇总表
    summary_rows = []
    for table in all_tables:
        status = table_status.get(table, {})
        rows = status.get('Rows', 0) or 0
        data_len = status.get('Data_length', 0) or 0
        index_len = status.get('Index_length', 0) or 0
        size = data_len + index_len
        total_size += size
        total_rows += rows
        summary_rows.append({
            'table': table,
            'engine': status.get('Engine', '-'),
            'rows': rows,
            'size': size,
            'data_len': data_len,
            'index_len': index_len,
            'comment': status.get('Comment', '') or '-',
        })

    # 按数据量排序
    summary_rows.sort(key=lambda x: x['size'], reverse=True)

    # 报告头部
    report = f"""# MySQL 数据库分析报告

- **数据库**：`{database}`
- **分析时间**：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
- **表总数**：{len(all_tables)}
- **预估总行数**：{total_rows:,}
- **总数据大小**：{format_size(total_size)}

---

## 一、表汇总

| 表名 | 引擎 | 预估行数 | 数据大小 | 索引大小 | 总大小 | 说明 |
|------|------|----------|----------|----------|--------|------|
"""
    for r in summary_rows:
        report += f"| `{r['table']}` | {r['engine']} | {r['rows']:,} | {format_size(r['data_len'])} | {format_size(r['index_len'])} | {format_size(r['size'])} | {safe_format_value(r['comment'], 30)} |\n"

    report += """
---

## 二、各表详细结构

"""

    # 逐个表分析
    for table in all_tables:
        status = table_status.get(table, {})
        columns = get_columns(conn, database, table)
        indexes = get_indexes(conn, database, table)

        report += f"""### 表：`{table}`

- **引擎**：{status.get('Engine', '-')}
- **字符集**：{status.get('Collation', '-')}
- **预估行数**：{(status.get('Rows', 0) or 0):,}
- **数据大小**：{format_size(status.get('Data_length', 0) or 0)}
- **索引大小**：{format_size(status.get('Index_length', 0) or 0)}
- **创建时间**：{status.get('Create_time', '-')}
- **说明**：{safe_format_value(status.get('Comment', '') or '-', 100)}

#### 字段结构

| 字段名 | 数据类型 | 可空 | 默认值 | 键类型 | 额外说明 | 注释 |
|--------|----------|------|--------|--------|----------|------|
"""
        for col in columns:
            col_type = col['DATA_TYPE']
            if col['CHARACTER_MAXIMUM_LENGTH']:
                col_type += f"({col['CHARACTER_MAXIMUM_LENGTH']})"
            elif col['NUMERIC_PRECISION'] is not None:
                if col['NUMERIC_SCALE'] is not None:
                    col_type += f"({col['NUMERIC_PRECISION']},{col['NUMERIC_SCALE']})"
                else:
                    col_type += f"({col['NUMERIC_PRECISION']})"

            key_type = col['COLUMN_KEY'] or '-'
            extra = col['EXTRA'] or '-'
            report += f"| `{col['COLUMN_NAME']}` | {col_type} | {col['IS_NULLABLE']} | {safe_format_value(col['COLUMN_DEFAULT'], 20)} | {key_type} | {extra} | {safe_format_value(col['COLUMN_COMMENT'], 30)} |\n"

        report += f"""
#### 索引

{build_index_summary(indexes)}

"""

        # 样本数据
        if not skip_sample:
            try:
                sample_rows = get_sample(conn, table, sample_limit)
                if sample_rows:
                    col_names = list(sample_rows[0].keys())
                    report += "#### 样本数据（前 {} 行）\n\n".format(len(sample_rows))
                    report += "| " + " | ".join(f"`{c}`" for c in col_names) + " |\n"
                    report += "|" + "|".join(["---"] * len(col_names)) + "|\n"
                    for row in sample_rows:
                        report += "| " + " | ".join(safe_format_value(row[c]) for c in col_names) + " |\n"
                    report += "\n"
                else:
                    report += "#### 样本数据\n\n*该表暂无数据*\n\n"
            except Exception as e:
                report += f"#### 样本数据\n\n*读取失败：{e}*\n\n"

        report += "---\n\n"

    return report


def main():
    parser = argparse.ArgumentParser(description="MySQL 数据库结构分析工具")
    parser.add_argument("--host", default=os.environ.get("DB_HOST", "127.0.0.1"), help="MySQL 主机地址")
    parser.add_argument("--port", type=int, default=int(os.environ.get("DB_PORT", "3306")), help="MySQL 端口")
    parser.add_argument("--user", default=os.environ.get("DB_USER", "root"), help="MySQL 用户名")
    parser.add_argument("--password", default=os.environ.get("DB_PASSWORD", ""), help="MySQL 密码")
    parser.add_argument("--database", default=os.environ.get("DB_NAME", ""), help="数据库名")
    parser.add_argument("--tables", default="", help="只分析指定表，用逗号分隔，例如：table1,table2")
    parser.add_argument("--sample", type=int, default=3, help="每个表采样行数（默认 3，设为 0 则不采样）")
    parser.add_argument("--output", default="", help="输出文件路径（默认：数据库名_分析报告_时间戳.md）")

    args = parser.parse_args()

    if not args.database:
        print("错误：必须指定 --database 或设置 DB_NAME 环境变量")
        sys.exit(1)

    tables_filter = None
    if args.tables:
        tables_filter = set(t.strip() for t in args.tables.split(",") if t.strip())

    skip_sample = args.sample == 0
    sample_limit = args.sample if not skip_sample else 0

    if not args.output:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        args.output = f"{args.database}_分析报告_{timestamp}.md"

    print(f"正在连接 {args.host}:{args.port}/{args.database} ...")
    conn = None
    try:
        conn = get_connection(args.host, args.port, args.user, args.password, args.database)
        print("连接成功")

        report = analyze_database(
            conn,
            args.database,
            tables_filter=tables_filter,
            sample_limit=sample_limit,
            skip_sample=skip_sample,
        )

        with open(args.output, "w", encoding="utf-8") as f:
            f.write(report)

        print(f"\n分析报告已保存：{args.output}")
        print(f"总表数：查看报告了解详细结构")

    except pymysql.MySQLError as e:
        print(f"MySQL 错误：{e}")
        sys.exit(1)
    except Exception as e:
        print(f"发生错误：{e}")
        sys.exit(1)
    finally:
        if conn:
            conn.close()


if __name__ == "__main__":
    main()
