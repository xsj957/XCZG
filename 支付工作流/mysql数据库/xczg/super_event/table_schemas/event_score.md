# 赛事积分表 - super_event_score

## 表结构

```sql
CREATE TABLE `super_event_score` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '主键 ID',
  `event_no` varchar(64) NOT NULL COMMENT '赛事编号',
  `golfer_no` varchar(64) NOT NULL COMMENT '球友编号',
  `golfer_name` varchar(100) DEFAULT NULL COMMENT '球友姓名',
  `registration_no` varchar(64) DEFAULT NULL COMMENT '报名编号',
  `total_matches` int DEFAULT 0 COMMENT '总比赛场次',
  `wins` int DEFAULT 0 COMMENT '胜场数',
  `losses` int DEFAULT 0 COMMENT '负场数',
  `draws` int DEFAULT 0 COMMENT '平局数',
  `total_score` int DEFAULT 0 COMMENT '总积分',
  `total_points` int DEFAULT 0 COMMENT '总得分',
  `total_lost_points` int DEFAULT 0 COMMENT '总失分',
  `point_difference` int DEFAULT 0 COMMENT '净胜分',
  `rank` int DEFAULT NULL COMMENT '当前排名',
  `group_name` varchar(100) DEFAULT NULL COMMENT '分组名称',
  `store_no` varchar(64) DEFAULT NULL COMMENT '所属门店编号',
  `create_time` datetime DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `create_by` varchar(64) DEFAULT NULL COMMENT '创建人',
  `update_by` varchar(64) DEFAULT NULL COMMENT '更新人',
  PRIMARY KEY (`id`),
  KEY `idx_event_no` (`event_no`),
  KEY `idx_golfer_no` (`golfer_no`),
  KEY `idx_registration_no` (`registration_no`),
  KEY `idx_rank` (`rank`),
  KEY `idx_store_no` (`store_no`),
  UNIQUE KEY `uk_event_golfer` (`event_no`, `golfer_no`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='超级赛事 - 积分表';
```

## 字段说明

| 字段名 | 类型 | 可空 | 默认值 | 说明 |
|--------|------|------|--------|------|
| id | bigint | NO | 自增 | 主键 ID |
| event_no | varchar(64) | NO | - | 赛事编号 |
| golfer_no | varchar(64) | NO | - | 球友编号 |
| golfer_name | varchar(100) | YES | NULL | 球友姓名 |
| registration_no | varchar(64) | YES | NULL | 报名编号 |
| total_matches | int | YES | 0 | 总比赛场次 |
| wins | int | YES | 0 | 胜场数 |
| losses | int | YES | 0 | 负场数 |
| draws | int | YES | 0 | 平局数 |
| total_score | int | YES | 0 | 总积分 |
| total_points | int | YES | 0 | 总得分 |
| total_lost_points | int | YES | 0 | 总失分 |
| point_difference | int | YES | 0 | 净胜分 |
| rank | int | YES | NULL | 当前排名 |
| group_name | varchar(100) | YES | NULL | 分组名称 |
| store_no | varchar(64) | YES | NULL | 所属门店编号 |
| create_time | datetime | YES | CURRENT_TIMESTAMP | 创建时间 |
| update_time | datetime | YES | CURRENT_TIMESTAMP | 更新时间 |
| create_by | varchar(64) | YES | NULL | 创建人 |
| update_by | varchar(64) | YES | NULL | 更新人 |

## 积分规则（示例）

```
胜一场：+3 分
平一场：+1 分
负一场：+0 分
```

> 注：具体积分规则可根据赛事配置调整
