---
name: xczg-mysql-workflow
description: >
  xczg 台球SaaS系统 MySQL 数据库 Bug 排查工作流。
  覆盖：数据库连接规范、SQL 安全规则、分表约定、字段名对照、
  状态码速查、Python/SQL 工具使用指南、新建查询脚本模板。
  触发词：查数据库、查订单、查支付、SQL、xczg、数据库排查、
  查表、订单数据、支付数据。
agent_created: true
---
# xczg MySQL 数据库 Bug 排查工作流

## 数据库信息

```
主机: 121.40.243.17:3306
库名: xczg
用户: linjiakun
密码: 通过环境变量 DB_PASSWORD 传入，严禁写入代码
规模: 193 张表, 2.6G, 814 万行
```

---

## 安全规则（必须遵守）

### SQL 只读原则
- **只允许 SELECT / SHOW / DESCRIBE / EXPLAIN**。
- INSERT / DELETE / UPDATE / DROP / ALTER / TRUNCATE 一律禁止。
- 所有 Python 工具（`db_query.py`、`analyze_mysql.py`、`bug_queries/*.py`）都内置了安全校验。
- 在 DBeaver 中手动执行 SQL 前，确认语句没有写操作。

### 密码安全
- 密码通过环境变量 `DB_PASSWORD` 传入，不写入任何代码文件。
- `db_config.env` 中不包含密码，仅作为字段占位说明。

### 服务器压力
- 不使用 `SELECT *` 对大表做全量导出。
- 分析报告使用 `INFORMATION_SCHEMA` 元数据 + `LIMIT 3` 样本行，不给服务器压力。
- 日常查询务必加 `LIMIT`。

---

## 分表规则

以下表使用 `_0` / `_1` / `_2` 后缀做水平分片：

```
store_desk_orders        → store_desk_orders_0 / _1 / _2
store_desk_orders_product → _0 / _1 / _2
store_desk_orders_serve   → _0 / _1 / _2
store_desk_orders_fee     → _0 / _1 / _2
store_desk_orders_payment → _0 / _1 / _2
store_desk_orders_golfer  → _0 / _1 / _2
store_desk_orders_desk    → _0 / _1 / _2
store_desk_orders_coupon  → _0 / _1 / _2
```

### 分表查询规则
1. **数据主要存在 `_0`**，`_1` / `_2` 通常为空或极少量。
2. Python 脚本必须遍历三张分表并合并结果（参考 `bug_queries/query_桌台订单.py`）。
3. SQL 模板中示例写 `_0`，但注释中提醒 `UNION ALL _0/_1/_2`。
4. 无后缀的同名表（如 `store_desk_orders`）是空的基础表，不要查询它们。

---

## 字段名对照速查（常见陷阱）

### 主订单表 (store_desk_orders_*)
| 错误写法 | 正确写法 | 类型 | 说明 |
|----------|----------|------|------|
| `store_id` | `store_no` | varchar(64) | 门店编号 |
| `desk_id` | `desk_no` | varchar(64) | 桌台编号 |
| `order_status` | `status` | varchar(32) | 订单状态 |
| `total_fee` | `order_sum_money` | decimal(10,2) | 订单总额(元) |
| `actual_fee` | `actual_pay_money` | decimal(10,2) | 实收(元) |

### 商品子订单 (store_desk_orders_product_*)
| 错误写法 | 正确写法 | 说明 |
|----------|----------|------|
| `quantity` | `product_num` | 数量 |
| `price` | `product_price` | 产品价(元) |
| `price_yuan` | `unit_price` | 单价(元) |

### 费用表 (store_desk_orders_fee_*)
| 错误写法 | 正确写法 | 说明 |
|----------|----------|------|
| `fee_type` | `open_desk_type` | 计费类型(1计时/2定时/3练球/4美团) |
| `fee_amount` | `fee_price` | 计费价格(元) |

### 桌台表 (store_desk)
| 错误写法 | 正确写法 | 说明 |
|----------|----------|------|
| `status` | `desk_status` | 桌台状态(1暂停/2开启/3关闭/4不可用) |

### 支付通知表 (pay_notify_task)
| 错误写法 | 正确写法 | 类型 | 说明 |
|----------|----------|------|------|
| `order_id` | `data_id` | bigint | 关联 id（pay_order.id） |
| `order_type` | `type` | tinyint | 类型(1支付/2退款) |

### 支付订单表 (pay_order)
| 错误写法 | 正确写法 | 说明 |
|----------|----------|------|
| `amount` | `price` | 金额单位是**分**，显示需 `/100` |

### 退款表 (pay_refund)
| 错误写法 | 正确写法 | 说明 |
|----------|----------|------|
| `amount` | `refund_price` | 退款金额单位是**分**，需 `/100` |
| — | `order_id` | 这个字段**存在**（关联 pay_order.id） |

### store_payment 表
| 错误写法 | 正确写法 | 类型 | 说明 |
|----------|----------|------|------|
| `order_id` | `order_no` | varchar(255) | 订单号 |
| `pay_type` | — | — | **不存在**，支付方式在 fee_info/product_info 等 JSON 中 |
| `pay_amount` | `payment_price` | decimal(10,2) | 支付金额(元) |
| `pay_status` | — | — | **不存在**，状态由子表维护 |

### 球友表 (store_golfer)
| 错误写法 | 正确写法 | 类型 | 说明 |
|----------|----------|------|------|
| `name` | `golfer_name` | varchar(100) | 球友姓名 |
| `phone` | `golfer_mobile` | varchar(100) | 手机号 |
| `stored_value` | `balance` | decimal(10,2) | 储值卡余额 |
| `stored_balance` | `balance` | decimal(10,2) | 储值卡余额(注意: marketing_stored_orders 才有 stored_balance) |
| `total_consumption` | — | — | **不存在** |
| `store_id` | `store_no` | varchar(64) | 门店编号 |

### 球友流水表 (store_golfer_flow)
| 错误写法 | 正确写法 | 类型 | 说明 |
|----------|----------|------|------|
| `golfer_id` | `golfer_no` | varchar(64) | 球友编号 |
| `type` | `flow_type` | varchar(32) | 消费类型 |
| `amount` | `flow_price` | decimal(10,2) | 操作金额 |
| `balance_after` | `end_amount` | decimal(10,2) | 操作后余额 |

---

## 金额单位约定

| 表.字段 | 单位 | 显示处理 |
|---------|------|----------|
| `pay_order.price` | 分 | `price/100 AS price_yuan` |
| `pay_refund.refund_price` | 分 | `refund_price/100 AS refund_yuan` |
| `pay_refund.pay_price` | 分 | `pay_price/100 AS pay_yuan` |
| `store_desk_orders.order_sum_money` | 元 | 直接显示 |
| `store_desk_orders.actual_pay_money` | 元 | 直接显示 |
| `store_desk_orders_product.product_price` | 元 | 直接显示 |
| `store_desk_orders_fee.fee_price` | 元 | 直接显示 |
| `store_payment.payment_price` | 元 | 直接显示 |
| `marketing_stored_orders.pay_money` | 元 | 直接显示 |

---

## 状态码速查

### pay_order.status (tinyint)
```
0  = 未支付
10 = 支付成功
20 = 已退款
30 = 支付关闭
```

### pay_refund.status (tinyint)
```
0  = 未退款
10 = 退款成功
20 = 退款失败
30 = 退款关闭（实际存在但注释未说明）
```

### pay_notify_task.status (tinyint)
```
0  = 等待通知
10 = 通知成功
21 = 请求成功，但是响应/业务处理失败
22 = 通知结果异常
```

### pay_notify_task.type (tinyint)
```
1 = 支付通知
2 = 退款通知
```

### store_desk_orders.status (varchar)
```
0  = 进行中（开台未下单）
1  = 待支付
3  = 已支付
4  = 部分退款
5  = 全部退款
7  = 暂停
8  = 已取消
9  = 支付中
10 = 已关闭
2/6 = 其他状态（含义待代码确认，避免硬编码过滤）
```

### store_desk.desk_status (varchar)
```
1 = 暂停计时
2 = 开启
3 = 关闭
4 = 不可用
5 = 预约
```

### store_desk_orders_payment.payment_status (varchar)
```
wait    = 待支付
success = 已支付
time    = 计时支付
part    = 部分支付
refund  = 已退款
```

---

## 业务模型与端区分

### 三个客户端
1. **商户后台**（你截图的界面）
   - 关注单门店数据，查询都带 `store_no`
   - 菜单：球友订单 / 运营分析 / 财务对账
   - 主要表：`store_desk_orders_*`, `store_statistics_*`, `store_golfer`

2. **总后台 / 管理后台**（SaaS 平台端）
   - 看所有商户/门店汇总，按 `merchant_no` 或查全量
   - 主要表：`system_users`, `merchant_*`, `product_orders`（系统套餐购买）

3. **小程序端**（消费者/球友端）
   - 产生订单来源 `order_from = '1'`（部分订单）
   - 主要交互：自助开台、自助点单、储值充值、查看余额

### 四种订单业务含义
商户后台「球友订单」页面的 4 个 Tab：

| Tab | 数据表/过滤条件 | 业务说明 |
|-----|----------------|----------|
| 桌台订单 | `store_desk_orders_*` | 开台计费主订单，含台费/商品/服务组合 |
| 商品订单 | `store_desk_orders_product_*` | 桌台内商品子订单，也可指台外商品 |
| 服务订单 | `store_desk_orders_serve_*` | 教练/陪练服务子订单 |
| 储值订单 | `marketing_stored_orders` | 会员储值充值订单 |

### 订单类型字段 order_type（位运算）
`store_desk_orders.order_type` 是二进制位组合：
```
1 = 台费
2 = 商品
4 = 服务
0 = 无明细（进行中/占位）
```
常见值：
- 1：纯台费订单
- 2：纯商品订单
- 3：台费 + 商品
- 4：纯服务订单
- 5：台费 + 服务
- 7：台费 + 商品 + 服务

### 订单来源 order_from
```
1 = 小程序
2 = 收银台
3 = 其他
```

### 开台方式 open_desk_type
```
1 = 计时开台
2 = 定时开台
3 = 练球开台
4 = 美团开台
5 = 抖音开台
```

### 支付渠道（store_statistics_finance JSON 键）
```
cash        = 现金
wx_offline  = 微信线下
alipay_offline = 支付宝线下
lkl_wx      = 拉卡拉微信
lkl_wx_code = 拉卡拉微信收款码
lkl_al_code = 拉卡拉支付宝收款码
wx_code     = 微信收款码
alipay_code = 支付宝收款码
bank        = 银行卡
tfk         = 台费卡
czk         = 储值卡
meituan     = 美团
douyin      = 抖音
balance     = 余额
app0/app10  = 小程序支付相关渠道
```

---

## 工具使用指南

### 日常快速查询
```bash
# 看预设列表
python db_query.py --list-presets

# 执行预设查询
python db_query.py --preset pay_recent
python db_query.py --preset desk_status

# 自定义 SQL（自动安全校验）
python db_query.py --sql "SELECT id, order_no FROM store_desk_orders_0 LIMIT 5"

# 导出 CSV
python db_query.py --preset order_by_store --csv result.csv
```

### 专项查询
```bash
# 查桌台订单
python bug_queries/query_桌台订单.py --order_no ZT000002607061652829
python bug_queries/query_桌台订单.py --store_no 818257 --status 3

# 查支付退款
python bug_queries/query_支付退款.py --order_no "ZT000025061311538005-1"
python bug_queries/query_支付退款.py --pay_order_id 6836

# 查全链路（一条 order_no 关联所有表）
python bug_queries/query_订单全链路.py --order_no ZT0000026070622002151

# 查储值
python bug_queries/query_储值订单.py --order_no CZ202606231441444612

# 查营收统计（商户后台运营分析）
python bug_queries/query_营收统计.py --store_no 732739 --date 2026-07-06
python bug_queries/query_营收统计.py --store_no 732739 --start_date 2026-07-01 --end_date 2026-07-06

# 查四种订单（商户后台球友订单4个Tab）
python bug_queries/query_四种订单.py --type desk --store_no 732739 --limit 10
python bug_queries/query_四种订单.py --type product --store_no 732739 --date 2026-07-06
python bug_queries/query_四种订单.py --type serve --store_no 732739
python bug_queries/query_四种订单.py --type stored --store_no 732739
```

### 在 DBeaver 中手动执行
1. 打开 `sql_scripts/` 下的 SQL 文件
2. 替换占位符（如 `YOUR_ORDER_NO`、`YOUR_STORE_NO`）
3. 执行 → 查看结果
4. **执行前确认**：语句中没有 INSERT/DELETE/UPDATE

### 新建查询脚本
1. 复制 `bug_queries/模板_只读查询.py`
2. 修改文件顶部注释和 SQL 变量
3. 运行测试 → 确认无误后保存到 `bug_queries/` 目录

---

## Bug 排查标准流程

### 订单类 Bug
```
step 1: 拿到订单号 → query_订单全链路.py
step 2: 检查主订单状态 → store_desk_orders_0.status
step 3: 检查子订单（商品/服务/费用）→ product/serve/fee 子表
step 4: 检查支付记录 → store_desk_orders_payment_0
step 5: 如有线上支付 → query_支付退款.py 追踪 pay_order → refund → notify
```

### 支付类 Bug
```
step 1: 拿到商户订单号 → query_支付退款.py --order_no "xxx"
step 2: 检查 pay_order.status（10=成功）
step 3: 检查 pay_notify_task（10=通知成功, 21=请求成功但业务失败, 22=异常）
step 4: 如有退款 → 检查 pay_refund
step 5: 对账 → 支付链路排查.sql 第7条查询
```

### 数据对账 / 营收核对
```
step 1: 查 store_statistics_items / store_statistics_finance 看汇总数据
step 2: 查 store_statistics_bill / store_statistics_stored 看账单/储值
step 3: 用 query_营收统计.py 快速核对 UI 展示
step 4: 如需明细 → 查 store_desk_orders_* 和 pay_order
```

---

## 文件结构参考

```
E:\work\xczg_mysql\
├── 使用索引.md             ← 快速参考索引
├── SKILL.md                ← 本文件（AI 工作流规范）
├── analyze_mysql.py        ← 数据库结构分析工具
├── db_query.py             ← 通用只读查询（预设+SQL+CSV导出）
├── db_config.env           ← 连接配置（无密码）
├── images\                 ← 数据库截图存档
├── analysis_reports\       ← 自动生成的分析报告
├── sql_scripts\            ← DBeaver 手写 SQL 模板
│   ├── 订单全链路排查.sql
│   ├── 支付链路排查.sql
│   ├── 门店桌台排查.sql
│   ├── 营收与支付统计.sql
│   └── bug排查速查.sql
└── bug_queries\            ← Python 专项查询脚本
    ├── 模板_只读查询.py
    ├── query_订单全链路.py
    ├── query_桌台订单.py
    ├── query_商品订单.py
    ├── query_服务订单.py
    ├── query_储值订单.py
    ├── query_支付退款.py
    ├── query_营收统计.py
    └── query_四种订单.py
```

---

## 注意事项

1. **字段名陷阱**：`store_no` 不是 `store_id`，`desk_no` 不是 `desk_id`，`desk_status` 不是 `status`。
2. **金额单位**：`pay_order.price` 是分，其他金额字段基本都是元。
3. **分表**：不要忘了查 `_0` / `_1` / `_2` 三张表，Python 脚本已自动处理。
4. **状态码**：`pay_notify_task` 的 21/22 也是异常状态，不要只过滤 `!= 10` 就以为全查到了。
5. **密码**：永远通过环境变量传入，永远不写入文件。
6. **只读**：Python 工具自动拦截写操作，DBeaver 中手动查需自己确认。
