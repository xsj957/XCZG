# 赛事报名表 - super_event_registration

## 表结构

```sql
CREATE TABLE `super_event_registration` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '主键 ID',
  `registration_no` varchar(64) NOT NULL COMMENT '报名编号',
  `event_no` varchar(64) NOT NULL COMMENT '赛事编号',
  `golfer_no` varchar(64) NOT NULL COMMENT '球友编号',
  `golfer_name` varchar(100) DEFAULT NULL COMMENT '球友姓名',
  `golfer_mobile` varchar(100) DEFAULT NULL COMMENT '球友手机号',
  `store_no` varchar(64) DEFAULT NULL COMMENT '所属门店编号',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '报名状态：0 待审核 1 已确认 2 已拒绝 3 已取消',
  `payment_status` tinyint NOT NULL DEFAULT 0 COMMENT '支付状态：0 未支付 1 已支付 2 已退款',
  `payment_price` decimal(10,2) DEFAULT 0.00 COMMENT '支付金额 (元)',
  `pay_order_id` bigint DEFAULT NULL COMMENT '关联支付订单 ID (pay_order.id)',
  `team_no` varchar(64) DEFAULT NULL COMMENT '团队编号（团体赛用）',
  `team_name` varchar(255) DEFAULT NULL COMMENT '团队名称',
  `seed_number` int DEFAULT NULL COMMENT '种子编号/排位',
  `group_name` varchar(100) DEFAULT NULL COMMENT '分组名称',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注',
  `create_time` datetime DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `create_by` varchar(64) DEFAULT NULL COMMENT '创建人',
  `update_by` varchar(64) DEFAULT NULL COMMENT '更新人',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_registration_no` (`registration_no`),
  KEY `idx_event_no` (`event_no`),
  KEY `idx_golfer_no` (`golfer_no`),
  KEY `idx_store_no` (`store_no`),
  KEY `idx_status` (`status`),
  KEY `idx_payment_status` (`payment_status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='超级赛事 - 赛事报名表';
```

## 字段说明

| 字段名 | 类型 | 可空 | 默认值 | 说明 |
|--------|------|------|--------|------|
| id | bigint | NO | 自增 | 主键 ID |
| registration_no | varchar(64) | NO | - | 报名编号（唯一） |
| event_no | varchar(64) | NO | - | 赛事编号 |
| golfer_no | varchar(64) | NO | - | 球友编号 |
| golfer_name | varchar(100) | YES | NULL | 球友姓名 |
| golfer_mobile | varchar(100) | YES | NULL | 球友手机号 |
| store_no | varchar(64) | YES | NULL | 所属门店编号 |
| status | tinyint | NO | 0 | 报名状态 |
| payment_status | tinyint | NO | 0 | 支付状态 |
| payment_price | decimal(10,2) | YES | 0.00 | 支付金额 (元) |
| pay_order_id | bigint | YES | NULL | 关联支付订单 ID |
| team_no | varchar(64) | YES | NULL | 团队编号 |
| team_name | varchar(255) | YES | NULL | 团队名称 |
| seed_number | int | YES | NULL | 种子编号/排位 |
| group_name | varchar(100) | YES | NULL | 分组名称 |
| remark | varchar(500) | YES | NULL | 备注 |
| create_time | datetime | YES | CURRENT_TIMESTAMP | 创建时间 |
| update_time | datetime | YES | CURRENT_TIMESTAMP | 更新时间 |
| create_by | varchar(64) | YES | NULL | 创建人 |
| update_by | varchar(64) | YES | NULL | 更新人 |

## 状态码

### status (报名状态)
```
0 = 待审核
1 = 已确认
2 = 已拒绝
3 = 已取消
```

### payment_status (支付状态)
```
0 = 未支付
1 = 已支付
2 = 已退款
```
