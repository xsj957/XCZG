-- ═══════════════════════════════════════════════════════════════
-- xczg 支付链路专项查询 — 拉卡拉支付/退款/对账排查
-- ⚠️ 所有语句均为只读 SELECT，禁止 INSERT/DELETE/UPDATE
-- ═══════════════════════════════════════════════════════════════

-- ─── 1. 完整支付链路追踪（按商户订单号） ──────────────────────
-- 从 pay_order → pay_order_extension → pay_notify_task 全链路
SELECT
    po.id, po.merchant_order_id, po.status, po.price/100 AS price_yuan, po.channel_code,
    po.merchant_trans_no, po.create_time, po.update_time,
    poe.id AS ext_id, poe.channel_notify_data,
    pnt.id AS notify_id, pnt.data_id, pnt.type, pnt.status AS notify_status, pnt.notify_times
FROM pay_order po
LEFT JOIN pay_order_extension poe ON po.id = poe.order_id
LEFT JOIN pay_notify_task pnt ON po.id = pnt.data_id AND pnt.type = 1
WHERE po.merchant_order_id = 'YOUR_MERCHANT_ORDER_ID';

-- ─── 2. 支付状态分布（每日统计） ──────────────────────
SELECT
    DATE(create_time) AS date,
    status,
    COUNT(*) AS cnt,
    SUM(price)/100 AS total_yuan
FROM pay_order
WHERE create_time >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
GROUP BY DATE(create_time), status
ORDER BY date DESC, status;

-- ─── 3. 支付渠道统计 ──────────────────────
SELECT
    channel_code,
    COUNT(*) AS cnt,
    SUM(price)/100 AS total_yuan,
    SUM(CASE WHEN status = 10 THEN 1 ELSE 0 END) AS success_cnt,
    SUM(CASE WHEN status = 10 THEN price ELSE 0 END)/100 AS success_yuan
FROM pay_order
WHERE create_time >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
GROUP BY channel_code;

-- ─── 4. 退款全链路追踪 ──────────────────────
SELECT
    pr.id, pr.merchant_order_id, pr.refund_order_id, pr.status, pr.refund_price/100 AS refund_yuan,
    pr.channel_code, pr.create_time, pr.update_time,
    pnt.id AS notify_id, pnt.data_id, pnt.type, pnt.status AS notify_status, pnt.notify_times
FROM pay_refund pr
LEFT JOIN pay_notify_task pnt ON pr.id = pnt.data_id AND pnt.type = 2
WHERE pr.merchant_order_id = 'YOUR_MERCHANT_ORDER_ID';

-- ─── 5. 通知失败排查 ──────────────────────
-- 查所有通知未成功的任务（status != 10 即非通知成功）
SELECT id, data_id, type, status, notify_times, next_notify_time, merchant_order_id, create_time, update_time
FROM pay_notify_task
WHERE status != 10
ORDER BY next_notify_time ASC
LIMIT 30;

-- ─── 6. 支付订单与门店订单关联查 ──────────────────────
-- 门店侧订单 → 支付侧订单（通过 merchant_order_id 关联）
SELECT
    sdo.id AS desk_order_id, sdo.store_no, sdo.desk_no, sdo.status, sdo.order_sum_money/100 AS order_yuan,
    po.id AS pay_id, po.merchant_order_id, po.status AS pay_status, po.price/100 AS pay_yuan
FROM store_desk_orders_0 sdo
LEFT JOIN pay_order po ON po.merchant_order_id = sdo.order_no
WHERE sdo.store_no = 'YOUR_STORE_NO'
ORDER BY sdo.create_time DESC
LIMIT 20;

-- ─── 7. 对账 — 系统订单 vs 支付记录 ──────────────────────
-- store_payment 一次支付一条记录；通过 order_no 关联 pay_order.merchant_order_id
SELECT
    sp.id AS store_pay_id, sp.order_no, sp.payment_price, sp.fee_info, sp.product_info, sp.serve_info, sp.create_time,
    po.id AS pay_order_id, po.status AS pay_status, po.price/100 AS pay_yuan, po.channel_code
FROM store_payment sp
LEFT JOIN pay_order po ON po.merchant_order_id = sp.order_no
WHERE sp.store_no = 'YOUR_STORE_NO'
ORDER BY sp.create_time DESC
LIMIT 20;

-- ─── 8. 状态码对照表 ──────────────────────
-- pay_order.status:         0=未支付  10=支付成功  20=已退款  30=支付关闭
-- pay_refund.status:        0=未退款  10=退款成功  20=退款失败  30=退款关闭
-- pay_notify_task.status:   0=等待通知  10=通知成功  20=通知失败  21=请求成功但结果失败  22=请求失败
-- pay_notify_task.type:     1=支付通知  2=退款通知
-- store_desk_orders.status: 0=进行中  1=待支付  3=已支付  4=部分退款  5=全部退款
--                           7=暂停  8=已取消  9=支付中  10=已关闭  (varchar类型)
--                           其他观察值(2/6)含义待代码确认
-- store_desk_orders_payment.payment_status: wait=待支付  success=已支付  time=计时/未结  part=部分  refund=已退款
