-- ═══════════════════════════════════════════════════════════════
-- 超级赛事 - 赛事管理 SQL 模板（只读）
-- 用于赛事状态流转、报名审核等场景的查询验证
-- ═══════════════════════════════════════════════════════════════

-- 1. 检查赛事状态流转是否合规
-- 未开始 → 报名中 → 进行中 → 已结束
SELECT event_no, event_name, status,
  CASE status
    WHEN 0 THEN '未开始'
    WHEN 1 THEN '报名中'
    WHEN 2 THEN '进行中'
    WHEN 3 THEN '已结束'
    WHEN 4 THEN '已取消'
  END AS status_name,
  registration_start,
  registration_end,
  start_time,
  end_time
FROM `super_event_info`
WHERE store_no = 'YOUR_STORE_NO'
ORDER BY create_time DESC
LIMIT 50;

-- 2. 查询报名待审核列表
SELECT r.registration_no, r.event_no, e.event_name,
       r.golfer_no, r.golfer_name, r.golfer_mobile,
       r.payment_status, r.payment_price,
       r.create_time
FROM `super_event_registration` r
LEFT JOIN `super_event_info` e ON r.event_no = e.event_no
WHERE r.status = 0  -- 待审核
  AND e.store_no = 'YOUR_STORE_NO'
ORDER BY r.create_time ASC
LIMIT 100;

-- 3. 查询已确认报名但未支付的记录
SELECT r.registration_no, r.event_no, e.event_name,
       r.golfer_no, r.golfer_name,
       r.payment_status, r.payment_price,
       r.create_time
FROM `super_event_registration` r
LEFT JOIN `super_event_info` e ON r.event_no = e.event_no
WHERE r.status = 1  -- 已确认
  AND r.payment_status = 0  -- 未支付
  AND e.store_no = 'YOUR_STORE_NO'
ORDER BY r.create_time ASC;

-- 4. 查询比赛安排（某天的比赛）
SELECT m.match_no, m.event_no, e.event_name,
       m.match_type, m.round_number, m.group_name,
       m.player1_name, m.player2_name,
       m.scheduled_time, m.table_no, m.referee,
       CASE m.status
         WHEN 0 THEN '未开始'
         WHEN 1 THEN '进行中'
         WHEN 2 THEN '已结束'
         WHEN 3 THEN '已取消'
       END AS status_name
FROM `super_event_match` m
LEFT JOIN `super_event_info` e ON m.event_no = e.event_no
WHERE m.scheduled_time >= '2026-07-14 00:00:00'
  AND m.scheduled_time < '2026-07-15 00:00:00'
  AND m.store_no = 'YOUR_STORE_NO'
ORDER BY m.scheduled_time ASC;

-- 5. 查询积分异常数据（胜场 + 负场 + 平局 != 总场次）
SELECT s.*, r.golfer_name
FROM `super_event_score` s
LEFT JOIN `super_event_registration` r ON s.registration_no = r.registration_no
WHERE s.wins + s.losses + s.draws != s.total_matches
  AND s.event_no = 'YOUR_EVENT_NO';

-- 6. 查询赛事关联的支付订单
SELECT r.registration_no, r.event_no, e.event_name,
       r.golfer_no, r.golfer_name,
       r.pay_order_id, r.payment_price, r.payment_status,
       p.status AS pay_order_status,
       CASE p.status
         WHEN 0 THEN '未支付'
         WHEN 10 THEN '支付成功'
         WHEN 20 THEN '已退款'
         WHEN 30 THEN '支付关闭'
       END AS pay_status_name
FROM `super_event_registration` r
LEFT JOIN `super_event_info` e ON r.event_no = e.event_no
LEFT JOIN `pay_order` p ON r.pay_order_id = p.id
WHERE r.event_no = 'YOUR_EVENT_NO'
  AND r.pay_order_id IS NOT NULL
ORDER BY r.create_time ASC;

-- 7. 查询赛事与现有订单的关联（如有）
-- 检查是否有通过桌台订单支付的赛事报名费
SELECT o.order_no, o.order_sum_money, o.actual_pay_money,
       o.status, o.create_time,
       p.payment_price, p.payment_method
FROM `store_desk_orders_0` o
LEFT JOIN `store_desk_orders_payment_0` p ON o.order_no = p.order_no
WHERE o.note LIKE '%赛事%'  -- 假设备注中包含赛事相关信息
  AND o.store_no = 'YOUR_STORE_NO'
ORDER BY o.create_time DESC
LIMIT 50;

-- 8. 查询赛事参与者与球友表的关联
SELECT r.registration_no, r.event_no,
       r.golfer_no, r.golfer_name, r.golfer_mobile,
       g.golfer_name AS golfer_table_name,
       g.golfer_mobile AS golfer_table_mobile,
       g.balance,
       g.store_no AS golfer_store_no
FROM `super_event_registration` r
LEFT JOIN `store_golfer` g ON r.golfer_no = g.golfer_no
WHERE r.event_no = 'YOUR_EVENT_NO'
ORDER BY r.create_time ASC;
