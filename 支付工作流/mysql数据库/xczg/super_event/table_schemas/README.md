# 超级赛事模块 - 数据库表结构

> 本目录存放超级赛事相关的所有数据库表结构定义。

## 表结构清单

| 文件名 | 表名 | 说明 |
|--------|------|------|
| `event_info.md` | `super_event_info` | 赛事主表 |
| `event_registration.md` | `super_event_registration` | 赛事报名表 |
| `event_match.md` | `super_event_match` | 赛事比赛记录表 |
| `event_score.md` | `super_event_score` | 赛事积分表 |

---

## 命名规范

- 表名统一使用 `super_event_` 前缀
- 字段名使用小写 + 下划线
- 主键统一使用 `id` (bigint, 自增)
- 时间字段：`create_time`, `update_time`
- 状态字段：`status` (tinyint)

---

## 通用字段

所有表都应包含以下字段：

```sql
id bigint NOT NULL AUTO_INCREMENT COMMENT '主键 ID',
create_time datetime DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
update_time datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
create_by varchar(64) DEFAULT NULL COMMENT '创建人',
update_by varchar(64) DEFAULT NULL COMMENT '更新人',
```

---

## 待确认事项

1. 超级赛事是否需要分表？（如数据量大，考虑按赛事 ID 或时间分片）
2. 是否需要与现有门店/球友表关联？
3. 赛事状态流转逻辑？
