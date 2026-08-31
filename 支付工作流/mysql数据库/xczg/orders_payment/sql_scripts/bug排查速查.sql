-- ═══════════════════════════════════════════════════════════════
-- xczg 数据库常用查询 — Bug 排查速查表
-- ⚠️ 所有语句均为只读 SELECT，禁止 INSERT/DELETE/UPDATE
-- ═══════════════════════════════════════════════════════════════

-- ─── 支付订单 ─────────────────────────────────────────────
-- 根据商户订单号查支付状态
SELECT id, merchant_order_id, status, price/100 AS price_yuan, channel_code, merchant_trans_no, create_time, update_time
FROM pay_order
WHERE merchant_order_id = 'YOUR_MERCHANT_ORDER_ID';

-- 根据支付状态查订单（10=支付成功）
SELECT id, merchant_order_id, status, price/100 AS price_yuan, channel_code, create_time
FROM pay_order
WHERE status = 10
ORDER BY create_time DESC
LIMIT 20;

-- 支付订单状态码对照：0=未支付  10=支付成功  20=已退款  30=支付关闭

-- ─── 退款 ─────────────────────────────────────────────
-- 根据原商户订单号查退款
SELECT id, merchant_order_id, refund_order_id, status, refund_price/100 AS refund_yuan, channel_code, create_time
FROM pay_refund
WHERE merchant_order_id = 'YOUR_MERCHANT_ORDER_ID';

-- 退款订单状态码对照：0=未退款  10=退款成功  20=退款失败  30=退款关闭

-- ─── 支付通知 ─────────────────────────────────────────────
-- 查某订单的支付通知记录（排查回调是否正常到达）
SELECT id, data_id, type, status, notify_times, next_notify_time, merchant_order_id, create_time, update_time
FROM pay_notify_task
WHERE data_id = YOUR_PAY_ORDER_ID_INT;

-- 通知状态码：0=等待通知  10=通知成功  20=通知失败  21=请求成功但结果失败  22=请求失败
-- 通知类型(type)：1=支付通知  2=退款通知

-- ─── 桌台订单 ─────────────────────────────────────────────
-- 查某门店的桌台订单（分表_0，如需全量请 UNION ALL _0/_1/_2）
SELECT id, order_no, store_no, desk_no, status, order_sum_money, actual_pay_money, create_time, end_time
FROM store_desk_orders_0
WHERE store_no = 'YOUR_STORE_NO'
ORDER BY create_time DESC
LIMIT 20;

-- 桌台订单状态码 (varchar): 0=进行中  1=待支付  3=已支付  4=部分退款  5=全部退款  7=暂停  8=已取消  9=支付中  10=已关闭

-- ─── 球友/会员 ─────────────────────────────────────────────
-- 根据手机号查球友
SELECT id, golfer_name, golfer_mobile, balance, recharge_principal, recharge_grant,
       balance_defeka, desk_fee_principal, desk_fee_grant, level_no, store_no, create_time
FROM store_golfer
WHERE golfer_mobile = 'YOUR_PHONE_NUMBER';

-- 查球友流水明细
SELECT id, golfer_no, flow_type, flow_price, end_amount, stored_amount, desk_amount,
       golfer_name, golfer_mobile, order_no, remark, create_time
FROM store_golfer_flow
WHERE golfer_no = 'YOUR_GOLFER_NO'
ORDER BY create_time DESC
LIMIT 20;

-- ─── 优惠券 ─────────────────────────────────────────────
-- 查某球友的优惠券
SELECT id, golfer_id, coupon_id, status, use_time, create_time
FROM marketing_coupon_golfer
WHERE golfer_id = YOUR_GOLFER_ID_INT;

-- ─── 团购核销 ─────────────────────────────────────────────
-- 查团购核销记录
SELECT id, golfer_id, group_buying_id, status, verify_time, create_time
FROM marketing_group_buying_record
WHERE golfer_id = YOUR_GOLFER_ID_INT;

-- ─── 日志排查 ─────────────────────────────────────────────
-- API访问日志（按时间范围查）
SELECT id, user_id, application_name, request_method, request_url, response_code, create_time
FROM infra_api_access_log
WHERE create_time BETWEEN '2026-07-01 00:00:00' AND '2026-07-01 23:59:59'
ORDER BY create_time DESC
LIMIT 50;

-- API异常日志
SELECT id, user_id, request_url, exception_name, exception_message, create_time
FROM infra_api_error_log
WHERE create_time BETWEEN '2026-07-01 00:00:00' AND '2026-07-01 23:59:59'
ORDER BY create_time DESC
LIMIT 50;

-- 操作日志
SELECT id, user_id, module, sub_module, action, operate_type, create_time
FROM system_operate_log
WHERE user_id = YOUR_USER_ID_INT
ORDER BY create_time DESC
LIMIT 20;

-- ─── 表结构速查 ─────────────────────────────────────────────
-- 查某表的字段结构
DESCRIBE pay_order;

-- 查某表的索引
SHOW INDEX FROM pay_order;

-- 查某表的创建语句
SHOW CREATE TABLE pay_order;
