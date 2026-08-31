-- ═══════════════════════════════════════════════════════════════
-- xczg 门店桌台订单专项查询
-- ⚠️ 所有语句均为只读 SELECT，禁止 INSERT/DELETE/UPDATE
-- ═══════════════════════════════════════════════════════════════

-- ─── 1. 各门店订单量统计 ──────────────────────
SELECT store_no, COUNT(*) AS order_cnt, SUM(order_sum_money) AS total_money, SUM(actual_pay_money) AS actual_money
FROM store_desk_orders_0
GROUP BY store_no
ORDER BY order_cnt DESC;

-- ─── 2. 各门店桌台状态 ──────────────────────
SELECT store_no, desk_status, COUNT(*) AS cnt
FROM store_desk
GROUP BY store_no, desk_status
ORDER BY store_no, cnt DESC;

-- ─── 3. 查指定门店订单明细 ──────────────────────
SELECT id, order_no, store_no, desk_no, status, order_sum_money, actual_pay_money, create_time, end_time
FROM store_desk_orders_0
WHERE store_no = 'YOUR_STORE_NO'
ORDER BY create_time DESC
LIMIT 30;

-- ─── 4. 订单费用明细 ──────────────────────
-- store_desk_orders_fee 计费类型通过 open_desk_type 体现，金额字段为 fee_price/100
SELECT id, order_no, fee_price/100 AS fee_yuan, fee_time, share_price, discount_price, refund_price,
       open_desk_type, begin_time, end_time, desk_no, create_time
FROM store_desk_orders_fee_0
WHERE order_no = 'YOUR_ORDER_NO'
UNION ALL
SELECT id, order_no, fee_price/100 AS fee_yuan, fee_time, share_price, discount_price, refund_price,
       open_desk_type, begin_time, end_time, desk_no, create_time
FROM store_desk_orders_fee_1
WHERE order_no = 'YOUR_ORDER_NO'
UNION ALL
SELECT id, order_no, fee_price/100 AS fee_yuan, fee_time, share_price, discount_price, refund_price,
       open_desk_type, begin_time, end_time, desk_no, create_time
FROM store_desk_orders_fee_2
WHERE order_no = 'YOUR_ORDER_NO';

-- ─── 5. 订单支付明细 ──────────────────────
-- 门店桌台订单的支付记录（分表 _0/_1/_2，数据主要存放在 _0）
SELECT id, order_no, payment_price, pay_type, payment_status, pay_order_id, pay_time, sub_no, refund_price, create_time
FROM store_desk_orders_payment_0
WHERE order_no = 'YOUR_ORDER_NO'
UNION ALL
SELECT id, order_no, payment_price, pay_type, payment_status, pay_order_id, pay_time, sub_no, refund_price, create_time
FROM store_desk_orders_payment_1
WHERE order_no = 'YOUR_ORDER_NO'
UNION ALL
SELECT id, order_no, payment_price, pay_type, payment_status, pay_order_id, pay_time, sub_no, refund_price, create_time
FROM store_desk_orders_payment_2
WHERE order_no = 'YOUR_ORDER_NO';

-- ─── 6. 订单商品明细 ──────────────────────
SELECT id, order_no, product_name, product_num, unit_price, product_price, refund_num, discount_price, sub_no, create_time
FROM store_desk_orders_product_0
WHERE order_no = 'YOUR_ORDER_NO'
UNION ALL
SELECT id, order_no, product_name, product_num, unit_price, product_price, refund_num, discount_price, sub_no, create_time
FROM store_desk_orders_product_1
WHERE order_no = 'YOUR_ORDER_NO'
UNION ALL
SELECT id, order_no, product_name, product_num, unit_price, product_price, refund_num, discount_price, sub_no, create_time
FROM store_desk_orders_product_2
WHERE order_no = 'YOUR_ORDER_NO';

-- ─── 7. 订单球友记录 ──────────────────────
SELECT id, order_no, golfer_name, create_time
FROM store_desk_orders_golfer_0
WHERE order_no = 'YOUR_ORDER_NO';

-- ─── 8. 桌台开台/结账状态排查 ──────────────────────
-- 查是否有未结账的桌台（status 为字符串类型）
SELECT sdo.id, sdo.order_no, sdo.store_no, sdo.desk_no, sdo.status, sdo.order_sum_money, sdo.create_time
FROM store_desk_orders_0 sdo
WHERE sdo.status NOT IN ('3', '4', '5')  -- 排除已支付/退款，剩余为待支付/已取消/已关闭等
ORDER BY sdo.create_time DESC
LIMIT 30;

-- ─── 状态码对照表 ──────────────────────
-- store_desk.desk_status (varchar):
--   1=暂停计时  2=开启  3=关闭  4=不可用  5=预约
-- store_desk_orders.status (varchar):
--   0=进行中  1=待支付  3=已支付  4=部分退款  5=全部退款
--   7=暂停  8=已取消  9=支付中  10=已关闭
--   其他(2/6)含义待代码确认
-- store_desk_orders_payment.payment_status:
--   wait=待支付  success=已支付  time=计时/未结  part=部分  refund=已退款
-- store_desk_orders_fee.open_desk_type:
--   1=计时开台  2=定时开台  3=练球开台  4=美团开台  5=抖音开台
-- ⚠️ 分表需查询 _0/_1/_2 三个后缀，以上示例已 UNION 全部三个分表
