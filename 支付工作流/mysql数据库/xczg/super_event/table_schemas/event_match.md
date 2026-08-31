# 赛事比赛记录表 - super_event_match

## 表结构

```sql
CREATE TABLE `super_event_match` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '主键 ID',
  `match_no` varchar(64) NOT NULL COMMENT '比赛编号',
  `event_no` varchar(64) NOT NULL COMMENT '赛事编号',
  `match_type` tinyint NOT NULL DEFAULT 1 COMMENT '比赛类型：1 小组赛 2 淘汰赛 3 决赛',
  `round_number` int DEFAULT 1 COMMENT '轮次编号',
  `group_name` varchar(100) DEFAULT NULL COMMENT '分组名称',
  `player1_registration_no` varchar(64) DEFAULT NULL COMMENT '选手 1 报名编号',
  `player1_golfer_no` varchar(64) DEFAULT NULL COMMENT '选手 1 球友编号',
  `player1_name` varchar(100) DEFAULT NULL COMMENT '选手 1 姓名',
  `player1_score` int DEFAULT 0 COMMENT '选手 1 得分',
  `player2_registration_no` varchar(64) DEFAULT NULL COMMENT '选手 2 报名编号',
  `player2_golfer_no` varchar(64) DEFAULT NULL COMMENT '选手 2 球友编号',
  `player2_name` varchar(100) DEFAULT NULL COMMENT '选手 2 姓名',
  `player2_score` int DEFAULT 0 COMMENT '选手 2 得分',
  `winner_registration_no` varchar(64) DEFAULT NULL COMMENT '获胜者报名编号',
  `winner_golfer_no` varchar(64) DEFAULT NULL COMMENT '获胜者球友编号',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '比赛状态：0 未开始 1 进行中 2 已结束 3 已取消',
  `scheduled_time` datetime DEFAULT NULL COMMENT '计划开始时间',
  `actual_start_time` datetime DEFAULT NULL COMMENT '实际开始时间',
  `actual_end_time` datetime DEFAULT NULL COMMENT '实际结束时间',
  `table_no` varchar(64) DEFAULT NULL COMMENT '比赛桌台编号',
  `referee` varchar(100) DEFAULT NULL COMMENT '裁判',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注',
  `store_no` varchar(64) DEFAULT NULL COMMENT '所属门店编号',
  `create_time` datetime DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `create_by` varchar(64) DEFAULT NULL COMMENT '创建人',
  `update_by` varchar(64) DEFAULT NULL COMMENT '更新人',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_match_no` (`match_no`),
  KEY `idx_event_no` (`event_no`),
  KEY `idx_player1_golfer_no` (`player1_golfer_no`),
  KEY `idx_player2_golfer_no` (`player2_golfer_no`),
  KEY `idx_status` (`status`),
  KEY `idx_store_no` (`store_no`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='超级赛事 - 比赛记录表';
```

## 字段说明

| 字段名 | 类型 | 可空 | 默认值 | 说明 |
|--------|------|------|--------|------|
| id | bigint | NO | 自增 | 主键 ID |
| match_no | varchar(64) | NO | - | 比赛编号（唯一） |
| event_no | varchar(64) | NO | - | 赛事编号 |
| match_type | tinyint | NO | 1 | 比赛类型 |
| round_number | int | YES | 1 | 轮次编号 |
| group_name | varchar(100) | YES | NULL | 分组名称 |
| player1_registration_no | varchar(64) | YES | NULL | 选手 1 报名编号 |
| player1_golfer_no | varchar(64) | YES | NULL | 选手 1 球友编号 |
| player1_name | varchar(100) | YES | NULL | 选手 1 姓名 |
| player1_score | int | YES | 0 | 选手 1 得分 |
| player2_registration_no | varchar(64) | YES | NULL | 选手 2 报名编号 |
| player2_golfer_no | varchar(64) | YES | NULL | 选手 2 球友编号 |
| player2_name | varchar(100) | YES | NULL | 选手 2 姓名 |
| player2_score | int | YES | 0 | 选手 2 得分 |
| winner_registration_no | varchar(64) | YES | NULL | 获胜者报名编号 |
| winner_golfer_no | varchar(64) | YES | NULL | 获胜者球友编号 |
| status | tinyint | NO | 0 | 比赛状态 |
| scheduled_time | datetime | YES | NULL | 计划开始时间 |
| actual_start_time | datetime | YES | NULL | 实际开始时间 |
| actual_end_time | datetime | YES | NULL | 实际结束时间 |
| table_no | varchar(64) | YES | NULL | 比赛桌台编号 |
| referee | varchar(100) | YES | NULL | 裁判 |
| remark | varchar(500) | YES | NULL | 备注 |
| store_no | varchar(64) | YES | NULL | 所属门店编号 |
| create_time | datetime | YES | CURRENT_TIMESTAMP | 创建时间 |
| update_time | datetime | YES | CURRENT_TIMESTAMP | 更新时间 |
| create_by | varchar(64) | YES | NULL | 创建人 |
| update_by | varchar(64) | YES | NULL | 更新人 |

## 状态码

### match_type
```
1 = 小组赛
2 = 淘汰赛
3 = 决赛
```

### status
```
0 = 未开始
1 = 进行中
2 = 已结束
3 = 已取消
```
