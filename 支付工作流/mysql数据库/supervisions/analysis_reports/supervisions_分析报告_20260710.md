# supervisions 数据库分析报告 — 合同/保证金/账单模块

- **数据库**：`supervisions` (121.40.243.17:3306)
- **分析时间**：2026-07-10
- **分析背景**：计分系统管理后台，本次迭代涉及3个需求
- **数据来源**：INFORMATION_SCHEMA.COLUMNS（含开发写的字段注释）

---

## 一、本次迭代需求概览

| # | 需求 | 优先级 | 核心变更 |
|---|------|--------|---------|
| 1 | 移除球房助手中关于押金账单的推送通知 | **P0** | 押金账单不再推送小程序、不再小程序可见 |
| 2 | 调整手动新增账单中的展示信息 | P1 | 新增「账单备注」字段 |
| 3 | 合同及账单财务术语合规化调整 | P1 | 押金→保证金、租金→服务费（纯UI文案） |

---

## 二、需要重点关注的表（按需求关联度排序）

### ⭐⭐⭐ 核心表（需求直接修改）

#### 1. `sale_contract` — 销售合同（表注释：销售合同）

**数据量**：225条

| 字段 | 类型 | 注释（开发原文） | 枚举值说明 | 关联需求 |
|------|------|-----------------|-----------|---------|
| `id` | bigint | 主键 | - | - |
| `club_id` | bigint | 俱乐部主键 | - | - |
| `contract_no` | varchar(30) | 合同编号 | - | - |
| `mode` | int | 合作模式 | **1=月租/固定价格, 2=购买, 3=年租, 4=信用, 5=月租/阶梯价格, 6=月租/分账(轻租增收)** | 需求1 |
| `device_count` | int | 设备数量 | - | - |
| `month_money` | bigint | 每月缴费金额 | - | - |
| `charging_begin_time` | datetime | 计费开始时间 | - | - |
| `bill_day` | int | 账单日 | - | - |
| `charging_end_time` | datetime | 合同结束日期 | - | - |
| `month` | int | 总期数 | - | - |
| `month_payed` | int | 已缴费期数 | - | - |
| `contract_file` | varchar(300) | 电子合同 | - | - |
| `bill_status` | int | 账单状态 | **0=待支付, 1=已支付, 2=已逾期** | - |
| `total_money` | bigint | 收款总额 | - | - |
| `total_deposit` | bigint | **押金总额** | → 需求3文案: 保证金总额 | **需求3** |
| `enabled` | tinyint | 生效状态 | **0=未生效, 1=已生效** | 需求1(生效后生成押金账单) |
| `description` | varchar(500) | 描述 | - | - |
| `start_date` | date | 合同开始日期 | - | - |
| `end_date` | date | 合同结束日期 | - | - |
| `app_pay_time` | datetime | 手动app的支付时间 | - | - |
| `contract_money` | bigint | 合同金额(与收款总额无关) | - | - |
| `total_device_money` | bigint | 设备总金额 | - | - |
| `sale_note` | varchar(100) | 活动备注 | - | - |
| `count_1~6` | int | 数量(用于显示设备明细) | - | - |
| `price_1~6` | int | 价格(用于显示设备明细) | - | - |
| `manager` | varchar(255) | 负责人 | - | - |
| `rent_name` | varchar(255) | 借用方名称 | - | - |
| `add_type` | int | 合同类型 | **0=原合同, 1=变更合同, 2=续约合同** | 需求1 |
| `original_id` | bigint | 原合同id | - | - |
| `bill_begin_date` | datetime | 账单生效时间(仅变更合同有效) | - | - |
| `sign_type` | tinyint | 签约类型 | **0=未知(历史数据), 1=首次签约, 2=到期续签, 3=政策续签** | 需求1 |
| `bill_json` | json | 帐单配置明细 | - | 需求1(押金账单推送配置) |

**分布统计**：
- `mode`: 1(租赁)=196, 2(购买)=12, 3=15, 4=7
- `sign_type`: 0(历史)=22, 1(首次)=145, 2(到期续签)=28, 3(政策续签)=33
- `add_type`: 0(原合同)=132, 1(变更)=70, 2(续约)=26
- `enabled`: 大部分为1(已生效)

**重点关注**：
- **需求1**：合同生效(`enabled=1`) + `total_deposit > 0` 时自动生成押金账单 → 推送链路需过滤
- **需求1**：押金账单由三种操作触发：新增合同(`add_type=0`)、变更合同(`add_type=1`)、续约合同(`add_type=2`)
- **需求3**：`total_deposit` 字段注释为"押金总额"，前端文案需改为"保证金总额"

---

#### 2. `sale_bill` — 账单表（表注释：无）

**数据量**：1,575条

| 字段 | 类型 | 注释（开发原文） | 关联需求 |
|------|------|-----------------|---------|
| `id` | bigint | 主键 | - |
| `contract_id` | bigint | 合同表主键 | - |
| `bill_no` | int | 期数 | - |
| `begin_date` | date | 账单开始时间 | - |
| `end_date` | date | 账单结束时间 | - |
| `money` | bigint | 合同账单金额 | - |
| `money_updated` | bigint | 修改账单金额 | - |
| `day` | int | 账单日 | - |
| `status` | int | 账单状态: **0待生效 1待支付 2已支付 3已逾期 4已停用 5已终止 6被变更取代** | - |
| `money_delay` | bigint | 滞纳金 | - |
| `pay_time` | datetime | 支付时间 | - |
| `pay_money` | bigint | 收款金额 | - |
| `pay_method` | int | **0系统缴费 1微信支付 2支付宝** | - |
| `note` | varchar(300) | 备注 | - |
| `bill_type` | int | **0月租账单, 1年租账单, 2购买账单, 3其它账单, 4计分系统分账账单** | **需求1/2** |
| `add_content` | varchar(300) | 手动添加的账单的详情 | **需求2(账单备注)** |
| `add_club_id` | int | 手动添加的其它账单的俱乐部id | 需求2 |
| `last_notify_time` | datetime | 上次发送提醒的时间 | 需求1(推送验证) |
| `bill_payno` | varchar(100) | 账单号 | - |
| `transaction_id` | varchar(100) | 微信交易单号 | - |
| `update_by_yq_id` | bigint | 修改该账单状态的延期合同id | - |
| `add_by_yq_id` | bigint | 添加该账单的延期合同id | - |
| `share_count` | int | 分账设备数 | - |
| `share_no` | bigint | 分账编码 | - |
| `store_no` | varchar(32) | 对应小超智管的门店编号 | - |

**bill_type 分布**：0(月租)=1499, 1(年租)=28, 2(购买)=11, 3(其它)=37, 4(分账)=0

**⚠️ 重要纠正**：之前把 `bill_type=0` 误判为"押金账单"，实际上：
- **bill_type=0 是月租账单**（1499条）
- **押金账单不在 `sale_bill` 表中，而在 `sale_deposit` 表中！**
- 需求1的核心不是过滤 `sale_bill` 的某类账单，而是**`sale_deposit` 生成的账单不走推送链路**

**重点关注**：
- **需求1**：押金账单不在 `sale_bill` 里，在 `sale_deposit` 里 → 推送逻辑要跳过 `sale_deposit` 触发的推送
- **需求2**：`add_content` 字段注释为"手动添加的账单的详情" → 这就是"账单备注"的存储位置，确认无需新增字段
- **需求3**：账单明细中"计分系统租金" → "计分系统服务费"（可能在 `add_content` 或前端枚举中）

---

#### 3. `sale_deposit` — 押金/保证金表（表注释：无）

**数据量**：95条

| 字段 | 类型 | 注释（开发原文） | 关联需求 |
|------|------|-----------------|---------|
| `id` | bigint | 主键 | - |
| `money` | bigint | **押金金额** → 保证金金额 | **需求3** |
| `rent_name` | varchar(255) | 支付方名称 | - |
| `club_id` | int | 俱乐部id | - |
| `contract_no` | varchar(30) | 合同编号 | 需求1 |
| `category` | int | **0=月租, 1=借用, 2=保证金** | **需求1/3** |
| `money_in` | bigint | **入账押金金额** → 入账保证金金额 | **需求3** |
| `status` | int | 账单状态: **0待生效 1待支付 2已支付** | - |
| `money_refund` | bigint | **已退押金金额** → 已退保证金金额 | **需求3** |
| `money_income` | bigint | 押金转收入 → 保证金转收入 | **需求3** |
| `note` | varchar(2000) | 备注 | - |
| `pay_order` | varchar(255) | 支付交易号 | - |
| `has_move_to_new` | tinyint | 1=已经迁移到新的押金单 | - |

**category 分布**：0(月租)=78, 1(借用)=11, 2(保证金)=6

**重点关注**：
- **需求1**：这就是押金账单的核心表！合同触发(`total_deposit>0`)和手动新增两种方式都写入此表 → 此表数据不再推送小程序
- **需求3**：表名虽然还是 `sale_deposit`，但前端所有"押金"文案→"保证金"

---

#### 4. `sale_notify_log` — 推送通知日志表

**表注释**：无（实际是推送记录）

| 字段 | 类型 | 注释（开发原文） | 关联需求 |
|------|------|-----------------|---------|
| `id` | bigint | 自增长id | - |
| `bill_id` | int | **账单id** → 关联 sale_bill.id | **需求1** |
| `content` | varchar(255) | 发送内容 | 需求1 |
| `revicers` | varchar(300) | 接收人 | 需求1 |
| `send_time` | datetime | 发送时间 | 需求1 |
| `type` | int | **0=微信公众号, 1=邮箱** | 需求1 |

**⚠️ 关键发现**：`bill_id` 关联的是 `sale_bill.id`，**不是 `sale_deposit.id`**！
这意味着推送日志只记录 `sale_bill`（月租/年租/购买/其它账单）的推送，`sale_deposit` 的推送可能走的是不同的日志表或没有单独记录。

**重点关注**：
- **需求1**：需确认押金账单的推送是否也写入此表（如果 `bill_id` 只关联 `sale_bill`，则押金推送可能不经过此表）

---

#### 5. `sale_push` — 推送人表（表注释：无）

| 字段 | 类型 | 注释（开发原文） |
|------|------|-----------------|
| `id` | bigint | 主键 |
| `wechat` | varchar(255) | 微信号 |
| `mobile` | varchar(20) | 手机号 |
| `club_id` | int | 俱乐部id |
| `name` | varchar(255) | 姓名 |
| `binded` | tinyint | 绑定,1=已绑定 |

**重点关注**：
- **需求1**：推送时查询此表获取推送目标 → 需在推送逻辑中跳过押金类账单

---

#### 6. `sale_push_currency` — 通用推送人表

**表注释**：通用推送人表。原来的推送人表，深度捆绑了俱乐部，无法将一个人添加到多个俱乐部

| 字段 | 类型 | 注释 |
|------|------|------|
| `id` | bigint | 主键 |
| `wechat` | varchar(255) | 微信号 |
| `mobile` | varchar(20) | 手机号 |
| `club_id` | int | 俱乐部id |
| `name` | varchar(255) | 姓名 |
| `binded` | tinyint | 绑定,1=已绑定 |

**重点关注**：
- **需求1**：与 `sale_push` 类似的推送路径，都需过滤押金账单

---

#### 7. `sale_push_map` — 推送人-俱乐部映射表

| 字段 | 类型 | 注释 |
|------|------|------|
| `push_id` | int | 通用推送人id |
| `club_id` | int | 俱乐部id |

**重点关注**：
- **需求1**：推送人与俱乐部的多对多映射，推送逻辑可能通过此表查询

---

### ⭐⭐ 重要关联表

#### 8. `sale_contract_bg` — 变更合同表（表注释：销售合同）

| 字段 | 类型 | 注释 |
|------|------|------|
| `contract_id` | bigint | 原合同ID |
| `contract_no` | varchar(20) | 合同编号 |
| `total_deposit` | bigint | 押金总额 → 保证金总额 |
| `start_date` / `end_date` | date | 合同起止日期 |

**重点关注**：合同变更(`add_type=1`)时也会生成押金账单 → 需求1需覆盖

#### 9. `sale_contract_xy` — 续签合同表（表注释：销售合同）

| 字段 | 类型 | 注释 |
|------|------|------|
| `contract_id` | bigint | 原合同ID |
| `contract_no` | varchar(20) | 合同编号 |
| `total_deposit` | bigint | 押金总额 |

**重点关注**：合同续约(`add_type=2`)时也会生成押金账单 → 需求1需覆盖

#### 10. `sale_contract_yq` — 延期合同表（表注释：销售合同）

| 字段 | 类型 | 注释 |
|------|------|------|
| `contract_id` | bigint | 原合同ID |
| `days` | int | 延期天数 |
| `free_days` | int | 免费天数 |
| `delay_pay` | int | 延期缴费 |

**重点关注**：延期可能影响账单生成逻辑

#### 11. `sale_bill_edit_log` — 账单操作记录表

| 字段 | 类型 | 注释 |
|------|------|------|
| `bill_id` | int | 账单id |
| `update_time` | datetime | 操作时间 |
| `item` | varchar(255) | 操作项目 |
| `content` | varchar(255) | 操作内容 |
| `login_user` | varchar(255) | 操作人 |

**重点关注**：需求2新增账单备注后，操作记录需记录备注变更

#### 12. `sale_deposit_edit_log` — 押金操作记录表

| 字段 | 类型 | 注释 |
|------|------|------|
| `deposit_id` | int | 押金id |
| `update_time` | datetime | 操作时间 |
| `item` | varchar(255) | 操作项目 |
| `content` | varchar(255) | 操作内容 |
| `login_user` | varchar(255) | 操作人 |

**重点关注**：需求3有"押金"文案需改为"保证金"

#### 13. `sale_bill_pay_log` — 账单支付流水表

| 字段 | 类型 | 注释 |
|------|------|------|
| `id` | int | 流水号 |
| `bill_id` | int | 账单的id |
| `pay_time` | datetime | 支付时间 |
| `pay_method` | varchar(255) | 支付方式 |
| `pay_money` | varchar(255) | 支付金额 |
| `login_user` | varchar(255) | 操作人 |

#### 14. `sale_merinfo` — 俱乐部账单配置表

**表注释**：一个俱乐部多个合同,会导致俱乐部管理页面没法按照账单日,账单状态进行查询,所以增加这个表

| 字段 | 类型 | 注释 |
|------|------|------|
| `club_id` | bigint PK | - |
| `bill_day` | int | 账单日 |
| `bill_status` | int | 账单状态 |

**数据量**：仅3条

---

## 三、纠正后的枚举值对照表

### sign_type（签约类型）— sale_contract
| 值 | 含义 | 数据量 |
|----|------|--------|
| 0 | 未知(历史数据) | 22 |
| **1** | **首次签约** | **145** |
| 2 | 到期续签 | 28 |
| 3 | 政策续签 | 33 |

### add_type（合同类型）— sale_contract
| 值 | 含义 | 数据量 |
|----|------|--------|
| 0 | 原合同（新增） | 132 |
| 1 | 变更合同 | 70 |
| 2 | 续约合同 | 26 |

### mode（合作模式）— sale_contract
| 值 | 含义（注释） | UI显示 | 数据量 | 是否有押金 |
|----|------------|--------|--------|-----------|
| 1 | 月租/固定价格 | 月租 | 196 | ✅ 有 |
| 2 | 购买 | 购买 | 12 |  无 |
| 3 | 年租 | 年租 | 15 | ❌ 无 |
| 4 | 信用 | 信用 | 7 | ❌ 无 |
| 5 | 月租/阶梯价格 | 月租-阶梯 | - | ✅ 有 |
| 6 | 月租/分账(轻租增收) | 月租-分账 | - |  无 |

**V3.8.11 需求变更**：将 mode=1(月租) 细化为二级分类：
- 月租 → 固定价格（原 mode=1）
- 月租 → 阶梯价格（新增 mode=5）
- 月租 → 分账(轻租增收)（新增 mode=6）

### bill_type（账单类型）— sale_bill
| 值 | 含义 | 数据量 |
|----|------|--------|
| 0 | 月租账单 | 1499 |
| 1 | 年租账单 | 28 |
| 2 | 购买账单 | 11 |
| 3 | 其它账单 | 37 |
| 4 | 计分系统分账账单 | 0 |

### bill_status（账单状态）— sale_contract
| 值 | 含义 |
|----|------|
| 0 | 待支付 |
| 1 | 已支付 |
| 2 | 已逾期 |

### status（账单状态）— sale_bill
| 值 | 含义 |
|----|------|
| 0 | 待生效 |
| 1 | 待支付 |
| 2 | 已支付 |
| 3 | 已逾期 |
| 4 | 已停用 |
| 5 | 已终止 |
| 6 | 被变更取代 |

### status（账单状态）— sale_deposit
| 值 | 含义 |
|----|------|
| 0 | 待生效 |
| 1 | 待支付 |
| 2 | 已支付 |

### category（押金类型）— sale_deposit
| 值 | 含义 | 数据量 |
|----|------|--------|
| 0 | 月租 | 78 |
| 1 | 借用 | 11 |
| 2 | 保证金 | 6 |

### pay_method（支付方式）— sale_bill / sale_deposit
| 值 | 含义 |
|----|------|
| 0 | 系统缴费 |
| 1 | 微信支付 |
| 2 | 支付宝 |

### type（推送类型）— sale_notify_log
| 值 | 含义 |
|----|------|
| 0 | 微信公众号 |
| 1 | 邮箱 |

---

## 四、需求-表影响矩阵（修正版）

| 表名 | 需求1: 押金推送移除 | 需求2: 账单备注 | 需求3: 术语合规化 |
|------|:---:|:---:|:---:|
| **sale_contract** | ⭐ 触发逻辑(enabled+total_deposit) | - | ⭐ total_deposit文案"押金总额"→"保证金总额" |
| **sale_bill** | - (押金不在此表) | ⭐ add_content="手动添加的账单的详情" | - |
| **sale_deposit** | ⭐⭐ 核心！押金账单在此表 | - | ⭐ money/money_in/money_refund/money_income 全部文案 |
| **sale_push** | ⭐ 推送过滤 | - | - |
| **sale_push_currency** | ⭐ 推送过滤 | - | - |
| **sale_push_map** | 可能影响 | - | - |
| **sale_notify_log** | ⭐ 验证用(bill_id关联sale_bill) | - | - |
| **sale_contract_bg** | ⭐ 变更触发 | - | total_deposit文案 |
| **sale_contract_xy** | ⭐ 续签触发 | - | total_deposit文案 |
| **sale_contract_yq** | 需确认 | - | - |
| **sale_bill_edit_log** | - | 可能影响 | - |
| **sale_deposit_edit_log** | - | - | ⭐ 操作记录中"押金"文案 |
| **sale_bill_pay_log** | - | - | - |
| **sale_merinfo** | 可能影响 | - | - |

---

## 五、核心表关系图（修正版）

```
sale_contract (合同主表)
  ├── mode: 1=租赁(月租), 2=购买, 3=年租, 4=借用
  ├── sign_type: 1=首次签约, 2=到期续签, 3=政策续签
  ├── add_type: 0=原合同, 1=变更, 2=续约
  ├── enabled: 0=未生效, 1=已生效
  └── total_deposit > 0 且 enabled=1 时 → 生成押金账单到 sale_deposit
       │
       ├── sale_deposit (押金/保证金账单) ← 需求1核心：不推送小程序
       │     ├── category: 0=月租, 1=借用, 2=保证金
       │     └── status: 0=待生效, 1=待支付, 2=已支付
       │
       └── sale_bill (费用账单)
             ├── bill_type: 0=月租, 1=年租, 2=购买, 3=其它, 4=分账
             └── status: 0=待生效~6=被变更取代

推送链路:
sale_bill (月租/年租/购买/其它账单)
  → sale_push / sale_push_currency (获取推送人)
    → sale_push_map (俱乐部映射)
      → sale_notify_log (推送日志, bill_id → sale_bill.id)
      
⚠️ sale_deposit 的推送可能不经过 sale_notify_log（因为 bill_id 关联的是 sale_bill）

俱乐部配置:
sale_merinfo (club_id PK) → bill_day, bill_status
```

---

## 六、数据量总览

| 表名 | 行数 | 数据大小 | 重要度 |
|------|------|---------|--------|
| `sale_contract` | 225 | 32KB | ⭐⭐ |
| `sale_bill` | 1,575 | 224KB | ⭐⭐⭐ |
| `sale_deposit` | 95 | 32KB | ⭐⭐⭐ |
| `sale_push` | 11 | 32KB | ⭐⭐ |
| `sale_push_currency` | ~11 | 32KB | ⭐⭐ |
| `sale_push_map` | 3 | 16KB | ⭐⭐ |
| `sale_notify_log` | ~11 | 32KB | ⭐⭐ |
| `sale_contract_bg` | 13 | 16KB | ⭐ |
| `sale_contract_xy` | 9 | 16KB | ⭐ |
| `sale_contract_yq` | 6 | 16KB | ⭐ |
| `sale_bill_edit_log` | ~6 | 16KB | ⭐⭐ |
| `sale_deposit_edit_log` | ~6 | 16KB | ⭐ |
| `sale_bill_pay_log` | ~6 | 16KB | ⭐ |
| `sale_merinfo` | 3 | 16KB | ⭐ |
