# 小超智管 — 支付业务技能规范（Skill）

> 适用系统：小超智管（台球厅商户管理后台）
> 支付方式：美团核销 / 抖音核销 / 现金支付 / 余额支付 / 拉卡拉支付（线下扫码 + 线上小程序）
> 生效日期：2026-07-18
> 维护人：测试组

---

## 一、支付测试强制规范

### 1.1 必须执行的测试项（红线）

以下测试项在每次涉及支付相关代码变更时**必须执行**，缺一不可：

| 序号 | 测试项 | 触发条件 | 通过标准 |
|------|--------|----------|----------|
| 1 | 支付回调幂等性 | 任何支付回调逻辑变更 | 同一回调并发100次，订单只处理一次 |
| 2 | 余额并发扣减 | 余额扣减逻辑变更 | 并发扣减不出现负余额 |
| 3 | 混合支付回滚 | 混合支付逻辑变更 | 部分失败时已扣部分能回滚 |
| 4 | 折扣计算边界 | 折扣/优惠券逻辑变更 | 边界值（余额=0、优惠=全额）计算正确 |
| 5 | 核销幂等性 | 美团/抖音核销逻辑变更 | 同一券码重复核销不产生多笔订单 |

### 1.2 Bug 状态管理规范

| 规则 | 说明 |
|------|------|
| **涉及资金安全的 Bug 不允许标记"已关闭"** | 除非有明确的修复代码和回归测试通过记录 |
| 无法立即修复的支付 Bug → 标记"挂起" | 必须在评论中写明：挂起原因、风险等级、后续处理计划 |
| 挂起的 Bug 需在每个版本发布前重新评估 | 确认风险是否可接受，是否纳入修复排期 |
| 已关闭的支付 Bug 如发现未真正修复 → 立即重新打开 | 并追溯关闭审批人 |

### 1.3 测试报告规范

支付相关的测试报告中必须包含以下章节：

```
1. 测试范围（本次涉及哪些支付方式）
2. 并发测试结果（附测试脚本和数据库截图）
3. 已知问题清单（含挂起状态的 Bug 及风险评估）
4. 回归测试结果（如有历史 Bug 回归）
5. 发布建议（是否建议发布 / 需带条件发布）
```

---

## 二、支付挡板（Mock）规范

### 2.1 什么是支付挡板

支付挡板是在测试环境中**模拟第三方支付渠道（拉卡拉/微信/美团/抖音）行为**的伪服务，用于在不依赖真实支付渠道的情况下完成支付流程测试。

### 2.2 挡板必须支持的场景

| 场景编号 | 场景名称 | 模拟行为 | 测试目的 |
|----------|----------|----------|----------|
| M01 | 正常支付成功 | 收到请求后立即返回成功回调 | 验证正向流程 |
| M02 | 支付失败 | 返回失败状态码 | 验证失败处理逻辑 |
| M03 | 回调延迟 | 收到请求后延迟 5~10 秒再返回回调 | 验证超时/重复支付处理 |
| M04 | 回调丢失 | 收到请求后不返回任何回调 | 验证主动查询机制 |
| M05 | 重复回调 | 同一笔交易推送 3~5 次相同回调 | 验证幂等性 |
| M06 | 金额篡改 | 回调中金额与订单金额不一致 | 验证金额校验逻辑 |
| M07 | 签名错误 | 回调签名校验失败 | 验证明文传输攻击防护 |
| M08 | 并发回调 | 同一笔交易同时推送多笔回调 | 验证并发处理能力 |
| M09 | 部分支付成功 | 混合支付中一笔成功一笔失败 | 验证回滚逻辑 |
| M10 | 核销已失效券 | 模拟美团/抖音返回"券已核销/已过期" | 验证异常券处理 |

### 2.3 挡板接口设计规范

#### 拉卡拉支付挡板

```
POST /mock/lakala/pay
请求体：
{
  "orderNo": "ZT00002026071314264459-0005",
  "amount": 188.00,
  "scene": "M01",          // 场景编号：M01~M10
  "delayMs": 0             // 延迟毫秒数（M03场景使用）
}

响应：
{
  "code": 200,
  "message": "success",
  "data": {
    "tradeNo": "MOCK20260718001",
    "status": "SUCCESS",
    "amount": 188.00
  }
}
```

#### 微信/美团/抖音挡板

```
POST /mock/{channel}/verify
请求体：
{
  "voucherCode": "VOUCHER001",
  "scene": "M01"
}

响应：
{
  "code": 200,
  "message": "核销成功",
  "data": {
    "voucherCode": "VOUCHER001",
    "status": "VERIFIED",
    "amount": 100.00
  }
}
```

### 2.4 挡板使用注意事项

| 编号 | 规则 | 说明 |
|------|------|------|
| D01 | **挡板与生产环境严格隔离** | 挡板服务不得部署在生产环境，端口和域名必须区分 |
| D02 | **挡板日志必须完整记录** | 每次请求的请求体、响应体、时间戳必须记录，便于排查问题 |
| D03 | **挡板不支持真实扣款** | 挡板只模拟回调，不产生真实资金流动，测试前需明确告知参与测试的人员 |
| D04 | **挡板数据定期清理** | 每次测试前清理上一次的挡板数据，避免脏数据影响测试结果 |
| D05 | **挡板场景可配置** | 通过配置文件或请求参数切换场景，不要硬编码 |
| D06 | **挡板需支持并发** | 挡板本身不能成为性能瓶颈，需支持至少 50 QPS 的并发请求 |
| D07 | **挡板版本与接口版本对齐** | 支付接口升级时，挡板同步更新 |

---

## 三、支付代码审查规范

### 3.1 必须审查的代码点

当以下文件/模块发生变更时，必须触发支付专项 Code Review：

```
✅ 支付回调处理接口
✅ 余额扣减/增加逻辑
✅ 订单状态流转逻辑
✅ 折扣/优惠券计算逻辑
✅ 美团/抖音核销接口
✅ 退款逻辑
✅ 对账逻辑
```

### 3.2 Code Review 检查项

| 检查项 | 说明 | 严重程度 |
|--------|------|----------|
| 回调处理是否有幂等校验 | 同一交易单号多次回调是否只处理一次 | 🔴 致命 |
| 余额扣减是否在事务中 | 扣余额和创建订单是否在同一数据库事务 | 🔴 致命 |
| 订单状态机是否完整 | 是否覆盖所有状态流转，有无死状态 | 🔴 致命 |
| 金额计算是否使用 BigDecimal | 避免浮点数精度问题（如 0.1 + 0.2 ≠ 0.3） | 🔴 致命 |
| 回调签名是否校验 | 防止伪造支付回调 | 🔴 致命 |
| 是否有并发锁保护 | 余额扣减、订单状态更新是否有锁 | 🟠 严重 |
| 异常是否有回滚 | 支付失败时已扣余额/优惠券是否回滚 | 🟠 严重 |
| 日志是否记录关键字段 | 订单号、交易单号、金额是否完整记录 |  中等 |
| 超时是否有处理 | 支付超时后订单状态是否正确 | 🟡 中等 |

### 3.3 审查流程

```
开发提交代码
    ↓
自动触发支付相关模块识别
    ↓
标记需要支付专项 Review
    ↓
至少 2 人 Review（含 1 名测试）
    ↓
Review 通过后合并
    ↓
触发支付回归测试
```

---

## 四、支付相关数据库规范

### 4.1 表结构设计规范

| 规则 | 说明 |
|------|------|
| 订单表必须有唯一索引 | `order_no` 字段必须有唯一约束 |
| 支付流水表必须有唯一索引 | `trade_no`（交易单号）必须有唯一约束 |
| 余额变动必须有流水表 | 每次余额变更必须记录流水，禁止直接 UPDATE 余额 |
| 金额字段使用 DECIMAL | 禁止使用 FLOAT/DOUBLE，精度至少 2 位小数 |
| 状态字段使用枚举值 | 订单状态、支付状态使用明确的枚举值，禁止魔法数字 |

### 4.2 xczg 数据库实际表结构（基于 2026-07-18 真实数据）

#### 4.2.1 pay_order（支付订单表）

| 字段 | 类型 | 说明 | 备注 |
|------|------|------|------|
| id | bigint | 主键 ID | 自增 |
| no | varchar(64) | 支付单号 | 系统内部，如 P202607171208191 |
| merchant_order_id | varchar(255) | 商户订单号 | 格式：桌台订单号 - 雪花 ID |
| channel_code | varchar(32) | 渠道编码 | wx_offline / lakala / alipay 等 |
| price | bigint | 支付金额 | **单位：分**，查询时 price/100 转为元 |
| status | tinyint | 状态 | **0:未支付，10:支付成功，20:已退款，30:已关闭** |
| channel_order_no | varchar(64) | 渠道交易单号 | 微信/拉卡拉返回的交易号 |
| success_time | datetime | 支付成功时间 | 回调成功后更新 |
| create_time | datetime | 创建时间 | create 接口调用时生成 |
| update_time | datetime | 更新时间 | 状态变更时更新 |
| extension_id | bigint | 关联扩展表 ID | 关联 pay_order_extension.id |
| refund_price | bigint | 退款金额 | 单位：分 |
| channel_fee_price | bigint | 渠道手续费 | 单位：分 |
| subject | varchar(32) | 订单标题 | |
| body | varchar(128) | 订单描述 | |
| notify_url | varchar(1024) | 回调地址 | |
| expire_time | datetime | 过期时间 | |
| store_no | varchar(64) | 门店编号 | |
| merchant_no | varchar(64) | 商户编号 | |
| batch_id | varchar(64) | 批次号 | |

#### 4.2.2 pay_order_extension（支付扩展表）

| 字段 | 类型 | 说明 | 备注 |
|------|------|------|------|
| id | bigint | 主键 ID | 自增 |
| no | varchar(64) | 支付订单号 | 唯一索引 |
| order_id | bigint | 关联 pay_order.id | 外键关联 |
| channel_code | varchar(32) | 渠道编码 | 与 pay_order.channel_code 一致 |
| status | tinyint | 状态 | **0:未支付，10:支付成功，20:已退款，30:支付关闭** |
| channel_extras | text | 渠道扩展参数 | submit 时渠道返回的预支付信息 |
| channel_error_code | varchar(128) | 渠道错误码 | 支付失败时记录 |
| channel_error_msg | varchar(256) | 渠道错误信息 | 支付失败时记录 |
| channel_notify_data | varchar(4096) | 渠道回调原始数据 | callback 时记录完整回调内容 |
| create_time | datetime | 创建时间 | 与 pay_order 同时创建 |
| update_time | datetime | 更新时间 | 状态变更时更新 |

**pay_order 与 pay_order_extension 的区别：**
- `pay_order`：业务层，记录金额、状态、退款等业务信息
- `pay_order_extension`：渠道层，记录与支付渠道交互的技术细节（原始回调、错误信息、扩展参数）
- 关系：`pay_order.extension_id` → `pay_order_extension.id`（一对一）

#### 4.2.3 store_desk_orders_0（桌台订单表）

| 字段 | 类型 | 说明 | 备注 |
|------|------|------|------|
| id | bigint | 主键 ID | 自增 |
| order_no | varchar(32) | 桌台订单号 | 唯一索引，格式：ZT+ 门店 + 时间 - 序号 |
| parent_no | varchar(100) | 父订单号 | 合并账单场景使用 |
| status | varchar(32) | 订单状态 | **0:待支付，1:已开台，2:待结账，3:已支付，5:已退款，9:已关闭，10:已完成** |
| order_sum_money | decimal(10,2) | 订单总金额 | 台费 + 商品费 + 服务费 |
| actual_pay_money | decimal(10,2) | 实收金额 | 优惠后实际支付金额 |
| receive_pay_money | decimal(10,2) | 已收金额 | 已收到的金额 |
| no_pay_money | decimal(10,2) | 未付金额 | 还需支付的金额 |
| pay_time | datetime | 支付时间 | callback 成功后更新 |
| start_time | datetime | 开台时间 | |
| end_time | datetime | 结束时间 | 关台时间 |
| create_time | datetime | 创建时间 | |
| update_time | datetime | 更新时间 | |
| open_desk_type | tinyint | 开台方式 | 1:收银台，2:小程序，4:其他 |
| desk_name | varchar(100) | 桌台名称 | |
| desk_no | varchar(64) | 桌台编号 | |
| merchant_no | varchar(64) | 商户编号 | |
| store_no | varchar(64) | 门店编号 | |
| cashier | varchar(100) | 收银员 | |
| member_price | decimal(10,2) | 会员价 | |
| coupon_price | decimal(10,2) | 优惠券抵扣 | |
| refund_money | decimal(10,2) | 退款金额 | |
| desk_info | json | 桌台信息 | 包含 payWay、consumeDetail 等 |
| product_info | json | 商品信息 | |
| serve_info | json | 服务信息 | |

#### 4.2.4 store_payment（支付流水表）

| 字段 | 类型 | 说明 | 备注 |
|------|------|------|------|
| id | bigint | 主键 ID | 自增 |
| order_no | varchar(255) | 关联桌台订单号 | |
| payment_price | decimal(10,2) | 支付金额 | |
| fee_info | json | 费用信息 | |
| product_info | json | 商品明细 | 包含 productPrice、tailDiff 等 |
| serve_info | json | 服务明细 | |
| stored_info | json | 储值信息 | |
| group_buying_info | json | 团购信息 | |
| create_time | datetime | 创建时间 | callback 成功后创建 |

#### 4.2.5 store_desk_orders_payment_0（桌台支付明细表）

| 字段 | 类型 | 说明 | 备注 |
|------|------|------|------|
| id | bigint | 主键 ID | |
| order_no | varchar(64) | 关联桌台订单号 | |
| payment_price | decimal(10,2) | 支付金额 | |
| pay_type | varchar(32) | 支付方式 | wx_offline / lakala / balance 等 |
| pay_order_id | bigint | 关联 pay_order.id | |
| pay_time | datetime | 支付时间 | |
| payment_status | varchar(32) | 支付状态 | success / failed 等 |
| refund_price | decimal(10,2) | 退款金额 | |
| proportion | json | 分摊信息 | 包含 cashier、feePrice、productPrice |
| store_no | varchar(64) | 门店编号 | |

### 4.3 状态码速查表

| 表名 | 字段 | 值 | 含义 |
|------|------|-----|------|
| pay_order | status | 0 | 未支付 |
| pay_order | status | 10 | 支付成功 |
| pay_order | status | 20 | 已退款 |
| pay_order | status | 30 | 已关闭 |
| pay_order_extension | status | 0 | 未支付 |
| pay_order_extension | status | 10 | 支付成功 |
| pay_order_extension | status | 20 | 已退款 |
| pay_order_extension | status | 30 | 支付关闭 |
| store_desk_orders_0 | status | 0 | 待支付 |
| store_desk_orders_0 | status | 1 | 已开台 |
| store_desk_orders_0 | status | 2 | 待结账 |
| store_desk_orders_0 | status | 3 | 已支付 |
| store_desk_orders_0 | status | 5 | 已退款 |
| store_desk_orders_0 | status | 9 | 已关闭 |
| store_desk_orders_0 | status | 10 | 已完成 |

### 4.4 关键字段命名对照

| 概念 | 字段名 | 所在表 | 说明 |
|------|--------|--------|------|
| 桌台订单号 | `order_no` | store_desk_orders_0 | 如 ZT00002026071600004489-1 |
| 支付单号 | `no` | pay_order | 如 P202607171208191 |
| 商户订单号 | `merchant_order_id` | pay_order | 桌台订单号 + 雪花 ID |
| 渠道交易单号 | `channel_order_no` | pay_order | 微信/拉卡拉返回 |
| 支付金额 | `price` | pay_order | **单位：分**，需 price/100 |
| 实收金额 | `actual_pay_money` | store_desk_orders_0 | 单位：元 |
| 订单总金额 | `order_sum_money` | store_desk_orders_0 | 单位：元 |

---

## 五、支付接口版本管理规范

### 5.1 接口变更分类

| 变更类型 | 定义 | 影响范围 | 处理方式 |
|----------|------|----------|----------|
| 破坏性变更 | 接口请求/响应结构变化 | 所有调用方 | 新增版本号，旧版本保留至少 1 个迭代 |
| 非破坏性变更 | 新增可选字段 | 无影响 | 可直接发布 |
| Bug 修复 | 修复接口逻辑错误 | 修复对应场景 | 需回归测试通过后发布 |

### 5.2 挡板同步更新规则

```
接口版本变更 → 挡板同步更新
    ↓
挡板更新内容：
  1. 新增接口的 Mock 支持
  2. 变更接口的响应格式同步
  3. 废弃接口保留 Mock 但标记 deprecated
```

---

## 六、支付发布规范

### 6.1 发布前检查清单

- [ ] 支付相关代码 Review 已通过
- [ ] 支付回归测试全部通过
- [ ] 幂等性测试已通过（附测试报告）
- [ ] 挡板已同步更新（如有接口变更）
- [ ] 已知支付 Bug 已评估风险（挂起的 Bug 需确认）
- [ ] 数据库变更脚本已审核（涉及金额/状态字段变更）
- [ ] 回滚方案已准备（支付问题需支持快速回滚）

### 6.2 发布后验证

```
1. 发布后立即执行冒烟测试（每种支付方式各一笔）
2. 检查支付回调日志是否正常
3. 检查对账数据是否正常
4. 监控 30 分钟内有无支付异常告警
```

### 6.3 紧急回滚条件

出现以下情况时必须立即回滚：

| 条件 | 说明 |
|------|------|
| 支付回调处理报错率 > 5% | 可能是代码变更导致回调解析失败 |
| 出现重复扣款 | 幂等逻辑失效 |
| 余额扣减异常 | 出现负余额或余额不一致 |
| 订单状态卡死 | 支付成功但订单未更新 |

---

## 七、常见问题速查

### 7.1 测试阶段

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| 并发测试时报连接超时 | JMeter 连接池配置过小 | 增大连接池，或使用脚本并发 |
| 挡板回调未触发 | 挡板服务未启动或端口被占用 | 检查挡板服务状态和端口 |
| 余额扣减测试出现负数 | 代码未加并发锁 | 提交 Bug，标记为严重 |
| 美团核销测试返回"券无效" | 使用了过期的测试券码 | 更换有效测试券码 |

### 7.2 挡板使用

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| 挡板响应慢 | 挡板未部署在本地/内网 | 将挡板部署在测试环境内网 |
| 挡板数据混乱 | 未清理上次测试数据 | 每次测试前调用清理接口 |
| 挡板不支持某场景 | 场景未实现 | 联系开发补充挡板场景 |

### 7.3 Bug 处理

| 问题 | 处理方式 |
|------|----------|
| 发现重复扣款 Bug | 立即标记为严重，不允许关闭，必须修复或挂起 |
| 开发认为"不好修复" | 要求开发提供书面说明，测试评估风险后决定是否挂起 |
| 线上用户投诉重复扣款 | 追溯测试报告，确认是否测试过该场景 |

---

## 八、文档维护规范

| 文档 | 更新时机 | 责任人 |
|------|----------|--------|
| 支付业务流程与测试指南.md | 新增支付方式/流程变更时 | 测试组 |
| skill.md（本文档） | 规范变更时 | 测试组 |
| 挡板接口文档 | 挡板新增/变更场景时 | 开发 + 测试 |
| 测试报告 | 每次版本发布前 | 测试负责人 |

---

## 附录 A：支付场景枚举定义

```java
// 订单状态
enum OrderStatus {
    PENDING_PAYMENT,    // 待支付
    PAYING,             // 支付中（预锁状态）
    PAID,               // 已支付
    REFUNDED,           // 已退款
    CLOSED              // 已关闭
}

// 支付方式
enum PayMethod {
    LAKALA_OFFLINE,     // 拉卡拉线下扫码
    LAKALA_ONLINE,      // 拉卡拉线上（小程序微信支付）
    MEITUAN_VERIFY,     // 美团核销
    DOUYIN_VERIFY,      // 抖音核销
    BALANCE,            // 余额支付
    CASH                // 现金支付
}

// 挡板场景
enum MockScene {
    M01_NORMAL_SUCCESS,     // 正常成功
    M02_PAYMENT_FAILED,     // 支付失败
    M03_CALLBACK_DELAYED,   // 回调延迟
    M04_CALLBACK_LOST,      // 回调丢失
    M05_DUPLICATE_CALLBACK, // 重复回调
    M06_AMOUNT_TAMPERED,    // 金额篡改
    M07_SIGNATURE_ERROR,    // 签名错误
    M08_CONCURRENT_CALLBACK,// 并发回调
    M09_PARTIAL_SUCCESS,    // 部分成功
    M10_VOUCHER_EXPIRED     // 券已失效
}
```

## 附录 B：快速并发测试脚本模板

```bash
#!/bin/bash
# 支付回调幂等性测试脚本
# 用法：./test_idempotency.sh <order_no> <trade_no> <amount> <count>

ORDER_NO=$1
TRADE_NO=$2
AMOUNT=$3
COUNT=${4:-100}
API_URL="http://test-api.example.com/mock/lakala/callback"

echo "开始并发测试：订单=$ORDER_NO, 交易号=$TRADE_NO, 金额=$AMOUNT, 并发数=$COUNT"

for i in $(seq 1 $COUNT); do
  curl -s -X POST "$API_URL" \
    -H "Content-Type: application/json" \
    -d "{\"orderNo\":\"$ORDER_NO\",\"tradeNo\":\"$TRADE_NO\",\"amount\":$AMOUNT}" &
done

wait
echo "并发请求已发送完毕，请检查数据库验证结果"
echo "预期：订单 $ORDER_NO 的支付记录只有 1 条"
```

## 附录 C：挡板场景配置示例

```json
{
  "mock_config": {
    "lakala": {
      "default_scene": "M01",
      "scenes": {
        "M01": {
          "status": "SUCCESS",
          "response_code": "0000",
          "delay_ms": 0
        },
        "M03": {
          "status": "SUCCESS",
          "response_code": "0000",
          "delay_ms": 8000
        },
        "M04": {
          "status": "NO_CALLBACK",
          "response_code": null,
          "delay_ms": 0
        },
        "M05": {
          "status": "SUCCESS",
          "response_code": "0000",
          "repeat_count": 5,
          "delay_ms": 0
        }
      }
    }
  }
}
```
