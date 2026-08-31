-- ============================================================
-- 需求1：移除球房助手中关于押金账单的推送通知
-- 验证SQL模板 — 发版前后对比使用
-- ============================================================

-- ─ 1.1 发版前：记录 sale_deposit 中所有待推送状态的押金账单 ──
-- 目的：确认押金账单当前有哪些处于待推送状态，作为基线数据
SELECT
    d.id,
    d.contract_no,
    d.club_id,
    d.category,
    CASE d.category
        WHEN 0 THEN '月租'
        WHEN 1 THEN '借用'
        WHEN 2 THEN '保证金'
    END AS category_desc,
    d.money AS deposit_amount,
    d.status,
    CASE d.status
        WHEN 0 THEN '待生效'
        WHEN 1 THEN '待支付'
        WHEN 2 THEN '已支付'
    END AS status_desc,
    d.rent_name,
    d.create_time
FROM sale_deposit d
WHERE d.status IN (0, 1)
ORDER BY d.create_time DESC;


-- ── 1.2 发版后：验证 sale_deposit 中的待支付账单不再产生推送 ──
-- 目的：确认发版后 sale_deposit 的推送链路已被切断
-- 方法：检查 sale_notify_log 是否有 bill_id 指向 sale_deposit 的记录
-- 注意：sale_notify_log.bill_id 关联的是 sale_bill.id，不关联 sale_deposit.id
--       所以此处验证的是"没有新的推送日志产生"
SELECT
    n.id,
    n.bill_id,
    n.content,
    n.revicers,
    n.send_time,
    n.type,
    CASE n.type
        WHEN 0 THEN '微信公众号'
        WHEN 1 THEN '邮箱'
    END AS type_desc,
    -- 检查该bill_id是否属于sale_deposit（通过contract_no间接关联）
    EXISTS(
        SELECT 1 FROM sale_bill b WHERE b.id = n.bill_id
    ) AS is_sale_bill
FROM sale_notify_log n
ORDER BY n.send_time DESC
LIMIT 50;


-- ── 1.3 发版前：记录推送人配置（基线） ──
-- 目的：确认当前有哪些推送人会收到账单通知
SELECT
    p.id,
    p.name,
    p.wechat,
    p.mobile,
    p.club_id,
    p.binded,
    CASE p.binded
        WHEN 1 THEN '已绑定'
        ELSE '未绑定'
    END AS binded_desc
FROM sale_push p;


-- ── 1.4 发版前：记录通用推送人配置（基线） ──
SELECT
    pc.id,
    pc.name,
    pc.wechat,
    pc.mobile,
    pc.club_id,
    pc.binded
FROM sale_push_currency pc;


-- ── 1.5 发版后：验证押金账单不推送 — 通过 sale_deposit 与 sale_bill 对比 ──
-- 目的：确认 sale_bill 有推送记录而 sale_deposit 无推送记录
-- 思路：sale_notify_log 只记录 sale_bill 的推送，sale_deposit 的推送被阻断后不应出现新日志

-- 步骤1：查看 sale_bill 最近的推送记录（应有推送）
SELECT
    n.send_time,
    n.bill_id,
    b.bill_no AS bill_period,
    b.bill_type,
    CASE b.bill_type
        WHEN 0 THEN '月租账单'
        WHEN 1 THEN '年租账单'
        WHEN 2 THEN '购买账单'
        WHEN 3 THEN '其它账单'
        WHEN 4 THEN '分账账单'
    END AS bill_type_desc,
    b.status,
    n.content
FROM sale_notify_log n
LEFT JOIN sale_bill b ON b.id = n.bill_id
ORDER BY n.send_time DESC
LIMIT 20;

-- 步骤2：确认 sale_deposit 中待支付账单的数量（发版前后不应变化）
SELECT
    COUNT(*) AS total_deposit_records,
    SUM(CASE WHEN status = 1 THEN 1 ELSE 0 END) AS pending_pay,
    SUM(CASE WHEN status = 0 THEN 1 ELSE 0 END) AS pending_effect,
    SUM(CASE WHEN status = 2 THEN 1 ELSE 0 END) AS paid
FROM sale_deposit;


-- ── 1.6 验证：合同触发押金账单的场景 ──
-- 目的：确认三种合同操作（新增/变更/续约）生成押金账单的数据
SELECT
    c.id,
    c.contract_no,
    c.add_type,
    CASE c.add_type
        WHEN 0 THEN '原合同(新增)'
        WHEN 1 THEN '变更合同'
        WHEN 2 THEN '续约合同'
    END AS add_type_desc,
    c.sign_type,
    CASE c.sign_type
        WHEN 0 THEN '未知(历史)'
        WHEN 1 THEN '首次签约'
        WHEN 2 THEN '到期续签'
        WHEN 3 THEN '政策续签'
    END AS sign_type_desc,
    c.enabled,
    CASE c.enabled
        WHEN 0 THEN '未生效'
        WHEN 1 THEN '已生效'
    END AS enabled_desc,
    c.total_deposit,
    c.create_time
FROM sale_contract c
WHERE c.total_deposit > 0
ORDER BY c.create_time DESC
LIMIT 30;


-- ── 1.7 验证：变更合同和续签合同中的押金数据 ──
-- sale_contract_bg（变更合同）
SELECT
    contract_id,
    contract_no,
    total_deposit,
    start_date,
    end_date,
    create_time
FROM sale_contract_bg
WHERE total_deposit > 0
ORDER BY create_time DESC;

-- sale_contract_xy（续签合同）
SELECT
    contract_id,
    contract_no,
    total_deposit,
    start_date,
    end_date,
    create_time
FROM sale_contract_xy
WHERE total_deposit > 0
ORDER BY create_time DESC;
