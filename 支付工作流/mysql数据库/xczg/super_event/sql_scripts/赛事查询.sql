-- ═══════════════════════════════════════════════════════════════
-- 超级赛事 - 赛事查询 SQL 模板
-- 注意：请替换占位符（如 YOUR_EVENT_NO）后再执行
-- ═══════════════════════════════════════════════════════════════

-- 1. 查询赛事列表（按状态筛选）
SELECT id, event_no, event_name, event_type, status,
       store_no, start_time, end_time,
       max_participants, current_participants,
       entry_fee, prize_pool
FROM `super_event_info`
WHERE status = 1  -- 1=报名中，根据需求修改
  AND store_no = 'YOUR_STORE_NO'  -- 可选：按门店筛选
ORDER BY create_time DESC
LIMIT 50;

-- 2. 查询赛事详情
SELECT * FROM `super_event_info`
WHERE event_no = 'YOUR_EVENT_NO';

-- 3. 查询赛事报名列表
SELECT r.id, r.registration_no, r.event_no,
       r.golfer_no, r.golfer_name, r.golfer_mobile,
       r.status, r.payment_status, r.payment_price,
       r.team_no, r.team_name, r.seed_number, r.group_name
FROM `super_event_registration` r
WHERE r.event_no = 'YOUR_EVENT_NO'
ORDER BY r.create_time ASC;

-- 4. 查询某球友的报名记录
SELECT r.*, e.event_name, e.status AS event_status
FROM `super_event_registration` r
LEFT JOIN `super_event_info` e ON r.event_no = e.event_no
WHERE r.golfer_no = 'YOUR_GOLFER_NO'
ORDER BY r.create_time DESC;

-- 5. 查询比赛记录
SELECT m.*,
       p1.golfer_name AS player1_name,
       p2.golfer_name AS player2_name
FROM `super_event_match` m
LEFT JOIN `super_event_registration` r1 ON m.player1_registration_no = r1.registration_no
LEFT JOIN `super_event_registration` r2 ON m.player2_registration_no = r2.registration_no
LEFT JOIN `store_golfer` p1 ON m.player1_golfer_no = p1.golfer_no
LEFT JOIN `store_golfer` p2 ON m.player2_golfer_no = p2.golfer_no
WHERE m.event_no = 'YOUR_EVENT_NO'
ORDER BY m.round_number ASC, m.group_name, m.scheduled_time;

-- 6. 查询积分排行榜
SELECT s.*,
       r.golfer_name,
       r.team_name
FROM `super_event_score` s
LEFT JOIN `super_event_registration` r ON s.registration_no = r.registration_no
WHERE s.event_no = 'YOUR_EVENT_NO'
ORDER BY s.total_score DESC, s.point_difference DESC, s.total_points DESC
LIMIT 100;

-- 7. 查询赛事统计数据
SELECT
  e.event_no,
  e.event_name,
  e.status,
  COUNT(DISTINCT r.id) AS registration_count,
  SUM(CASE WHEN r.payment_status = 1 THEN 1 ELSE 0 END) AS paid_count,
  SUM(CASE WHEN r.status = 1 THEN 1 ELSE 0 END) AS confirmed_count,
  COUNT(DISTINCT m.id) AS match_count,
  SUM(CASE WHEN m.status = 2 THEN 1 ELSE 0 END) AS completed_match_count
FROM `super_event_info` e
LEFT JOIN `super_event_registration` r ON e.event_no = r.event_no
LEFT JOIN `super_event_match` m ON e.event_no = m.event_no
WHERE e.store_no = 'YOUR_STORE_NO'
GROUP BY e.id, e.event_no, e.event_name, e.status
ORDER BY e.create_time DESC;

-- 8. 查询某球友的赛事积分明细
SELECT s.*, e.event_name
FROM `super_event_score` s
LEFT JOIN `super_event_info` e ON s.event_no = e.event_no
WHERE s.golfer_no = 'YOUR_GOLFER_NO'
ORDER BY s.total_score DESC;

-- 9. 查询比赛结果详情
SELECT
  m.match_no,
  m.match_type,
  m.round_number,
  m.group_name,
  m.player1_name,
  m.player1_score,
  m.player2_name,
  m.player2_score,
  CASE
    WHEN m.winner_golfer_no = m.player1_golfer_no THEN '选手 1 胜'
    WHEN m.winner_golfer_no = m.player2_golfer_no THEN '选手 2 胜'
    WHEN m.status = 2 THEN '平局'
    ELSE '未结束'
  END AS match_result,
  m.status,
  m.scheduled_time,
  m.actual_start_time,
  m.actual_end_time
FROM `super_event_match` m
WHERE m.event_no = 'YOUR_EVENT_NO'
  AND m.status = 2  -- 已结束
ORDER BY m.round_number ASC, m.match_type DESC;

-- 10. 查询赛事收入统计
SELECT
  e.event_no,
  e.event_name,
  COUNT(DISTINCT r.id) AS total_registrations,
  SUM(CASE WHEN r.payment_status = 1 THEN r.payment_price ELSE 0 END) AS total_revenue
FROM `super_event_info` e
LEFT JOIN `super_event_registration` r ON e.event_no = r.event_no
WHERE e.store_no = 'YOUR_STORE_NO'
  AND e.status IN (1, 2, 3)  -- 报名中/进行中/已结束
GROUP BY e.id, e.event_no, e.event_name
ORDER BY total_revenue DESC;
