-- ============================================================
-- 综合数据验证 — 合同/保证金/账单 全模块数据概览
-- 发版前后对比基线，确保无数据丢失或异常
-- ============================================================

-- ─ 综合1：各表数据量总览（发版前后对比） ──
SELECT
    'sale_contract' AS table_name, COUNT(*) AS rows,
    SUM(CASE WHEN enabled = 1 THEN 1 ELSE 0 END) AS active_contracts,
    SUM(CASE WHEN total_deposit > 0 THEN 1 ELSE 0 END) AS contracts_with_deposit,
    SUM(total_deposit) AS total_deposit_sum
FROM sale_contract
UNION ALL
SELECT 'sale_bill', COUNT(*), NULL, NULL, SUM(money)
FROM sale_bill
UNION ALL
SELECT 'sale_deposit', COUNT(*), NULL, NULL, SUM(money)
FROM sale_deposit
UNION ALL
SELECT 'sale_contract_bg', COUNT(*), NULL, SUM(CASE WHEN total_deposit > 0 THEN 1 ELSE 0 END), SUM(total_deposit)
FROM sale_contract_bg
UNION ALL
SELECT 'sale_contract_xy', COUNT(*), NULL, SUM(CASE WHEN total_deposit > 0 THEN 1 ELSE 0 END), SUM(total_deposit)
FROM sale_contract_xy
UNION ALL
SELECT 'sale_notify_log', COUNT(*), NULL, NULL, NULL
FROM sale_notify_log
UNION ALL
SELECT 'sale_push', COUNT(*), NULL, NULL, NULL
FROM sale_push
UNION ALL
SELECT 'sale_push_currency', COUNT(*), NULL, NULL, NULL
FROM sale_push_currency
ORDER BY table_name;


-- ── 综合2：合同状态分布 ──
SELECT
    enabled,
    CASE enabled
        WHEN 0 THEN '未生效'
        WHEN 1 THEN '已生效'
    END AS status_desc,
    COUNT(*) AS count,
    SUM(total_deposit) AS deposit_sum
FROM sale_contract
GROUP BY enabled;


-- ── 综合3：合同签约类型分布 ─
SELECT
    sign_type,
    CASE sign_type
        WHEN 0 THEN '未知(历史数据)'
        WHEN 1 THEN '首次签约'
        WHEN 2 THEN '到期续签'
        WHEN 3 THEN '政策续签'
    END AS sign_type_desc,
    COUNT(*) AS count,
    SUM(total_deposit) AS deposit_sum,
    SUM(CASE WHEN total_deposit > 0 THEN 1 ELSE 0 END) AS with_deposit_count
FROM sale_contract
GROUP BY sign_type
ORDER BY sign_type;


-- ── 综合4：合同类型分布 ──
SELECT
    add_type,
    CASE add_type
        WHEN 0 THEN '原合同(新增)'
        WHEN 1 THEN '变更合同'
        WHEN 2 THEN '续约合同'
    END AS add_type_desc,
    COUNT(*) AS count,
    SUM(total_deposit) AS deposit_sum,
    SUM(CASE WHEN total_deposit > 0 THEN 1 ELSE 0 END) AS with_deposit_count
FROM sale_contract
GROUP BY add_type
ORDER BY add_type;


-- ─ 综合5：合作模式分布 ──
SELECT
    mode,
    CASE mode
        WHEN 1 THEN '租赁(月租)'
        WHEN 2 THEN '购买'
        WHEN 3 THEN '年租'
        WHEN 4 THEN '借用'
    END AS mode_desc,
    COUNT(*) AS count,
    SUM(total_deposit) AS deposit_sum,
    SUM(CASE WHEN total_deposit > 0 THEN 1 ELSE 0 END) AS with_deposit_count
FROM sale_contract
GROUP BY mode
ORDER BY mode;


-- ── 综合6：账单状态分布（全类型） ──
SELECT
    bill_type,
    CASE bill_type
        WHEN 0 THEN '月租'
        WHEN 1 THEN '年租'
        WHEN 2 THEN '购买'
        WHEN 3 THEN '其它'
        WHEN 4 THEN '分账'
    END AS bill_type_desc,
    status,
    CASE status
        WHEN 0 THEN '待生效'
        WHEN 1 THEN '待支付'
        WHEN 2 THEN '已支付'
        WHEN 3 THEN '已逾期'
        WHEN 4 THEN '已停用'
        WHEN 5 THEN '已终止'
        WHEN 6 THEN '被变更取代'
    END AS status_desc,
    COUNT(*) AS count,
    SUM(money) AS total_money
FROM sale_bill
GROUP BY bill_type, status
ORDER BY bill_type, status;


-- ── 综合7：保证金状态分布 ──
SELECT
    category,
    CASE category
        WHEN 0 THEN '月租'
        WHEN 1 THEN '借用'
        WHEN 2 THEN '保证金'
    END AS category_desc,
    status,
    CASE status
        WHEN 0 THEN '待生效'
        WHEN 1 THEN '待支付'
        WHEN 2 THEN '已支付'
    END AS status_desc,
    COUNT(*) AS count,
    SUM(money) AS total_money,
    SUM(money_in) AS total_in,
    SUM(money_refund) AS total_refund,
    SUM(money_income) AS total_income
FROM sale_deposit
GROUP BY category, status
ORDER BY category, status;


-- ── 综合8：合同与押金账单的关联验证 ──
-- 目的：验证有押金总额(enabled=1, total_deposit>0)的合同
--       在 sale_deposit 中是否有对应记录
SELECT
    c.contract_no,
    c.total_deposit,
    c.enabled,
    c.add_type,
    c.sign_type,
    c.mode,
    -- 检查sale_deposit中是否有匹配记录
    (SELECT COUNT(*) FROM sale_deposit d WHERE d.contract_no = c.contract_no) AS deposit_record_count,
    (SELECT SUM(money) FROM sale_deposit d WHERE d.contract_no = c.contract_no) AS deposit_money_sum
FROM sale_contract c
WHERE c.total_deposit > 0
ORDER BY c.id DESC
LIMIT 30;


-- ── 综合9：俱乐部维度汇总 ──
SELECT
    c.club_id,
    COUNT(c.id) AS contract_count,
    SUM(c.total_deposit) AS deposit_sum,
    COUNT(DISTINCT d.id) AS deposit_bill_count,
    SUM(d.money) AS deposit_money_sum
FROM sale_contract c
LEFT JOIN sale_deposit d ON d.contract_no = c.contract_no
GROUP BY c.club_id
ORDER BY deposit_sum DESC
LIMIT 20;


-- ── 综合10：推送人配置汇总 ──
SELECT
    'sale_push(旧)' AS source,
    COUNT(*) AS count,
    SUM(CASE WHEN binded = 1 THEN 1 ELSE 0 END) AS binded_count,
    GROUP_CONCAT(DISTINCT club_id) AS club_ids
FROM sale_push
UNION ALL
SELECT 'sale_push_currency(通用)',
    COUNT(*),
    SUM(CASE WHEN binded = 1 THEN 1 ELSE 0 END),
    GROUP_CONCAT(DISTINCT club_id)
FROM sale_push_currency
UNION ALL
SELECT 'sale_push_map(映射)',
    COUNT(*),
    NULL,
    GROUP_CONCAT(DISTINCT club_id)
FROM sale_push_map;
