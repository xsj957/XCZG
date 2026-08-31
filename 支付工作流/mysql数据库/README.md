# 超级赛事模块

> 本模块用于管理 xczg 台球 SaaS 系统中的超级赛事相关业务。

## 目录结构

```
super_event/
├── README.md                    ← 本文件（模块说明）
├── table_schemas/               ← 数据库表结构定义
│   ├── README.md                ← 表结构总览与命名规范
│   ├── event_info.md            ← 赛事主表 (super_event_info)
│   ├── event_registration.md    ← 赛事报名表 (super_event_registration)
│   ├── event_match.md           ← 比赛记录表 (super_event_match)
│   └── event_score.md           ← 积分表 (super_event_score)
├── sql_scripts/                 ← SQL 查询模板
│   ├── 赛事查询.sql             ← 日常查询 SQL（赛事列表、报名、比赛、积分）
│   └── 赛事管理.sql             ← 管理查询 SQL（状态流转、审核、对账）
├── bug_queries/                 ← Python 专项查询脚本
│   ├── query_赛事列表.py        ← 查询赛事列表、详情、积分排行
│   └── query_赛事报名.py        ← 查询报名记录、报名详情、报名汇总
└── docs/                        ← 业务文档（待补充）
```

## 数据库表清单

| 表名 | 说明 | 核心字段 |
|------|------|----------|
| `super_event_info` | 赛事主表 | event_no, event_name, event_type, status |
| `super_event_registration` | 赛事报名表 | registration_no, event_no, golfer_no, status, payment_status |
| `super_event_match` | 比赛记录表 | match_no, event_no, player1/2_golfer_no, status |
| `super_event_score` | 积分表 | event_no, golfer_no, total_score, wins, losses, rank |

## 状态码速查

### 赛事状态 (super_event_info.status)
```
0 = 未开始
1 = 报名中
2 = 进行中
3 = 已结束
4 = 已取消
```

### 赛事类型 (super_event_info.event_type)
```
0 = 未知
1 = 个人赛
2 = 团体赛
3 = 邀请赛
```

### 报名状态 (super_event_registration.status)
```
0 = 待审核
1 = 已确认
2 = 已拒绝
3 = 已取消
```

### 支付状态 (super_event_registration.payment_status)
```
0 = 未支付
1 = 已支付
2 = 已退款
```

### 比赛状态 (super_event_match.status)
```
0 = 未开始
1 = 进行中
2 = 已结束
3 = 已取消
```

## 工具使用指南

### Python 查询脚本

```bash
# 查询赛事列表
python bug_queries/query_赛事列表.py --store_no 732739
python bug_queries/query_赛事列表.py --event_no EVENT20260714001

# 查询赛事详情
python bug_queries/query_赛事列表.py --event_no EVENT20260714001 --type detail

# 查询报名列表
python bug_queries/query_赛事列表.py --event_no EVENT20260714001 --type registration

# 查询积分排行
python bug_queries/query_赛事列表.py --event_no EVENT20260714001 --type score

# 查询球友报名记录
python bug_queries/query_赛事报名.py --golfer_no GOLFER001

# 查询报名详情
python bug_queries/query_赛事报名.py --registration_no REG20260714001 --type detail

# 查询赛事报名汇总
python bug_queries/query_赛事报名.py --event_no EVENT20260714001 --type summary
```

### SQL 查询模板

1. 打开 `sql_scripts/` 下的 SQL 文件
2. 替换占位符（如 `YOUR_EVENT_NO`、`YOUR_STORE_NO`）
3. 在 DBeaver 中执行（**执行前确认语句没有写操作**）

## 与现有模块的关联

### 关联表

| 超级赛事表 | 关联的现有表 | 关联字段 |
|-----------|-------------|----------|
| `super_event_info` | `store_info` | store_no |
| `super_event_info` | `merchant_info` | merchant_no |
| `super_event_registration` | `store_golfer` | golfer_no |
| `super_event_registration` | `pay_order` | pay_order_id |
| `super_event_match` | `store_desk` | table_no |

### 数据流

```
赛事创建 → 报名 → 支付 (pay_order) → 审核 → 分组 → 比赛 → 积分统计
```

## 注意事项

1. **金额单位**：报名费用使用元（decimal），支付订单使用分（pay_order.price 需/100）
2. **关联支付**：赛事报名支付通过 `pay_order` 表，关联字段为 `pay_order_id`
3. **分表考虑**：如赛事数据量大，可考虑按 `event_no` 或时间分片
4. **状态流转**：赛事状态应遵循：未开始→报名中→进行中→已结束

## 待办事项

- [ ] 确认是否需要分表策略
- [ ] 补充赛事奖励表（如需要）
- [ ] 补充赛事轮次/对阵表（淘汰赛用）
- [ ] 补充赛事通知表（如需要）
- [ ] 补充业务文档到 `docs/` 目录
