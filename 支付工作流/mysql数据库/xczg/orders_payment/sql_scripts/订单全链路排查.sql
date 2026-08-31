-- ═══════════════════════════════════════════════════════════════
-- xczg 订单全链路排查 SQL — 输入订单号后逐个执行
-- 注意：桌台订单需要查 _0/_1/_2 三个分表，其中 _0 是主表
-- ═══════════════════════════════════════════════════════════════

-- 1. 查桌台主订单（替换 YOUR_ORDER_NO）
SELECT id, order_no, src_order_no, parent_no, status,
       desk_name, desk_no, golfer_no, order_sum_money,
       actual_pay_money, receive_pay_money, no_pay_money, refund_money,
       pay_time, create_time, update_time
FROM `store_desk_orders_0`
WHERE order_no = 'YOUR_ORDER_NO' OR src_order_no = 'YOUR_ORDER_NO' OR parent_no = 'YOUR_ORDER_NO'
UNION ALL
SELECT id, order_no, src_order_no, parent_no, status,
       desk_name, desk_no, golfer_no, order_sum_money,
       actual_pay_money, receive_pay_money, no_pay_money, refund_money,
       pay_time, create_time, update_time
FROM `store_desk_orders_1`
WHERE order_no = 'YOUR_ORDER_NO' OR src_order_no = 'YOUR_ORDER_NO' OR parent_no = 'YOUR_ORDER_NO'
UNION ALL
SELECT id, order_no, src_order_no, parent_no, status,
       desk_name, desk_no, golfer_no, order_sum_money,
       actual_pay_money, receive_pay_money, no_pay_money, refund_money,
       pay_time, create_time, update_time
FROM `store_desk_orders_2`
WHERE order_no = 'YOUR_ORDER_NO' OR src_order_no = 'YOUR_ORDER_NO' OR parent_no = 'YOUR_ORDER_NO';

-- 2. 查商品子订单
SELECT * FROM `store_desk_orders_product_0` WHERE order_no = 'YOUR_ORDER_NO'
UNION ALL
SELECT * FROM `store_desk_orders_product_1` WHERE order_no = 'YOUR_ORDER_NO'
UNION ALL
SELECT * FROM `store_desk_orders_product_2` WHERE order_no = 'YOUR_ORDER_NO';

-- 3. 查服务子订单
SELECT * FROM `store_desk_orders_serve_0` WHERE order_no = 'YOUR_ORDER_NO'
UNION ALL
SELECT * FROM `store_desk_orders_serve_1` WHERE order_no = 'YOUR_ORDER_NO'
UNION ALL
SELECT * FROM `store_desk_orders_serve_2` WHERE order_no = 'YOUR_ORDER_NO';

-- 4. 查费用明细
SELECT * FROM `store_desk_orders_fee_0` WHERE order_no = 'YOUR_ORDER_NO'
UNION ALL
SELECT * FROM `store_desk_orders_fee_1` WHERE order_no = 'YOUR_ORDER_NO'
UNION ALL
SELECT * FROM `store_desk_orders_fee_2` WHERE order_no = 'YOUR_ORDER_NO';

-- 5. 查订单支付明细
SELECT * FROM `store_desk_orders_payment_0` WHERE order_no = 'YOUR_ORDER_NO'
UNION ALL
SELECT * FROM `store_desk_orders_payment_1` WHERE order_no = 'YOUR_ORDER_NO'
UNION ALL
SELECT * FROM `store_desk_orders_payment_2` WHERE order_no = 'YOUR_ORDER_NO';

-- 6. 查球友记录
SELECT * FROM `store_desk_orders_golfer_0` WHERE order_no = 'YOUR_ORDER_NO'
UNION ALL
SELECT * FROM `store_desk_orders_golfer_1` WHERE order_no = 'YOUR_ORDER_NO'
UNION ALL
SELECT * FROM `store_desk_orders_golfer_2` WHERE order_no = 'YOUR_ORDER_NO';

-- 7. 查桌台记录
SELECT * FROM `store_desk_orders_desk_0` WHERE order_no = 'YOUR_ORDER_NO'
UNION ALL
SELECT * FROM `store_desk_orders_desk_1` WHERE order_no = 'YOUR_ORDER_NO'
UNION ALL
SELECT * FROM `store_desk_orders_desk_2` WHERE order_no = 'YOUR_ORDER_NO';

-- 8. 查优惠券记录
SELECT * FROM `store_desk_orders_coupon_0` WHERE order_no = 'YOUR_ORDER_NO'
UNION ALL
SELECT * FROM `store_desk_orders_coupon_1` WHERE order_no = 'YOUR_ORDER_NO'
UNION ALL
SELECT * FROM `store_desk_orders_coupon_2` WHERE order_no = 'YOUR_ORDER_NO';

-- 9. 查储值订单（如果是 CZ 开头）
SELECT * FROM `marketing_stored_orders` WHERE order_no = 'YOUR_ORDER_NO';
SELECT * FROM `marketing_stored_orders_payment` WHERE order_no = 'YOUR_ORDER_NO';

-- 10. 查订单关系（转台/并台）
SELECT * FROM `store_desk_orders_relation` WHERE parent_no = 'YOUR_ORDER_NO' OR order_no = 'YOUR_ORDER_NO';

-- 11. 查支付订单（如果是 ZT 订单，merchant_order_id 通常带 -1 后缀）
SELECT * FROM `pay_order` WHERE merchant_order_id = 'YOUR_ORDER_NO' OR merchant_order_id LIKE CONCAT('YOUR_ORDER_NO', '-%');
SELECT * FROM `pay_refund` WHERE merchant_order_id = 'YOUR_ORDER_NO' OR merchant_order_id LIKE CONCAT('YOUR_ORDER_NO', '-%');
SELECT * FROM `pay_order_extension` WHERE no IN (SELECT no FROM pay_order WHERE merchant_order_id = 'YOUR_ORDER_NO');

-- 12. 支付通知任务
SELECT * FROM `pay_notify_task`
WHERE merchant_order_id = 'YOUR_ORDER_NO'
   OR merchant_order_id LIKE CONCAT('YOUR_ORDER_NO', '-%');
