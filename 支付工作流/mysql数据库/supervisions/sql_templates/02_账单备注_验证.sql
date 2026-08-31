-- ============================================================
-- 需求2：调整手动新增账单中的展示信息 — 新增「账单备注」
-- 验证SQL模板 — 发版前后对比使用
-- ============================================================

-- ── 2.1 发版前：记录「其它账单」当前数据（基线） ──
-- 目的：bill_type=3 对应UI上的"其它账单"tab
--       add_content 字段存储手动添加账单的详情（即"账单备注"的存储位置）
SELECT
    id,
    contract_id,
    bill_no,
    begin_date,
    end_date,
    money,
    money_updated,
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
    add_content AS '备注(原始值)',
    add_club_id,
    pay_method,
    CASE pay_method
        WHEN 0 THEN '系统缴费'
        WHEN 1 THEN '微信支付'
        WHEN 2 THEN '支付宝'
        WHEN NULL THEN '-'
    END AS pay_method_desc,
    note,
    create_time,
    update_time
FROM sale_bill
WHERE bill_type = 3
ORDER BY id DESC
LIMIT 50;


-- ── 2.2 发版前：记录「其它账单」各状态分布（基线） ─
SELECT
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
    COUNT(*) AS count
FROM sale_bill
WHERE bill_type = 3
GROUP BY status
ORDER BY count DESC;


-- ── 2.3 发版后：验证「账单备注」功能 ──
-- 目的：在UI上新增一条"其它账单"并填写备注，然后查数据库确认 add_content 有值
-- 测试步骤：
--   1. 在账单明细 → 其它账单 → 新增账单 → 填写"账单备注"内容 → 保存
--   2. 执行以下SQL，确认最新记录的 add_content 包含你填写的备注文本
SELECT
    id,
    add_content AS '备注内容',
    add_club_id AS '关联俱乐部',
    status,
    create_time
FROM sale_bill
WHERE bill_type = 3
ORDER BY id DESC
LIMIT 5;
-- 验证点：最新一条的 add_content 应等于你在UI上填写的备注文本


-- ── 2.4 发版后：验证「账单备注」编辑功能 ──
-- 目的：修改一条已有"其它账单"的备注，确认 add_content 被更新
-- 同时验证 sale_bill_edit_log 是否记录了备注变更操作
SELECT
    b.id,
    b.add_content AS '当前备注',
    b.update_time AS '最后更新时间'
FROM sale_bill b
WHERE b.bill_type = 3
ORDER BY b.update_time DESC
LIMIT 10;

-- 关联查看操作日志
SELECT
    el.bill_id,
    el.update_time,
    el.item AS '操作项目',
    el.content AS '操作内容',
    el.login_user AS '操作人'
FROM sale_bill_edit_log el
ORDER BY el.update_time DESC
LIMIT 20;


-- ── 2.5 账单类型全覆盖数据概览 ──
-- 目的：发版前后对比各类型账单数量，确保无数据丢失
SELECT
    bill_type,
    CASE bill_type
        WHEN 0 THEN '月租账单'
        WHEN 1 THEN '年租账单'
        WHEN 2 THEN '购买账单'
        WHEN 3 THEN '其它账单'
        WHEN 4 THEN '分账账单'
    END AS bill_type_desc,
    COUNT(*) AS count,
    SUM(money) AS total_money,
    SUM(CASE WHEN status = 1 THEN 1 ELSE 0 END) AS pending_pay_count,
    SUM(CASE WHEN status = 2 THEN 1 ELSE 0 END) AS paid_count,
    SUM(CASE WHEN status = 3 THEN 1 ELSE 0 END) AS overdue_count
FROM sale_bill
GROUP BY bill_type
ORDER BY bill_type;


-- ── 2.6 手动添加账单的金额校验 ──
-- 目的：验证手动账单的 money（原始金额）与 money_updated（修改后金额）的关系
SELECT
    id,
    bill_no,
    money AS '原始金额',
    money_updated AS '修改后金额',
    CASE
        WHEN money_updated IS NULL THEN '未修改'
        WHEN money_updated != money THEN '已修改'
        ELSE '与原金额一致'
    END AS edit_status,
    add_content AS '备注',
    update_time
FROM sale_bill
WHERE bill_type = 3 AND money_updated IS NOT NULL
ORDER BY update_time DESC
LIMIT 20;
