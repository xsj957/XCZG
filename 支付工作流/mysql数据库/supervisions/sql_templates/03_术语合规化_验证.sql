-- ============================================================
-- 需求3：合同及账单财务术语合规化调整
-- 押金 → 保证金、租金 → 服务费（纯UI文案，不改数据）
-- 验证SQL模板 — 发版前后数据一致性校验
-- ============================================================

-- ── 3.1 发版前：sale_contract 中 total_deposit 数据基线 ──
-- 目的：记录所有合同的"押金总额"数值，发版后对比确认数值未变
--       UI文案应从"押金总额"变为"保证金总额"
SELECT
    id,
    contract_no,
    total_deposit AS '押金/保证金总额',
    CASE WHEN total_deposit > 0 THEN '有' ELSE '无' END AS has_deposit,
    mode,
    CASE mode
        WHEN 1 THEN '租赁(月租)'
        WHEN 2 THEN '购买'
        WHEN 3 THEN '年租'
        WHEN 4 THEN '借用'
    END AS mode_desc,
    total_money AS '收款总额',
    contract_money AS '合同金额',
    total_device_money AS '设备总金额',
    enabled,
    CASE enabled
        WHEN 0 THEN '未生效'
        WHEN 1 THEN '已生效'
    END AS enabled_desc,
    create_time
FROM sale_contract
ORDER BY id DESC
LIMIT 50;


-- ── 3.2 发版前：sale_deposit 全部数据基线 ──
-- 目的：sale_deposit 是保证金管理的核心表
--       UI上所有涉及"押金"的文案都将变为"保证金"
--       字段本身不变：money, money_in, money_refund, money_income
SELECT
    id,
    money AS '押金/保证金金额',
    rent_name AS '支付方',
    club_id,
    contract_no,
    category,
    CASE category
        WHEN 0 THEN '月租'
        WHEN 1 THEN '借用'
        WHEN 2 THEN '保证金'
    END AS category_desc,
    money_in AS '入账押金/保证金',
    status,
    CASE status
        WHEN 0 THEN '待生效'
        WHEN 1 THEN '待支付'
        WHEN 2 THEN '已支付'
    END AS status_desc,
    money_refund AS '已退押金/保证金',
    money_income AS '押金/保证金转收入',
    note,
    create_time
FROM sale_deposit
ORDER BY id DESC
LIMIT 50;


-- ── 3.3 发版前：sale_deposit 汇总统计（保证金管理页面顶部数字） ──
SELECT
    COUNT(*) AS '总记录数',
    SUM(money) AS '押金/保证金金额合计',
    SUM(money_in) AS '入账合计',
    SUM(money_refund) AS '已退合计',
    SUM(money_income) AS '转收入合计',
    -- 按状态分布
    SUM(CASE WHEN status = 0 THEN 1 ELSE 0 END) AS '待生效',
    SUM(CASE WHEN status = 1 THEN 1 ELSE 0 END) AS '待支付',
    SUM(CASE WHEN status = 2 THEN 1 ELSE 0 END) AS '已支付',
    -- 按类别分布
    SUM(CASE WHEN category = 0 THEN 1 ELSE 0 END) AS '月租类',
    SUM(CASE WHEN category = 1 THEN 1 ELSE 0 END) AS '借用类',
    SUM(CASE WHEN category = 2 THEN 1 ELSE 0 END) AS '保证金类'
FROM sale_deposit;


-- ── 3.4 变更合同 & 续签合同中的押金/保证金数据 ──
-- sale_contract_bg（变更合同）
SELECT
    contract_id,
    contract_no,
    total_deposit AS '押金/保证金总额',
    start_date,
    end_date
FROM sale_contract_bg
ORDER BY contract_id DESC;

-- sale_contract_xy（续签合同）
SELECT
    contract_id,
    contract_no,
    total_deposit AS '押金/保证金总额',
    start_date,
    end_date
FROM sale_contract_xy
ORDER BY contract_id DESC;


-- ── 3.5 操作记录中的"押金"文案验证 ──
-- sale_deposit_edit_log 中的操作记录
-- 发版后UI上显示的操作记录中"押金"应改为"保证金"
SELECT
    deposit_id,
    update_time,
    item AS '操作项目(原文)',
    content AS '操作内容(原文)',
    login_user AS '操作人'
FROM sale_deposit_edit_log
ORDER BY update_time DESC
LIMIT 30;


-- ── 3.6 sale_bill_edit_log 操作记录 ──
-- 检查是否有"押金"相关文案
SELECT
    bill_id,
    update_time,
    item,
    content,
    login_user
FROM sale_bill_edit_log
WHERE item LIKE '%押金%' OR content LIKE '%押金%' OR item LIKE '%租金%' OR content LIKE '%租金%'
ORDER BY update_time DESC;


-- ── 3.7 发版前后数据完整性对比 ──
-- 目的：确认发版后各表数据行数未变（需求3不改数据）
-- 发版前执行一次，发版后执行一次，对比结果应完全一致

-- 合同表
SELECT 'sale_contract' AS table_name, COUNT(*) AS row_count, SUM(total_deposit) AS total_deposit_sum
FROM sale_contract
UNION ALL
-- 账单表
SELECT 'sale_bill', COUNT(*), NULL
FROM sale_bill
UNION ALL
-- 押金/保证金表
SELECT 'sale_deposit', COUNT(*), SUM(money)
FROM sale_deposit
UNION ALL
-- 变更合同
SELECT 'sale_contract_bg', COUNT(*), SUM(total_deposit)
FROM sale_contract_bg
UNION ALL
-- 续签合同
SELECT 'sale_contract_xy', COUNT(*), SUM(total_deposit)
FROM sale_contract_xy
UNION ALL
-- 推送人
SELECT 'sale_push', COUNT(*), NULL
FROM sale_push
UNION ALL
-- 通用推送人
SELECT 'sale_push_currency', COUNT(*), NULL
FROM sale_push_currency
UNION ALL
-- 推送日志
SELECT 'sale_notify_log', COUNT(*), NULL
FROM sale_notify_log
ORDER BY table_name;
