-- ============================================================
-- 跨表关联查询 — 数据链路追踪
-- 用于定位特定合同/账单的完整数据链路
-- ============================================================

-- ── 关联1：按合同编号追踪完整数据链路 ──
-- 用途：输入一个合同编号，查出该合同相关的押金账单、费用账单、推送记录
-- 使用方式：将 '目标合同编号' 替换为实际值

-- 步骤1：查合同基本信息
SELECT
    c.id AS contract_id,
    c.contract_no,
    c.mode,
    c.sign_type,
    c.add_type,
    c.enabled,
    c.total_deposit,
    c.total_money,
    c.charging_begin_time,
    c.charging_end_time,
    c.start_date,
    c.end_date,
    c.bill_day,
    c.month,
    c.month_payed
FROM sale_contract c
WHERE c.contract_no = '目标合同编号';  -- ← 替换为实际合同编号

-- 步骤2：查该合同的押金/保证金账单
SELECT
    d.id AS deposit_id,
    d.money,
    d.money_in,
    d.money_refund,
    d.money_income,
    d.category,
    d.status,
    d.rent_name,
    d.note,
    d.create_time
FROM sale_deposit d
WHERE d.contract_no = '目标合同编号';  -- ← 替换为实际合同编号

-- 步骤3：查该合同的费用账单
SELECT
    b.id AS bill_id,
    b.bill_no,
    b.bill_type,
    b.money,
    b.money_updated,
    b.status,
    b.begin_date,
    b.end_date,
    b.add_content,
    b.create_time
FROM sale_bill b
WHERE b.contract_id = (
    SELECT id FROM sale_contract WHERE contract_no = '目标合同编号'  -- ← 替换
);

-- 步骤4：查该合同账单的推送记录
SELECT
    n.id,
    n.bill_id,
    n.content,
    n.revicers,
    n.send_time,
    n.type
FROM sale_notify_log n
WHERE n.bill_id IN (
    SELECT id FROM sale_bill WHERE contract_id = (
        SELECT id FROM sale_contract WHERE contract_no = '目标合同编号'  -- ← 替换
    )
);


-- ── 关联2：按俱乐部ID追踪完整数据链路 ──
-- 用途：输入俱乐部ID，查出该俱乐部的合同、押金、账单汇总
SELECT
    '合同' AS module,
    COUNT(*) AS count,
    SUM(total_deposit) AS amount
FROM sale_contract WHERE club_id = 0  -- ← 替换为实际club_id
UNION ALL
SELECT '押金/保证金',
    COUNT(*),
    SUM(money)
FROM sale_deposit WHERE club_id = 0  -- ← 替换
UNION ALL
SELECT '费用账单',
    COUNT(*),
    SUM(money)
FROM sale_bill WHERE contract_id IN (
    SELECT id FROM sale_contract WHERE club_id = 0  -- ← 替换
);


-- ── 关联3：变更合同的完整链路 ──
-- 用途：查看一个原合同通过变更/续签产生的所有关联数据
SELECT
    '原合同' AS type,
    c.id,
    c.contract_no,
    c.total_deposit,
    c.enabled,
    c.sign_type,
    c.add_type,
    c.create_time
FROM sale_contract c
WHERE c.id = 0  -- ← 替换为原合同ID
UNION ALL
SELECT '变更合同',
    bg.contract_id,
    bg.contract_no,
    bg.total_deposit,
    NULL,
    NULL,
    1,
    bg.create_time
FROM sale_contract_bg bg
WHERE bg.contract_id = 0  -- ← 替换为原合同ID
UNION ALL
SELECT '续签合同',
    xy.contract_id,
    xy.contract_no,
    xy.total_deposit,
    NULL,
    NULL,
    2,
    xy.create_time
FROM sale_contract_xy xy
WHERE xy.contract_id = 0;  -- ← 替换为原合同ID


-- ─ 关联4：押金账单操作记录追踪 ──
-- 用途：查看某个押金/保证金记录的全部操作历史
SELECT
    'sale_deposit' AS source,
    el.deposit_id AS record_id,
    el.update_time,
    el.item,
    el.content,
    el.login_user
FROM sale_deposit_edit_log el
WHERE el.deposit_id = 0  -- ← 替换为sale_deposit.id
ORDER BY el.update_time;


-- ── 关联5：费用账单操作记录追踪 ──
SELECT
    'sale_bill' AS source,
    el.bill_id AS record_id,
    el.update_time,
    el.item,
    el.content,
    el.login_user
FROM sale_bill_edit_log el
WHERE el.bill_id = 0  -- ← 替换为sale_bill.id
ORDER BY el.update_time;


-- ── 关联6：账单支付流水追踪 ──
SELECT
    pl.id,
    pl.bill_id,
    pl.pay_time,
    pl.pay_method,
    pl.pay_money,
    pl.login_user,
    b.bill_no,
    b.bill_type,
    b.status,
    b.money
FROM sale_bill_pay_log pl
LEFT JOIN sale_bill b ON b.id = pl.bill_id
WHERE pl.bill_id = 0  -- ← 替换为sale_bill.id
ORDER BY pl.pay_time;


-- ── 关联7：延期合同关联查询 ──
-- 用途：查看延期合同对原合同账单的影响
SELECT
    yq.id AS yq_id,
    yq.contract_id,
    yq.days AS delay_days,
    yq.free_days,
    yq.delay_pay,
    -- 查被延期的账单
    (SELECT GROUP_CONCAT(bill_no) FROM sale_bill WHERE update_by_yq_id = yq.id) AS delayed_bills,
    -- 查因延期新增的账单
    (SELECT GROUP_CONCAT(bill_no) FROM sale_bill WHERE add_by_yq_id = yq.id) AS added_bills
FROM sale_contract_yq yq
ORDER BY yq.id DESC;


-- ── 关联8：俱乐部账单配置 ─
-- 用途：查看 sale_merinfo 中的俱乐部账单日配置
SELECT
    m.club_id,
    m.bill_day,
    m.bill_status,
    -- 关联该俱乐部的合同数
    (SELECT COUNT(*) FROM sale_contract c WHERE c.club_id = m.club_id) AS contract_count
FROM sale_merinfo m;
