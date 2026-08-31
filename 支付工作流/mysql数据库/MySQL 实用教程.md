# MySQL 实用教程

> 面向测试人员的 MySQL 入门教程
> 以 xczg 数据库为例，结合支付业务场景
> 编写日期：2026-07-18

---

## 一、MySQL 是什么

```
MySQL = 数据库管理系统
数据库 = 存放数据的仓库
表     = 仓库里的货架（每个货架放一类数据）
行     = 货架上的一格（一条数据）
列     = 每格的属性（如订单号、金额、状态）
```

**类比理解：**

```
Excel 工作簿  → MySQL 数据库（xczg）
Excel 工作表  → MySQL 表（pay_order）
Excel 一行    → MySQL 一行（一条支付记录）
Excel 一列    → MySQL 一列（如 price、status）
```

---

## 二、基础概念

### 2.1 数据类型

| 类型 | 说明 | 示例 | 业务场景 |
|------|------|------|----------|
| `bigint` | 大整数 | 67591 | 主键 ID、金额（分） |
| `varchar(64)` | 字符串，最长 64 字符 | "ZT00002026071600004489-1" | 订单号、编号 |
| `text` | 长文本 | 回调原始数据 | channel_extras |
| `decimal(10,2)` | 精确小数，10 位总长 2 位小数 | 3416.67 | 金额（元） |
| `tinyint` | 极小整数（0-255） | 0, 10, 30 | 状态码 |
| `datetime` | 日期时间 | 2026-07-17 12:08:20 | 创建时间、支付时间 |
| `json` | JSON 格式 | {"payWay": ["wx_offline"]} | desk_info、product_info |

**重点：金额字段有两种单位！**

```
pay_order.price         → bigint，单位：分（需 price/100 转元）
store_desk_orders_0.actual_pay_money → decimal，单位：元（直接用）
```

### 2.2 主键与索引

```
主键（PRIMARY KEY）
├── 每张表只能有一个
├── 值唯一，不能为空
├── 作用：唯一标识一行数据
└── 示例：pay_order.id = 67591

索引（INDEX）
├── 可以有多个
├── 值可以重复（唯一索引除外）
├── 作用：加速查询
└── 示例：pay_order.merchant_order_id 有索引
          → SELECT * FROM pay_order WHERE merchant_order_id LIKE 'ZT...%' 很快
```

**通俗理解：**

```
主键 = 身份证号（每人唯一）
索引 = 电话簿的拼音目录（按姓氏快速找人）
没有索引 = 一页一页翻电话簿（慢）
```

### 2.3 外键与关联

```
外键 = 一张表的某个字段指向另一张表的主键
作用 = 建立表与表之间的关系

xczg 数据库没有物理外键，靠字段名约定：
  pay_order.extension_id  →  pay_order_extension.id
  store_payment.order_no  →  store_desk_orders_0.order_no
```

---

## 三、SQL 语法基础

### 3.1 SELECT（查询）

```sql
-- 查所有列
SELECT * FROM pay_order;

-- 查指定列
SELECT id, no, status, price FROM pay_order;

-- 带条件
SELECT * FROM pay_order WHERE status = 10;

-- 金额从分转元
SELECT id, price/100 AS yuan FROM pay_order;

-- 模糊匹配
SELECT * FROM pay_order WHERE merchant_order_id LIKE 'ZT00002026071600004489%';

-- 排序
SELECT * FROM pay_order ORDER BY create_time DESC;  -- 最新的在前

-- 限制条数
SELECT * FROM pay_order ORDER BY create_time DESC LIMIT 10;  -- 只查前 10 条
```

### 3.2 WHERE 条件

```sql
-- 等于
WHERE status = 10

-- 不等于
WHERE status != 0

-- 大于/小于
WHERE price > 10000        -- 大于 100 元
WHERE create_time > '2026-07-01'

-- 多个条件（AND / OR）
WHERE status = 10 AND price > 5000
WHERE status = 0 OR status = 30

-- IN（在列表中）
WHERE status IN (10, 20)   -- 状态是 10 或 20

-- LIKE（模糊匹配）
WHERE merchant_order_id LIKE 'ZT000020260716%'   -- 以...开头
WHERE merchant_order_id LIKE '%0005%'            -- 包含...

-- IS NULL / IS NOT NULL
WHERE success_time IS NULL       -- 还没支付成功
WHERE success_time IS NOT NULL   -- 已支付成功
```

### 3.3 JOIN（关联查询）

```sql
-- 查某桌台订单的所有支付记录
SELECT 
    o.order_no,
    o.status AS order_status,
    p.id AS pay_id,
    p.status AS pay_status,
    p.price/100 AS yuan
FROM store_desk_orders_0 o
LEFT JOIN pay_order p ON p.merchant_order_id LIKE CONCAT(o.order_no, '%')
WHERE o.order_no = 'ZT00002026071600004489-1';
```

**JOIN 类型：**

```
INNER JOIN（内连接）
├── 只返回两张表都匹配的行
└── A 表有、B 表没有 → 不返回

LEFT JOIN（左连接）
├── 返回左表所有行，右表匹配不上就填 NULL
── 最常用，适合"查主表 + 可选的关联表"

RIGHT JOIN（右连接）
├── 返回右表所有行
└── 很少用
```

**通俗理解：**

```
INNER JOIN = 两个列表都有的才显示
LEFT JOIN  = 左边列表全部显示，右边有就显示，没有就空着
```

### 3.4 聚合函数

```sql
-- COUNT（计数）
SELECT COUNT(*) FROM pay_order WHERE status = 10;

-- SUM（求和）
SELECT SUM(price)/100 AS total_yuan FROM pay_order WHERE status = 10;

-- AVG（平均）
SELECT AVG(price)/100 AS avg_yuan FROM pay_order;

-- MAX / MIN（最大/最小）
SELECT MAX(price)/100 AS max_yuan FROM pay_order;
```

### 3.5 GROUP BY（分组）

```sql
-- 按状态分组统计
SELECT status, COUNT(*) AS cnt
FROM pay_order
GROUP BY status;

-- 查重复收款（同一订单多笔成功支付）
SELECT 
    LEFT(merchant_order_id, 30) AS order_prefix,
    COUNT(*) AS pay_count
FROM pay_order
WHERE status = 10
GROUP BY LEFT(merchant_order_id, 30)
HAVING COUNT(*) >= 2;
```

**GROUP BY 执行顺序：**
```
1. WHERE 过滤行
2. GROUP BY 分组
3. HAVING 过滤分组（类似 WHERE，但用于分组后）
4. SELECT 选择列
5. ORDER BY 排序
```

### 3.6 子查询

```sql
-- 查有成功支付的桌台订单
SELECT order_no, status
FROM store_desk_orders_0
WHERE order_no IN (
    SELECT LEFT(merchant_order_id, 30)
    FROM pay_order
    WHERE status = 10
);

-- 查没有支付的订单
SELECT order_no
FROM store_desk_orders_0
WHERE order_no NOT IN (
    SELECT DISTINCT LEFT(merchant_order_id, 30)
    FROM pay_order
    WHERE status = 10
);
```

---

## 四、常用场景 SQL

### 4.1 查某笔订单的完整信息

```sql
-- 1. 桌台订单
SELECT order_no, status, order_sum_money, actual_pay_money, pay_time
FROM store_desk_orders_0
WHERE order_no = 'ZT00002026071600004489-1';

-- 2. 支付订单
SELECT id, no, merchant_order_id, price/100 AS yuan, status, create_time, success_time
FROM pay_order
WHERE merchant_order_id LIKE 'ZT00002026071600004489-1%';

-- 3. 支付流水
SELECT id, payment_price, create_time
FROM store_payment
WHERE order_no = 'ZT00002026071600004489-1';
```

### 4.2 查重复收款

```sql
-- 找出所有有多笔成功支付的订单
SELECT 
    LEFT(mo, 30) AS desk_order,
    COUNT(*) AS success_count,
    SUM(price)/100 AS total_paid
FROM (SELECT merchant_order_id AS mo, price FROM pay_order WHERE status = 10) t
GROUP BY LEFT(mo, 30)
HAVING COUNT(*) >= 2
ORDER BY total_paid DESC;
```

### 4.3 查某门店的支付统计

```sql
SELECT 
    DATE(create_time) AS pay_date,
    COUNT(*) AS pay_count,
    SUM(price)/100 AS total_yuan
FROM pay_order
WHERE store_no = '344917'
  AND status = 10
  AND create_time >= '2026-07-01'
GROUP BY DATE(create_time)
ORDER BY pay_date DESC;
```

### 4.4 查支付回调延迟

```sql
-- 查 create_time 和 success_time 相差超过 10 秒的记录
SELECT id, no, 
       TIMESTAMPDIFF(SECOND, create_time, success_time) AS delay_seconds
FROM pay_order
WHERE status = 10
  AND TIMESTAMPDIFF(SECOND, create_time, success_time) > 10
ORDER BY delay_seconds DESC
LIMIT 20;
```

### 4.5 查分表数据

```sql
-- store_desk_orders 分表查询（合并 3 张分表）
SELECT order_no, status, order_sum_money
FROM store_desk_orders_0
WHERE order_no = 'xxx'
UNION ALL
SELECT order_no, status, order_sum_money
FROM store_desk_orders_1
WHERE order_no = 'xxx'
UNION ALL
SELECT order_no, status, order_sum_money
FROM store_desk_orders_2
WHERE order_no = 'xxx';
```

---

## 五、数据库操作

### 5.1 连接数据库

```bash
# 命令行连接
mysql -h 121.40.243.17 -P 3306 -u linjiakun -p xczg

# Python 连接
import pymysql
conn = pymysql.connect(
    host='121.40.243.17',
    port=3306,
    user='linjiakun',
    password='Ljk@123456',
    database='xczg',
    charset='utf8mb4'
)
```

### 5.2 查看表结构

```sql
-- 查看表的列
DESC pay_order;

-- 查看建表语句（含注释）
SHOW CREATE TABLE pay_order;

-- 查看索引
SHOW INDEX FROM pay_order;
```

### 5.3 查看数据库/表信息

```sql
-- 查看所有数据库
SHOW DATABASES;

-- 切换数据库
USE xczg;

-- 查看所有表
SHOW TABLES;

-- 查看表大小
SELECT 
    TABLE_NAME,
    TABLE_ROWS,
    ROUND(DATA_LENGTH/1024/1024, 2) AS data_mb,
    ROUND(INDEX_LENGTH/1024/1024, 2) AS index_mb
FROM INFORMATION_SCHEMA.TABLES
WHERE TABLE_SCHEMA = 'xczg'
ORDER BY DATA_LENGTH DESC;
```

---

## 六、注意事项

### 6.1 只读操作

```
测试人员查数据库，只用 SELECT
不要用 INSERT / UPDATE / DELETE（会改数据）
不要用 DROP / TRUNCATE（会删表/清空数据）
```

### 6.2 性能注意

```sql
-- 慢查询：全表扫描
SELECT * FROM pay_order WHERE channel_code = 'wx_offline';
-- channel_code 没有索引，会扫描全表

-- 快查询：走索引
SELECT * FROM pay_order WHERE merchant_order_id LIKE 'ZT000020260716%';
-- merchant_order_id 有索引，快速定位

-- 避免 SELECT *（查所有列）
-- 只查需要的列：
SELECT id, status, price FROM pay_order;
```

### 6.3 分表查询

```
xczg 的桌台订单表按 store_no 分表：
  store_desk_orders_0  → 大部分数据
  store_desk_orders_1  → 少量数据
  store_desk_orders_2  → 空表

查询时先查 _0 表，找不到再查其他分表
或者用 UNION ALL 合并查询
```

### 6.4 金额单位

```
⚠️ pay_order.price 单位是「分」，不是「元」！

查询时要转换：
  SELECT price/100 AS yuan FROM pay_order;

其他表的金额字段（如 actual_pay_money）单位是「元」，直接用。
```

---

## 七、SQL 执行顺序

```
书写顺序：
SELECT → FROM → WHERE → GROUP BY → HAVING → ORDER BY → LIMIT

实际执行顺序：
FROM（确定数据源）
→ WHERE（过滤行）
→ GROUP BY（分组）
→ HAVING（过滤分组）
→ SELECT（选择列）
→ ORDER BY（排序）
→ LIMIT（限制条数）
```

**理解执行顺序的好处：**
```sql
-- 错误写法（WHERE 里不能用 SELECT 的别名）
SELECT price/100 AS yuan FROM pay_order WHERE yuan > 100;  -- 报错

-- 正确写法
SELECT price/100 AS yuan FROM pay_order WHERE price > 10000;  -- price 单位是分
```

---

## 八、常见错误

| 错误 | 原因 | 解决 |
|------|------|------|
| `Unknown column` | 字段名写错 | 用 DESC 表名 查看正确字段名 |
| `Table doesn't exist` | 表名写错或分表 | 检查是否是 _0/_1/_2 分表 |
| `Access denied` | 权限不足 | 联系 DBA 开通权限 |
| 查询很慢 | 没走索引 | 加 WHERE 条件用有索引的字段 |
| 金额不对 | 单位搞错 | pay_order.price 要除以 100 |
| 查不到数据 | 分表问题 | 试一下 _1 或 _2 分表 |

---

## 九、DBeaver 使用技巧

### 9.1 基本操作

| 操作 | 快捷键 | 说明 |
|------|--------|------|
| 执行 SQL | Ctrl + Enter | 执行当前语句 |
| 执行全部 | Alt + X | 执行编辑器所有语句 |
| 格式化 SQL | Ctrl + Shift + F | 美化 SQL 格式 |
| 表结构 | 双击表名 | 查看列、索引、数据 |

### 9.2 保存 SQL 脚本

```
左侧项目树 → Scripts → 右键 → 新建脚本
命名规范：
  支付链路排查.sql
  重复收款检测.sql
  会员余额查询.sql
```

### 9.3 导出数据

```
查询结果 → 右键 → 导出数据
支持格式：Excel、CSV、SQL INSERT 语句
```

---

## 十、练习

### 练习 1：查最近 10 笔成功支付

```sql
SELECT id, no, merchant_order_id, price/100 AS yuan, success_time
FROM pay_order
WHERE status = 10
ORDER BY success_time DESC
LIMIT 10;
```

### 练习 2：查某桌台订单有几笔支付

```sql
SELECT COUNT(*) AS pay_count
FROM pay_order
WHERE merchant_order_id LIKE 'ZT00002026071600004489-1%'
  AND status = 10;
```

### 练习 3：查 7 月份各状态支付订单数量

```sql
SELECT status, COUNT(*) AS cnt
FROM pay_order
WHERE create_time >= '2026-07-01' AND create_time < '2026-08-01'
GROUP BY status;
```

### 练习 4：查支付金额 TOP 10

```sql
SELECT id, no, price/100 AS yuan, success_time
FROM pay_order
WHERE status = 10
ORDER BY price DESC
LIMIT 10;
```

---

## 附录：状态码速查

### pay_order / pay_order_extension

| 值 | 含义 |
|-----|------|
| 0 | 未支付 |
| 10 | 支付成功 |
| 20 | 已退款 |
| 30 | 已关闭 |

### store_desk_orders_0

| 值 | 含义 |
|-----|------|
| 0 | 待支付 |
| 1 | 已开台 |
| 2 | 待结账 |
| 3 | 已支付 |
| 5 | 已退款 |
| 9 | 已关闭 |
| 10 | 已完成 |
