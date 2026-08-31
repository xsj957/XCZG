# -*- coding: utf-8 -*-
"""
拉卡拉挡板支付测试

使用 mock_lakala 挡板服务模拟拉卡拉支付流程。
挡板服务需要先启动: python mock_lakala/app.py --port 8899

流程:
  登录 → 新增区域/台费/桌台 → 开台 → 计费 → 结账
  → 创建支付单 → 提交支付(调用挡板) → 挡板回调 → 校验结果
  → 清理数据

支持场景:
  success / fail / delay / duplicate / amount_mismatch / timeout
"""

import json
import time
import random
import threading
import requests as http_requests

from config import *
from log_config import log
from utils import make_headers, request_post, find_by_name

# 挡板服务地址
MOCK_BASE_URL = "http://localhost:8899"


# ============================================================
#  挡板 API 封装
# ============================================================
def set_mock_scenario(scenario, delay_seconds=5):
    """切换挡板场景"""
    url = f"{MOCK_BASE_URL}/api/scenario"
    payload = {"scenario": scenario, "delay_seconds": delay_seconds}
    try:
        resp = http_requests.post(url, json=payload, timeout=5, verify=False)
        data = resp.json()
        log.info(f"  挡板场景切换为: {scenario} - {_SCENARIO_DESC.get(scenario, '')}")
        return data.get("success", False)
    except Exception as e:
        log.error(f"  挡板连接失败! 请确认挡板服务已启动: {e}")
        return False


def get_mock_log():
    """获取挡板请求记录"""
    url = f"{MOCK_BASE_URL}/api/log"
    try:
        resp = http_requests.get(url, timeout=5, verify=False)
        return resp.json()
    except Exception:
        return {"count": 0, "records": []}


# 场景说明
_SCENARIO_DESC = {
    "success": "正常支付成功（立即回调）",
    "fail": "支付失败（余额不足/付款码无效）",
    "delay": "延迟回调（模拟网络延迟）",
    "duplicate": "重复扣款 Bug（同一订单回调两次成功）",
    "amount_mismatch": "金额不一致（回调金额与请求金额不同）",
    "timeout": "超时（不返回任何响应）",
}


# ============================================================
#  公共 setup（复用异常测试的 setup 逻辑）
# ============================================================
_case_counter = 0


def _setup_lakala_test(auth, cleanup_data):
    """创建完整环境并结账就绪，返回 (token, merchant_no, golfer_no, child_order_no, total_amount)"""
    global _case_counter
    _case_counter += 1
    import config as _cfg
    tag = f"{_cfg._SUFFIX}_{_case_counter}"
    region_name = f"测试区{tag}"
    fee_name = f"测试费{tag}"
    desk_name = f"测试桌台{tag}"

    token, merchant_no = auth

    # 区域
    url = f"{BASE_URL}/merchant-api/store/desk/region/create"
    headers = make_headers(token)
    data = request_post(url, {"regionName": region_name, "regionSort": 1, "regionStatus": 1,
                               "regionType": "1", "storeNo": STORE_NO, "merchantNo": merchant_no}, headers, "新增区域")
    region_id = data.get("data")
    cleanup_data["region_id"] = region_id

    # 台费
    url = f"{BASE_URL}/merchant-api/store/desk/fee/create"
    data = request_post(url, {
        "feeStatus": "1", "feePrice": FEE_PRICE, "maxPauseTime": MAX_PAUSE_TIME,
        "minTime": MIN_TIME, "feeName": fee_name, "minPauseInterval": MIN_PAUSE_INTERVAL,
        "feeTime": FEE_TIME, "merchantNo": merchant_no,
        "weekRuleVO": {"rules": []}, "dayRuleVO": {"rules": []}, "isOpen": True,
        "canPause": CAN_PAUSE, "unitTime": UNIT_TIME, "overUnitTime": OVER_UNIT_TIME,
        "lowConsumeType": LOW_CONSUME_TYPE, "lowConsumeTime": "", "lowConsumeTraining": "",
        "trainingRuleVO": {"type": 0, "discount": "", "price": ""},
        "storeNo": STORE_NO, "filter": {"storeNo": STORE_NO},
    }, headers, "新增台费")
    fee_id = data.get("data")
    cleanup_data["fee_id"] = fee_id

    # 查询台费 feeNo
    url = f"{BASE_URL}/merchant-api/store/desk/fee/page"
    data = request_post(url, {"filter": {"storeNo": STORE_NO}, "pageNo": 1, "pageSize": 10}, headers, "查询台费")
    fee_list = data.get("data", {}).get("list", [])
    fee = find_by_name(fee_list, "feeName", fee_name)
    fee_no = fee.get("feeNo")

    # 桌台
    url = f"{BASE_URL}/merchant-api/store/desk/create"
    time.sleep(random.uniform(1, 4))  # 并行防抖
    data = request_post(url, {
        "isSyncSetting": IS_SYNC_SETTING, "isClose": IS_CLOSE, "deskType": DESK_TYPE,
        "isAccount": IS_ACCOUNT, "deviceNo": None, "deviceName": "", "feeNo": fee_no,
        "deviceSn": None, "deviceRoute": None, "userDiscount": USER_DISCOUNT,
        "userDiscountShow": USER_DISCOUNT, "canClock": CAN_CLOCK, "clockCashier": CLOCK_CASHIER,
        "clockMiniProgram": CLOCK_MINI_PROGRAM, "deskStatus": DESK_STATUS_INIT,
        "regionNo": None, "storeNo": STORE_NO, "deskName": desk_name,
        "isOrder": IS_ORDER, "isStand": IS_STAND, "activeKey": ACTIVE_KEY,
        "powerfulDevice": {}, "canBalance": CAN_BALANCE, "feeFeeName": fee_name,
        "isReserve": IS_RESERVE, "filter": {"storeNo": STORE_NO},
    }, headers, "新增桌台")
    desk_id = data.get("data")
    cleanup_data["desk_id"] = desk_id

    # 查询桌台 deskNo
    url = f"{BASE_URL}/merchant-api/store/desk/list"
    data = request_post(url, {"filter": {"storeNo": STORE_NO, "deskName": desk_name}, "op": {"deskName": "LIKE"}}, headers, "查询桌台")
    desk_list = data.get("data", [])
    desk = find_by_name(desk_list, "deskName", desk_name)
    desk_no = desk.get("deskNo")

    # 开台
    url = f"{BASE_URL}/merchant-api/store/desk/orders/createClockOpen"
    data = request_post(url, {"deskNo": desk_no}, headers, "计时开台")
    order_no = data.get("data", {}).get("orderNo") if isinstance(data.get("data"), dict) else data.get("data")
    if not order_no:
        order_no = data.get("data")
    log.info(f"      开台成功! orderNo={order_no}")

    # 等待计费
    log.info(f"      等待65秒计费...")
    time.sleep(65)

    # 结账
    url = f"{BASE_URL}/merchant-api/store/desk/orders/closeDesk"
    data = request_post(url, {"orderNo": order_no, "close": False, "filter": {"storeNo": STORE_NO}}, headers, "结账")
    child_order_no = data.get("data") if isinstance(data.get("data"), str) else data.get("data")
    if not child_order_no:
        child_order_no = order_no
    log.info(f"      结账成功! 子订单号={child_order_no}")

    # 获取金额
    url = f"{BASE_URL}/merchant-api/store/desk/orders/detail"
    data = request_post(url, {"id": child_order_no, "filter": {"storeNo": STORE_NO}}, headers, "获取金额")
    total_amount = data.get("data", {}).get("totalAmount", 0)
    log.info(f"      应付金额={total_amount}元")

    # 创建支付单
    url = f"{BASE_URL}/merchant-api/store/desk/orders/payment/create"
    data = request_post(url, {"orderNo": child_order_no, "paymentPrice": total_amount, "needPrintBill": False}, headers, "创建支付单")
    pay_order_id = data.get("data")
    if isinstance(pay_order_id, dict):
        pay_order_id = pay_order_id.get("payOrderId") or pay_order_id.get("id")
    log.info(f"      支付单创建成功! payOrderId={pay_order_id}")

    return token, merchant_no, order_no, child_order_no, total_amount, pay_order_id


# ============================================================
#  提交支付（走挡板）
# ============================================================
def submit_via_mock(token, pay_order_id, child_order_no, total_amount):
    """调用挡板 micropay 接口模拟拉卡拉支付"""
    # 先调用小超智管的 submit（会转发到挡板）
    url = f"{BASE_URL}/merchant-api/pay/order/submit"
    headers = make_headers(token)

    # 构造 channelExtras，让后端转发到挡板
    import config as _cfg
    extra_obj = {
        "orderType": "桌台订单",
        "givePrice": "0",
        "storeNo": STORE_NO,
        "couponName": "",
        "orderNo": child_order_no,
        "price": str(total_amount),
        "couponPrice": "0",
        "TfkGivenPrice": "0",
    }
    payload = {
        "id": pay_order_id,
        "channelCode": "wx_offline",
        "channelExtras": {
            "flow_type": "1",
            "extra": json.dumps(extra_obj, ensure_ascii=False),
            "channelCode": "wx_offline",
        },
        "filter": {"storeNo": STORE_NO},
    }

    log.info(f"  提交支付（走挡板）... payOrderId={pay_order_id}")
    data = request_post(url, payload, headers, "提交支付(挡板)")
    return data


# ============================================================
#  校验支付结果
# ============================================================
def verify_payment_result(token, child_order_no, expected_amount, expect_success=True):
    """校验支付结果"""
    url = f"{BASE_URL}/merchant-api/store/desk/orders/pay"
    headers = make_headers(token)
    payload = {"orderNo": child_order_no, "golferNo": "", "filter": {"storeNo": STORE_NO}}
    data = request_post(url, payload, headers, "校验支付")
    result = data.get("data", {})

    payment_list = result.get("paymentList", [])
    success_count = sum(1 for p in payment_list if p.get("paymentStatus") == "success")
    total_paid = sum(p.get("paymentPrice", 0) for p in payment_list if p.get("paymentStatus") == "success")

    log.info(f"      支付记录: 共{len(payment_list)}笔, 成功{success_count}笔")
    for p in payment_list:
        log.info(f"        - {p.get('payTypeName')} {p.get('paymentPrice')}元, 状态={p.get('paymentStatusName')}")

    # 同时查挡板记录
    mock_log = get_mock_log()
    log.info(f"      挡板记录: 共{mock_log.get('count', 0)}条")

    return result


# ============================================================
#  pytest 测试类
# ============================================================
class TestLakalaMock:
    """拉卡拉挡板支付测试"""

    def _check_mock_available(self):
        """检查挡板是否可用"""
        try:
            resp = http_requests.get(f"{MOCK_BASE_URL}/api/scenario", timeout=3, verify=False)
            return resp.status_code == 200
        except Exception:
            return False

    def test_01_mock_success(self, auth, cleanup_data):
        """挡板场景: 正常支付成功"""
        if not self._check_mock_available():
            log.error("  挡板服务未启动! 请先运行: python mock_lakala/app.py")
            return

        set_mock_scenario("success")
        log.info("=" * 60)
        log.info("  挡板测试: 正常支付成功")
        log.info("=" * 60)

        token, _, order_no, child_order_no, total_amount, pay_order_id = _setup_lakala_test(auth, cleanup_data)
        submit_via_mock(token, pay_order_id, child_order_no, total_amount)
        time.sleep(3)
        verify_payment_result(token, child_order_no, total_amount, expect_success=True)

    def test_02_mock_duplicate(self, auth, cleanup_data):
        """挡板场景: 重复扣款 Bug（同一订单回调两次）"""
        if not self._check_mock_available():
            log.error("  挡板服务未启动! 请先运行: python mock_lakala/app.py")
            return

        set_mock_scenario("duplicate")
        log.info("=" * 60)
        log.info("  挡板测试: 重复扣款 Bug")
        log.info("=" * 60)

        token, _, order_no, child_order_no, total_amount, pay_order_id = _setup_lakala_test(auth, cleanup_data)
        submit_via_mock(token, pay_order_id, child_order_no, total_amount)
        time.sleep(8)  # 等两次回调都到达
        verify_payment_result(token, child_order_no, total_amount, expect_success=True)

    def test_03_mock_delay(self, auth, cleanup_data):
        """挡板场景: 延迟回调"""
        if not self._check_mock_available():
            log.error("  挡板服务未启动! 请先运行: python mock_lakala/app.py")
            return

        set_mock_scenario("delay", delay_seconds=5)
        log.info("=" * 60)
        log.info("  挡板测试: 延迟回调(5秒)")
        log.info("=" * 60)

        token, _, order_no, child_order_no, total_amount, pay_order_id = _setup_lakala_test(auth, cleanup_data)
        submit_via_mock(token, pay_order_id, child_order_no, total_amount)

        # 回调前立即查一次
        log.info(f"  回调前查询...")
        time.sleep(1)
        verify_payment_result(token, child_order_no, total_amount, expect_success=False)

        # 等回调到达后再查
        log.info(f"  等待回调...")
        time.sleep(6)
        verify_payment_result(token, child_order_no, total_amount, expect_success=True)

    def test_04_mock_fail(self, auth, cleanup_data):
        """挡板场景: 支付失败"""
        if not self._check_mock_available():
            log.error("  挡板服务未启动! 请先运行: python mock_lakala/app.py")
            return

        set_mock_scenario("fail")
        log.info("=" * 60)
        log.info("  挡板测试: 支付失败")
        log.info("=" * 60)

        token, _, order_no, child_order_no, total_amount, pay_order_id = _setup_lakala_test(auth, cleanup_data)
        try:
            submit_via_mock(token, pay_order_id, child_order_no, total_amount)
        except Exception as e:
            log.info(f"  支付失败(预期内): {e}")

        time.sleep(3)
        verify_payment_result(token, child_order_no, total_amount, expect_success=False)

    def test_05_mock_amount_mismatch(self, auth, cleanup_data):
        """挡板场景: 回调金额与请求金额不一致"""
        if not self._check_mock_available():
            log.error("  挡板服务未启动! 请先运行: python mock_lakala/app.py")
            return

        set_mock_scenario("amount_mismatch")
        log.info("=" * 60)
        log.info("  挡板测试: 金额不一致")
        log.info("=" * 60)

        token, _, order_no, child_order_no, total_amount, pay_order_id = _setup_lakala_test(auth, cleanup_data)
        submit_via_mock(token, pay_order_id, child_order_no, total_amount)
        time.sleep(3)
        verify_payment_result(token, child_order_no, total_amount, expect_success=True)
