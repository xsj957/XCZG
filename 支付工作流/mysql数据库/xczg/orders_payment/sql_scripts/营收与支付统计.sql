-- ═══════════════════════════════════════════════════════════════
-- xczg 营收与支付统计 — 商户后台「运营分析」+「财务对账」用
-- ⚠️ 所有语句均为只读 SELECT，禁止 INSERT/DELETE/UPDATE
-- 数据源: store_statistics_* 统计表（已由后端定时汇总，无需全表扫描）
-- ═══════════════════════════════════════════════════════════════

-- ─── 1. 单日期营收总览（按收入类型） ──────────────────────
-- 对应 UI: 运营分析 → 收入分布
SELECT
    type,
    CASE type
        WHEN 1 THEN '台费'
        WHEN 2 THEN '商品'
        WHEN 3 THEN '服务'
        WHEN 4 THEN '储值'
        WHEN 5 THEN '其他'
        ELSE CONCAT('类型', type)
    END AS type_name,
    SUM(income)  AS income,
    SUM(receive) AS receive,
    SUM(refund)  AS refund,
    SUM(discount) AS discount
FROM store_statistics_items
WHERE store_no = 'YOUR_STORE_NO'
  AND statistics_day = '2026-07-06'
GROUP BY type;

-- ─── 2. 单日期支付渠道统计 ──────────────────────
-- 对应 UI: 运营分析 → 收款分布
-- store_statistics_finance.statistics_data 是 JSON，
-- 渠道键示例: cash(现金), wx_offline(微信线下), lkl_wx(拉卡拉微信), tfk(台费卡) 等
SELECT
    statistics_day,
    statistics_data
FROM store_statistics_finance
WHERE store_no = 'YOUR_STORE_NO'
  AND statistics_day = '2026-07-06';

-- ─── 3. 单日期储值统计 ──────────────────────
-- 对应 UI: 运营分析 → 储值情况
SELECT
    stored_price   AS czk_recharge,    -- 通用卡本金
    send_price     AS czk_gift,        -- 通用卡赠送
    used_price     AS czk_used,        -- 通用卡消费
    remain_price   AS czk_remain,      -- 通用卡剩余
    desk_price     AS tfk_recharge,    -- 台费卡本金
    desk_send_price AS tfk_gift,       -- 台费卡赠送
    desk_used_price AS tfk_used,       -- 台费卡消费
    desk_remain_price AS tfk_remain,   -- 台费卡剩余
    refund_price   AS total_refund,
    czk_refund_price,
    desk_refund_price
FROM store_statistics_stored
WHERE store_no = 'YOUR_STORE_NO'
  AND statistics_day = '2026-07-06';

-- ─── 4. 营业账单统计 ──────────────────────
SELECT
    desk_total_amount     AS desk_total,
    product_total_amount  AS product_total,
    service_total_amount  AS service_total,
    prepaid_total_amount  AS stored_total,
    payment_count
FROM store_statistics_bill
WHERE store_no = 'YOUR_STORE_NO'
  AND statistics_day = '2026-07-06'
  AND statistics_type = 1;  -- 1=按天

-- ─── 5. 日期范围汇总 ──────────────────────
SELECT
    type,
    CASE type
        WHEN 1 THEN '台费'
        WHEN 2 THEN '商品'
        WHEN 3 THEN '服务'
        WHEN 4 THEN '储值'
    END AS type_name,
    SUM(income)  AS total_income,
    SUM(receive) AS total_receive,
    SUM(refund)  AS total_refund,
    SUM(discount) AS total_discount
FROM store_statistics_items
WHERE store_no = 'YOUR_STORE_NO'
  AND statistics_day BETWEEN '2026-07-01' AND '2026-07-06'
GROUP BY type;

-- ─── 6. 趋势图数据（每日收入/退款/应收） ──────────────────────
SELECT
    statistics_day,
    SUM(income)  AS income,
    SUM(receive) AS receive,
    SUM(refund)  AS refund
FROM store_statistics_items
WHERE store_no = 'YOUR_STORE_NO'
  AND statistics_day BETWEEN '2026-07-01' AND '2026-07-06'
GROUP BY statistics_day
ORDER BY statistics_day;

-- ─── 7. 门店当前会员余额（含本金+赠送） ──────────────────────
-- 注意：这是实时快照，不是统计表
SELECT
    COUNT(*) AS golfer_count,
    SUM(balance)          AS czk_balance,        -- 通用卡余额
    SUM(balance_defeka)   AS tfk_balance         -- 台费卡余额
FROM store_golfer
WHERE store_no = 'YOUR_STORE_NO';

-- ─── 8. 退款明细（store_refund） ──────────────────────
SELECT
    id, order_no, refund_price, refund_type,
    CASE refund_type
        WHEN '1' THEN '台费'
        WHEN '2' THEN '台内商品'
        WHEN '3' THEN '服务'
        WHEN '4' THEN '台外商品'
        WHEN '5' THEN '储值卡'
        WHEN '6' THEN '台费卡'
    END AS refund_type_name,
    refund_way, refund_operator, remark, create_time
FROM store_refund
WHERE store_no = 'YOUR_STORE_NO'
  AND create_time BETWEEN '2026-07-01 00:00:00' AND '2026-07-06 23:59:59'
ORDER BY create_time DESC
LIMIT 50;

-- ─── 9. 球友消费 Top10 ──────────────────────
SELECT
    golfer_no,
    golfer_name,
    total_consume,
    last_consumption,
    last_consumption_time,
    consumption_count
FROM store_golfer_statistics
WHERE store_no = 'YOUR_STORE_NO'
ORDER BY total_consume DESC
LIMIT 10;

-- ─── 关键字段说明 ──────────────────────
-- store_statistics_items.type: 1=台费  2=商品  3=服务  4=储值
-- store_statistics_items.income:    收入金额（实收）
-- store_statistics_items.receive:   应收金额
-- store_statistics_items.refund:    退款金额
-- store_statistics_items.discount:  优惠金额
-- store_statistics_finance JSON 键：现金/微信/拉卡拉/台费卡/美团/抖音等
