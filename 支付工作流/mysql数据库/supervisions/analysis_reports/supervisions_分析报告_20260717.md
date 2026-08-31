# supervisions 数据库全面分析报告

> **数据库**：`supervisions` (121.40.243.17:3306)
> **分析时间**：2026-07-17
> **分析背景**：测试合同、账单、分账相关业务
> **数据来源**：INFORMATION_SCHEMA.COLUMNS + 实际数据分布

---

## 一、数据库概览

| 指标 | 数值 |
|------|------|
| 总表数 | 213 |
| 总数据量 | 约 24,710,319 行 |
| 总存储 | 约 10.7 GB |

---

## 二、核心业务表（合同/账单/分账）

### ⭐⭐⭐ 核心表（必须掌握）

#### 1. `sale_contract` — 销售合同表（269条）

**合同生命周期核心表**，所有合同相关操作的主表。

| 字段 | 类型 | 注释 | 枚举值/说明 |
|------|------|------|-------------|
| `id` | bigint | 主键 | - |
| `club_id` | bigint | 俱乐部主键 | 关联俱乐部 |
| `contract_no` | varchar(48) | 合同编号 | 唯一标识 |
| `mode` | int | 合作模式 | **1=月租/固定价格, 2=购买, 3=年租, 4=借用, 5=月租/阶梯价格, 6=月租/分账(轻租增收)** |
| `device_count` | int | 设备数量 | - |
| `month_money` | bigint | 每月缴费金额 | 单位：分 |
| `charging_begin_time` | datetime | 计费开始时间 | 第一期账单起点 |
| `bill_day` | int | 账单日 | 每月几号出账单 |
| `charging_end_time` | datetime | 合同结束日期 | - |
| `month` | int | 总期数 | - |
| `month_payed` | int | 已缴费期数 | - |
| `total_deposit` | bigint | 押金总额 → 保证金总额 | 单位：分，**需求3文案变更** |
| `enabled` | tinyint | 生效状态 | **0=未生效, 1=已生效, 2=已失效** |
| `bill_status` | int | 账单状态 | **0=待支付, 1=已支付, 2=已逾期, 3=已逾期, 5=已终止** |
| `add_type` | int | 合同类型 | **0=原合同, 1=变更合同, 2=续约合同** |
| `sign_type` | tinyint | 签约类型 | **0=未知(历史), 1=首次签约, 2=到期续签, 3=政策续签** |
| `original_id` | bigint | 原合同id | 变更/续约时关联 |
| `bill_begin_date` | datetime | 账单生效时间 | 仅变更合同有效 |
| `bill_json` | json | 账单配置明细 | 设备明细JSON |
| `contract_money` | bigint | 合同金额 | 与收款总额无关 |
| `total_money` | bigint | 收款总额 | 实际收到的钱 |
| `count_1~6` | int | 数量1-6 | 设备明细数量 |
| `price_1~6` | int | 价格1-6 | 设备明细单价 |
| `manager` | varchar(255) | 负责人 | - |
| `start_date` / `end_date` | date | 合同起止日期 | - |
| `app_pay_time` | datetime | 手动app支付时间 | - |

**数据分布**：
```
mode:       1(月租)=240, 3(年租)=16, 2(购买)=14, 4(借用)=9, 5(阶梯)=9, 6(分账)=0
enabled:    1(已生效)=131, 2(已失效)=107, 0(未生效)=58
add_type:   0(原合同)=183, 1(变更)=84, 2(续约)=29
sign_type:  1(首次)=202, 2(到期续签)=38, 3(政策续签)=34, 0(历史)=22
bill_status: 5(已终止)=137, 3(已逾期)=61, 0(待支付)=44, 2(已支付)=18
```

**️ 关键发现**：
- `enabled=2` 表示"已失效"（之前误判为只有0/1）
- `mode=6`（分账）目前数据为0，是新功能
- `bill_status` 在合同表中含义与 `sale_bill.status` 不同

---

#### 2. `sale_bill` — 账单表（1,899条）

**核心账单表**，所有租金/分账账单的记录。

| 字段 | 类型 | 注释 | 枚举值/说明 |
|------|------|------|-------------|
| `id` | bigint | 主键 | - |
| `contract_id` | bigint | 合同表主键 | 关联 sale_contract.id |
| `bill_no` | int | 期数 | 第几期 |
| `begin_date` / `end_date` | date | 账单起止时间 | [开始, 结束) |
| `money` | bigint | 合同账单金额 | 单位：分 |
| `money_updated` | bigint | 修改账单金额 | 手动调整后的金额 |
| `status` | int | 账单状态 | **0=待生效, 1=待支付, 2=已支付, 3=已逾期, 4=已停用, 5=已终止, 6=被变更取代** |
| `bill_type` | int | 账单类型 | **0=月租, 1=年租, 2=购买, 3=其它, 4=计分系统分账** |
| `day` | int | 账单日 | - |
| `pay_method` | int | 支付方式 | **0=系统缴费, 1=微信, 2=支付宝** |
| `pay_money` | bigint | 收款金额 | 单位：分 |
| `pay_time` | datetime | 支付时间 | - |
| `money_delay` | bigint | 滞纳金 | 单位：分 |
| `note` | varchar(300) | 备注 | - |
| `add_content` | varchar(300) | 手动添加账单详情 | **需求2：账单备注存储位置** |
| `add_club_id` | int | 手动添加账单的俱乐部id | - |
| `last_notify_time` | datetime | 上次发送提醒时间 | 需求1推送验证 |
| `share_count` | int | 分账设备数 | 不超过200个 |
| `share_no` | bigint | 分账编码 | 关联 ledger_month.id |
| `share_price` | bigint | 分账金额 | 单位：分 |
| `share_date` | varchar(10) | 分账年月 | 如 2025-09 |
| `share_periods` | varchar(100) | 分账周期 | 如 2025-09-01~2025-09-27 |
| `share_delay` | bigint | 分账滞纳金 | 单位：分 |
| `sync_share_time` | datetime | 同步分账时间 | 同步到外部系统的时间 |
| `store_no` | varchar(32) | 对应小超智管门店编号 | - |
| `bill_payno` | varchar(100) | 账单号 | - |
| `transaction_id` | varchar(100) | 微信交易单号 | - |
| `update_by_yq_id` | bigint | 修改该账单的延期合同id | - |
| `add_by_yq_id` | bigint | 添加该账单的延期合同id | - |
| `month` / `year` | int | 账单归属月/年 | 财务统计用 |
| `manager` | varchar(255) | 负责人 | - |

**数据分布**：
```
status:    5(已终止)=1344, 0(待生效)=372, 3(已逾期)=128, 1(待支付)=40, 2(已支付)=15
bill_type: 0(月租)=1802, 3(其它)=55, 1(年租)=30, 2(购买)=12, 4(分账)=0
pay_method: None=1880, 1(微信)=12, 0(系统)=4, 3=3
```

**⚠️ 关键发现**：
- `status=5(已终止)` 占大多数（1344条），说明历史账单多为终止状态
- `bill_type=4(分账)` 目前为0条，是新功能
- 分账相关字段已预留：`share_count`, `share_no`, `share_price`, `share_date`, `share_periods`, `share_delay`, `sync_share_time`

---

#### 3. `sale_deposit` — 保证金表（124条）

**保证金/押金账单表**，合同生效后自动生成。

| 字段 | 类型 | 注释 | 枚举值/说明 |
|------|------|------|-------------|
| `id` | bigint | 主键 | - |
| `money` | bigint | 押金金额 → 保证金金额 | 单位：分，**需求3文案变更** |
| `club_id` | int | 俱乐部id | - |
| `contract_no` | varchar(30) | 合同编号 | 关联合同 |
| `category` | int | 类型 | **0=月租, 1=借用, 2=保证金** |
| `money_in` | bigint | 入账保证金金额 | 单位：分 |
| `status` | int | 状态 | **0=待生效, 1=待支付, 2=已支付** |
| `money_refund` | bigint | 已退保证金金额 | 单位：分 |
| `money_income` | bigint | 保证金转收入 | 单位：分 |
| `pay_method` | int | 支付方式 | **0=系统缴费, 1=微信, 2=支付宝** |
| `pay_money` | bigint | 收款金额 | 单位：分 |
| `pay_time` | datetime | 支付时间 | - |
| `note` | varchar(2000) | 备注 | - |
| `pay_order` | varchar(255) | 支付交易号 | - |
| `bill_payno` | varchar(100) | 账单号 | - |
| `transaction_id` | varchar(100) | 微信交易单号 | - |
| `has_move_to_new` | tinyint | 是否已迁移到新押金单 | 1=已迁移 |
| `rent_name` | varchar(255) | 支付方名称 | - |

**数据分布**：
```
category:  0(月租)=109, 2(保证金)=11, 1(借用)=8
status:    1(待支付)=113, 0(待生效)=8, 2(已支付)=7
pay_method: None=121, 1(微信)=4, 0(系统)=2, 3=1
```

**⚠️ 关键发现**：
- **需求1核心**：此表生成的账单不再推送小程序
- **需求3核心**：所有"押金"文案→"保证金"
- `has_move_to_new` 字段表示数据迁移状态

---

### ⭐⭐ 重要关联表

#### 4. `sale_contract_bg` — 变更合同表（0条）

| 字段 | 说明 |
|------|------|
| `contract_id` | 原合同ID |
| `contract_no` | BG + 原编号 + '-' + 变更序号 |
| `enable_date` | 变更生效日期 |
| `total_deposit` | 保证金总额 |

**触发条件**：`add_type=1` 时创建

---

#### 5. `sale_contract_xy` — 续签合同表（0条）

| 字段 | 说明 |
|------|------|
| `contract_id` | 原合同ID |
| `contract_no` | XY + 原编号 + '-' + 续约序号 |
| `total_deposit` | 保证金总额 |

**触发条件**：`add_type=2` 时创建

---

#### 6. `sale_contract_yq` — 延期合同表（0条）

| 字段 | 说明 |
|------|------|
| `contract_id` | 原合同ID |
| `days` | 延期天数 |
| `free_days` | 复业免租天数 |
| `delay_pay` | 1=延交租金, 0=不延交 |
| `bills` | 影响的期数，如"第7期,第8期" |
| `months` | 顺延租金月份，如"8月,11月" |
| `last_end_date` | 合同延期至 |
| `enabled` | 0=未生效, 1=已生效, 2=撤销 |

---

#### 7. `sale_bill_pay_log` — 账单支付流水表（128条）

| 字段 | 说明 |
|------|------|
| `bill_id` | 关联 sale_bill.id |
| `pay_time` | 支付时间 |
| `pay_method` | 支付方式 |
| `pay_money` | 支付金额 |
| `login_user` | 操作人 |

---

#### 8. `sale_bill_edit_log` — 账单操作记录表（68条）

| 字段 | 说明 |
|------|------|
| `bill_id` | 关联 sale_bill.id |
| `item` | 操作项目 |
| `content` | 操作内容 |
| `login_user` | 操作人 |

**需求2关联**：新增账单备注后，操作记录会记录备注变更

---

#### 9. `sale_deposit_edit_log` — 保证金操作记录表（363条）

| 字段 | 说明 |
|------|------|
| `deposit_id` | 关联 sale_deposit.id |
| `item` | 操作项目 |
| `content` | 操作内容 |
| `login_user` | 操作人 |

**需求3关联**：操作记录中"押金"文案需改为"保证金"

---

#### 10. `sale_notify_log` — 推送通知日志表（10条）

| 字段 | 说明 |
|------|------|
| `bill_id` | 关联 sale_bill.id（⚠️ 不是 sale_deposit.id） |
| `content` | 发送内容 |
| `revicers` | 接收人 |
| `type` | 0=微信公众号, 1=邮箱 |

**⚠️ 关键发现**：`bill_id` 只关联 `sale_bill`，保证金账单推送可能不经过此表

---

#### 11. `sale_push` / `sale_push_currency` / `sale_push_map` — 推送人相关

| 表名 | 说明 | 数据量 |
|------|------|--------|
| `sale_push` | 推送人表（捆绑俱乐部） | 11条 |
| `sale_push_currency` | 通用推送人表（支持多俱乐部） | 2条 |
| `sale_push_map` | 推送人-俱乐部映射表 | 11条 |

**需求1关联**：推送逻辑需过滤保证金账单

---

#### 12. `sale_merinfo` — 俱乐部账单配置表（96条）

| 字段 | 说明 |
|------|------|
| `club_id` | 俱乐部ID |
| `bill_day` | 账单日 |
| `bill_status` | 账单状态 |

**用途**：一个俱乐部多个合同时，按此表查询账单日和状态

---

## 三、分账业务专项分析

### 分账字段分布（sale_bill 表）

| 字段 | 类型 | 说明 | 当前数据 |
|------|------|------|----------|
| `bill_type=4` | int | 计分系统分账账单 | 0条 |
| `share_count` | int | 分账设备数 | NULL |
| `share_no` | bigint | 分账编码（关联 ledger_month.id） | NULL |
| `share_price` | bigint | 分账金额 | NULL |
| `share_date` | varchar(10) | 分账年月 | NULL |
| `share_periods` | varchar(100) | 分账周期 | NULL |
| `share_delay` | bigint | 分账滞纳金 | NULL |
| `sync_share_time` | datetime | 同步分账时间 | NULL |

### 分账模式(mode=6)业务流程

```
合同签订(mode=6)
    ↓
合同生效(enabled=1)
    ↓
按账单日生成账单(bill_type=4)
    ↓
填写分账信息(share_count, share_no, share_price...)
    ↓
同步到小超智管分账系统(sync_share_time)
    ↓
俱乐部收到分账收益
```

### 分账关联的外部表

分账编码 `share_no` 关联的是 **小超智管( xczg )数据库** 的 `ledger_month` 表：

```
supervisions.sale_bill.share_no → xczg.ledger_month.id
```

---

## 四、枚举值完整对照表

### mode（合作模式）— sale_contract

| 值 | 含义 | 数据量 | UI显示 |
|----|------|--------|--------|
| 1 | 月租/固定价格 | 240 | 月租 |
| 2 | 购买 | 14 | 购买 |
| 3 | 年租 | 16 | 年租 |
| 4 | 借用 | 9 | 借用 |
| 5 | 月租/阶梯价格 | 9 | 月租-阶梯 |
| 6 | 月租/分账(轻租增收) | 0 | 月租-分账 |

### status（账单状态）— sale_bill

| 值 | 含义 | 数据量 |
|----|------|--------|
| 0 | 待生效 | 372 |
| 1 | 待支付 | 40 |
| 2 | 已支付 | 15 |
| 3 | 已逾期 | 128 |
| 4 | 已停用 | - |
| 5 | 已终止 | 1344 |
| 6 | 被变更取代 | - |

### status（账单状态）— sale_deposit

| 值 | 含义 | 数据量 |
|----|------|--------|
| 0 | 待生效 | 8 |
| 1 | 待支付 | 113 |
| 2 | 已支付 | 7 |

### enabled（生效状态）— sale_contract

| 值 | 含义 | 数据量 |
|----|------|--------|
| 0 | 未生效 | 58 |
| 1 | 已生效 | 131 |
| 2 | 已失效 | 107 |

### add_type（合同类型）— sale_contract

| 值 | 含义 | 数据量 |
|----|------|--------|
| 0 | 原合同（新增） | 183 |
| 1 | 变更合同 | 84 |
| 2 | 续约合同 | 29 |

### sign_type（签约类型）— sale_contract

| 值 | 含义 | 数据量 |
|----|------|--------|
| 0 | 未知(历史数据) | 22 |
| 1 | 首次签约 | 202 |
| 2 | 到期续签 | 38 |
| 3 | 政策续签 | 34 |

### bill_type（账单类型）— sale_bill

| 值 | 含义 | 数据量 |
|----|------|--------|
| 0 | 月租账单 | 1802 |
| 1 | 年租账单 | 30 |
| 2 | 购买账单 | 12 |
| 3 | 其它账单 | 55 |
| 4 | 计分系统分账账单 | 0 |

### category（保证金类型）— sale_deposit

| 值 | 含义 | 数据量 |
|----|------|--------|
| 0 | 月租 | 109 |
| 1 | 借用 | 8 |
| 2 | 保证金 | 11 |

### pay_method（支付方式）— sale_bill / sale_deposit

| 值 | 含义 |
|----|------|
| 0 | 系统缴费 |
| 1 | 微信支付 |
| 2 | 支付宝 |

---

## 五、业务关联关系图

```
┌─────────────────────────────────────────────────────────────────┐
│                        合同生命周期                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐       │
│  │  新增合同     │───→│  变更合同(bg) │───→│  续签合同(xy) │       │
│  │ add_type=0   │    │ add_type=1   │    │ add_type=2   │       │
│  └──────┬───────┘    └──────────────┘    └──────────────┘       │
│         │                                                         │
│         ↓ enabled=1 + total_deposit > 0                           │
│  ┌──────────────────┐                                            │
│  │  生成保证金账单   │──→ sale_deposit (不再推送小程序)            │
│  │  (需求1: 移除推送)│                                            │
│  └──────────────────┘                                            │
│         │                                                         │
│         ↓ 按账单日生成                                             │
│  ┌──────────────────┐                                            │
│  │  生成月租账单     │──→ sale_bill (bill_type=0)                 │
│  │                  │                                             │
│  │  分账模式(mode=6)│──→ sale_bill (bill_type=4)                  │
│  └──────────────────┘                                            │
│         │                                                         │
│         ↓ 支付                                                    │
│  ┌──────────────────┐                                            │
│  │  支付流水记录     │──→ sale_bill_pay_log                       │
│  └──────────────────┘                                            │
│         │                                                         │
│         ↓ 推送通知                                                │
│  ┌──────────────────┐                                            │
│  │  推送日志         │──→ sale_notify_log (bill_id关联sale_bill)  │
│  └──────────────────┘                                            │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────
│                        分账业务流程                              │
─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  合同签订(mode=6)                                                │
│       ↓                                                          │
│  合同生效(enabled=1)                                             │
│       ↓                                                          │
│  生成账单(bill_type=4)                                           │
│       ↓                                                          │
│  填写分账信息                                                    │
│  - share_count (设备数)                                          │
│  - share_no (关联 xczg.ledger_month.id)                          │
│  - share_price (分账金额)                                        │
│  - share_date (分账年月)                                         │
│  - share_periods (分账周期)                                      │
│       ↓                                                          │
│  同步到小超智管(sync_share_time)                                  │
│       ↓                                                          │
│  俱乐部收到分账收益                                               │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 六、测试重点关注

### 需求1：保证金推送移除

| 测试点 | 验证表 | 验证字段 |
|--------|--------|----------|
| 合同生效后不推送保证金账单 | sale_deposit | status, contract_no |
| 推送日志不包含保证金 | sale_notify_log | bill_id（应只关联sale_bill） |
| 手动新增保证金不推送 | sale_deposit | category=2 |

### 需求2：账单备注

| 测试点 | 验证表 | 验证字段 |
|--------|--------|----------|
| 新增账单备注存储 | sale_bill | add_content |
| 操作记录记录备注变更 | sale_bill_edit_log | item, content |

### 需求3：术语合规化

| 测试点 | 验证表 | 验证字段 |
|--------|--------|----------|
| 押金→保证金文案 | sale_deposit | 前端显示 |
| 租金→服务费文案 | sale_bill | add_content中"租金"→"服务费" |
| 操作记录文案 | sale_deposit_edit_log | content中"押金"→"保证金" |

### V3.8.11：分账模式

| 测试点 | 验证表 | 验证字段 |
|--------|--------|----------|
| 新增分账合同 | sale_contract | mode=6 |
| 生成分账账单 | sale_bill | bill_type=4 |
| 分账信息填写 | sale_bill | share_count, share_no, share_price |
| 分账同步 | sale_bill | sync_share_time |
| 分账编码关联 | sale_bill.share_no → xczg.ledger_month.id | 跨库关联 |

---

## 七、金额单位说明

**所有金额字段单位均为「分」**，显示时需 `/100` 转换为元：

| 表 | 金额字段 | 说明 |
|----|---------|------|
| sale_contract | month_money, total_deposit, contract_money, total_money, total_device_money, price_1~6 | 分 |
| sale_bill | money, money_updated, money_delay, pay_money, share_price, share_delay | 分 |
| sale_deposit | money, money_in, money_refund, money_income, pay_money | 分 |

---

## 八、常见SQL查询模板

### 查询某俱乐部的所有合同

```sql
SELECT * FROM sale_contract 
WHERE club_id = ? 
ORDER BY create_time DESC;
```

### 查询某合同的账单列表

```sql
SELECT * FROM sale_bill 
WHERE contract_id = ? 
ORDER BY bill_no ASC;
```

### 查询逾期账单

```sql
SELECT * FROM sale_bill 
WHERE status = 3 
ORDER BY end_date ASC;
```

### 查询待推送的账单

```sql
SELECT b.*, c.club_id 
FROM sale_bill b
JOIN sale_contract c ON b.contract_id = c.id
WHERE b.status = 1  -- 待支付
  AND b.last_notify_time IS NULL;
```

### 查询分账账单

```sql
SELECT * FROM sale_bill 
WHERE bill_type = 4 
ORDER BY share_date DESC;
```

### 查询保证金账单

```sql
SELECT * FROM sale_deposit 
WHERE contract_no = ? 
ORDER BY create_time DESC;
```
