# 赛事主表 - super_event_info

## 表结构

```sql
CREATE TABLE `super_event_info` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '主键 ID',
  `event_no` varchar(64) NOT NULL COMMENT '赛事编号',
  `event_name` varchar(255) NOT NULL COMMENT '赛事名称',
  `event_type` tinyint NOT NULL DEFAULT 0 COMMENT '赛事类型：0 未知 1 个人赛 2 团体赛 3 邀请赛',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '赛事状态：0 未开始 1 报名中 2 进行中 3 已结束 4 已取消',
  `store_no` varchar(64) DEFAULT NULL COMMENT '所属门店编号',
  `merchant_no` varchar(64) DEFAULT NULL COMMENT '所属商户编号',
  `start_time` datetime DEFAULT NULL COMMENT '赛事开始时间',
  `end_time` datetime DEFAULT NULL COMMENT '赛事结束时间',
  `registration_start` datetime DEFAULT NULL COMMENT '报名开始时间',
  `registration_end` datetime DEFAULT NULL COMMENT '报名结束时间',
  `max_participants` int DEFAULT 0 COMMENT '最大参赛人数',
  `current_participants` int DEFAULT 0 COMMENT '当前参赛人数',
  `entry_fee` decimal(10,2) DEFAULT 0.00 COMMENT '报名费用 (元)',
  `prize_pool` decimal(10,2) DEFAULT 0.00 COMMENT '奖金池 (元)',
  `description` text COMMENT '赛事描述',
  `rules` text COMMENT '赛事规则',
  `contact_person` varchar(100) DEFAULT NULL COMMENT '联系人',
  `contact_phone` varchar(50) DEFAULT NULL COMMENT '联系电话',
  `cover_image` varchar(500) DEFAULT NULL COMMENT '封面图片 URL',
  `create_time` datetime DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `create_by` varchar(64) DEFAULT NULL COMMENT '创建人',
  `update_by` varchar(64) DEFAULT NULL COMMENT '更新人',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_event_no` (`event_no`),
  KEY `idx_store_no` (`store_no`),
  KEY `idx_merchant_no` (`merchant_no`),
  KEY `idx_status` (`status`),
  KEY `idx_start_time` (`start_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='超级赛事 - 赛事主表';
```

## 字段说明

| 字段名 | 类型 | 可空 | 默认值 | 说明 |
|--------|------|------|--------|------|
| id | bigint | NO | 自增 | 主键 ID |
| event_no | varchar(64) | NO | - | 赛事编号（唯一） |
| event_name | varchar(255) | NO | - | 赛事名称 |
| event_type | tinyint | NO | 0 | 赛事类型 |
| status | tinyint | NO | 0 | 赛事状态 |
| store_no | varchar(64) | YES | NULL | 所属门店编号 |
| merchant_no | varchar(64) | YES | NULL | 所属商户编号 |
| start_time | datetime | YES | NULL | 赛事开始时间 |
| end_time | datetime | YES | NULL | 赛事结束时间 |
| registration_start | datetime | YES | NULL | 报名开始时间 |
| registration_end | datetime | YES | NULL | 报名结束时间 |
| max_participants | int | YES | 0 | 最大参赛人数 |
| current_participants | int | YES | 0 | 当前参赛人数 |
| entry_fee | decimal(10,2) | YES | 0.00 | 报名费用 (元) |
| prize_pool | decimal(10,2) | YES | 0.00 | 奖金池 (元) |
| description | text | YES | NULL | 赛事描述 |
| rules | text | YES | NULL | 赛事规则 |
| contact_person | varchar(100) | YES | NULL | 联系人 |
| contact_phone | varchar(50) | YES | NULL | 联系电话 |
| cover_image | varchar(500) | YES | NULL | 封面图片 URL |
| create_time | datetime | YES | CURRENT_TIMESTAMP | 创建时间 |
| update_time | datetime | YES | CURRENT_TIMESTAMP | 更新时间 |
| create_by | varchar(64) | YES | NULL | 创建人 |
| update_by | varchar(64) | YES | NULL | 更新人 |

## 状态码

### event_type
```
0 = 未知
1 = 个人赛
2 = 团体赛
3 = 邀请赛
```

### status
```
0 = 未开始
1 = 报名中
2 = 进行中
3 = 已结束
4 = 已取消
```
