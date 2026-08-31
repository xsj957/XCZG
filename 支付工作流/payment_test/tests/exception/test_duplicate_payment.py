# -*- coding: utf-8 -*-
"""
重复收款 Bug 测试 - 余额支付并发支付场景

验证: 同一桌台订单在同一秒内发起两次支付，系统是否能防止重复收款

流程:
  登录 → 新增区域 → 新增台费 → 新增桌台 → 查询校验
  → listV3校验空闲 → 查询会员 → 绑定会员
  → 计时开台 → 等待计费 → detail → needPay → 结账 → pay
  → 并发创建两笔支付单 → 并发提交两笔支付
  → 校验是否只有一笔支付成功
  → 清理数据
"""

import json
import time
import random
import threading
import multiprocessing
import requests as http_requests

from config import *
from log_config import log
from utils import make_headers, request_post, find_by_name

# 用例计数器，确保每条用例的名称唯一
_case_counter = 0


# ============================================================
#  带完整日志的 HTTP POST（不抛异常，返回 response.json()）
# ============================================================
def http_post(url, payload, headers, action_name, timeout=15):
    """
    等价于 http_requests.post()，但记录完整的请求地址、参数、响应。
    不校验 code，不抛异常，并发场景安全。
    返回解析后的 JSON dict。
    """
    log.info(f"[{action_name}] 请求地址: {url}")
    log.debug(f"[{action_name}] 请求参数: {json.dumps(payload, ensure_ascii=False, indent=2)}")
    try:
        resp = http_requests.post(url, json=payload, headers=headers, timeout=timeout, verify=False)
        data = resp.json()
        log.info(f"[{action_name}] 响应 code={data.get('code')}, msg={data.get('msg')}")
        return data
    except Exception as e:
        log.error(f"[{action_name}] 请求异常: {e}")
        return {"code": 0, "msg": str(e)}


# ============================================================
#  自定义异常
# ============================================================
class FlowError(Exception):
    pass


# ============================================================
#  辅助：关台
# ============================================================
def _close_desk(token, order_no, close=True):
    url = f"{BASE_URL}/merchant-api/store/desk/orders/closeDesk"
    headers = make_headers(token)
    payload = {
        "orderNo": order_no,
        "close": close,
        "filter": {"storeNo": STORE_NO},
    }
    action = "真正关台" if close else "结账计算"
    log.info(f"      {action}: orderNo={order_no}, close={close}")
    data = request_post(url, payload, headers, "关台")
    log.info(f"      {action}成功!")
    return data


# ============================================================
#  步骤: 新增区域
# ============================================================
def create_region(token, merchant_no, name=None):
    url = f"{BASE_URL}/merchant-api/store/desk/region/create"
    headers = make_headers(token)
    payload = {
        "regionName": name or REGION_NAME,
        "regionSort": REGION_SORT,
        "regionStatus": REGION_STATUS,
        "regionType": REGION_TYPE,
        "storeNo": STORE_NO,
        "merchantNo": merchant_no,
    }
    log.info(f"  新增区域... 名称: {name or REGION_NAME}")
    data = request_post(url, payload, headers, "新增区域")
    region_id = data.get("data")
    log.info(f"      区域创建成功! ID={region_id}")
    return region_id


# ============================================================
#  步骤: 查询校验区域
# ============================================================
def verify_region(token, name=None):
    url = f"{BASE_URL}/merchant-api/store/desk/region/list"
    headers = make_headers(token)
    log.info(f"  查询区域列表，校验区域添加成功...")
    data = request_post(url, {}, headers, "查询区域")
    region_list = data.get("data", [])
    region = find_by_name(region_list, "regionName", name or REGION_NAME)
    if not region:
        raise FlowError(f"未找到区域: {name or REGION_NAME}")
    region_no = region.get("regionNo", "")
    log.info(f"      区域校验通过! regionNo={region_no}")
    return region_no


# ============================================================
#  步骤: 新增台费
# ============================================================
def create_fee(token, merchant_no, name=None):
    url = f"{BASE_URL}/merchant-api/store/desk/fee/create"
    headers = make_headers(token)
    payload = {
        "feeStatus": "1",
        "feePrice": FEE_PRICE,
        "maxPauseTime": MAX_PAUSE_TIME,
        "minTime": MIN_TIME,
        "feeName": name or FEE_NAME,
        "minPauseInterval": MIN_PAUSE_INTERVAL,
        "feeTime": FEE_TIME,
        "merchantNo": merchant_no,
        "weekRuleVO": {"rules": []},
        "dayRuleVO": {"rules": []},
        "isOpen": True,
        "canPause": CAN_PAUSE,
        "unitTime": UNIT_TIME,
        "overUnitTime": OVER_UNIT_TIME,
        "lowConsumeType": LOW_CONSUME_TYPE,
        "lowConsumeTime": "",
        "lowConsumeTraining": "",
        "trainingRuleVO": {"type": 0, "discount": "", "price": ""},
        "storeNo": STORE_NO,
        "filter": {"storeNo": STORE_NO},
    }
    log.info(f"  新增台费... 名称: {name or FEE_NAME}, 价格: {FEE_PRICE}元/{FEE_TIME}分钟")
    data = request_post(url, payload, headers, "新增台费")
    fee_id = data.get("data")
    log.info(f"      台费创建成功! ID={fee_id}")
    return fee_id


# ============================================================
#  步骤: 查询校验台费
# ============================================================
def verify_fee(token, name=None):
    url = f"{BASE_URL}/merchant-api/store/desk/fee/page"
    headers = make_headers(token)
    payload = {"filter": {"storeNo": STORE_NO}, "pageNo": 1, "pageSize": 10}
    log.info(f"  查询台费列表，校验台费添加成功...")
    data = request_post(url, payload, headers, "查询台费")
    fee_list = data.get("data", {}).get("list", [])
    fee = find_by_name(fee_list, "feeName", name or FEE_NAME)
    if not fee:
        raise FlowError(f"未找到台费: {name or FEE_NAME}")
    fee_no = fee.get("feeNo", "")
    fee_id = fee.get("id")
    log.info(f"      台费校验通过! feeNo={fee_no}, ID={fee_id}")
    return fee_no, fee_id


# ============================================================
#  步骤: 新增桌台
# ============================================================
def create_desk(token, region_no, fee_no, name=None, fee_name=None):
    url = f"{BASE_URL}/merchant-api/store/desk/create"
    headers = make_headers(token)
    _name = name or DESK_NAME
    _fee_name = fee_name or FEE_NAME
    # 随机抖动 1-4 秒，避免并行时同时请求导致"更新额度失败"
    time.sleep(random.uniform(1, 4))
    payload = {
        "isSyncSetting": IS_SYNC_SETTING,
        "isClose": IS_CLOSE,
        "deskType": DESK_TYPE,
        "isAccount": IS_ACCOUNT,
        "deviceNo": None,
        "deviceName": "",
        "feeNo": fee_no,
        "deviceSn": None,
        "deviceRoute": None,
        "userDiscount": USER_DISCOUNT,
        "userDiscountShow": USER_DISCOUNT,
        "canClock": CAN_CLOCK,
        "clockCashier": CLOCK_CASHIER,
        "clockMiniProgram": CLOCK_MINI_PROGRAM,
        "deskStatus": DESK_STATUS_INIT,
        "regionNo": region_no,
        "storeNo": STORE_NO,
        "deskName": _name,
        "isOrder": IS_ORDER,
        "isStand": IS_STAND,
        "activeKey": ACTIVE_KEY,
        "powerfulDevice": {},
        "canBalance": CAN_BALANCE,
        "feeFeeName": _fee_name,
        "isReserve": IS_RESERVE,
        "filter": {"storeNo": STORE_NO},
    }
    log.info(f"  新增桌台... 名称: {_name}")
    data = request_post(url, payload, headers, "新增桌台")
    desk_id = data.get("data")
    log.info(f"      桌台创建成功! ID={desk_id}")
    return desk_id


# ============================================================
#  步骤: 查询校验桌台
# ============================================================
def verify_desk(token, name=None):
    url = f"{BASE_URL}/merchant-api/store/desk/list"
    headers = make_headers(token)
    _name = name or DESK_NAME
    payload = {
        "filter": {"storeNo": STORE_NO, "deskName": _name},
        "op": {"deskName": "LIKE"},
    }
    log.info(f"  查询桌台列表，校验桌台添加成功...")
    data = request_post(url, payload, headers, "查询桌台")
    desk_list = data.get("data", [])
    desk = find_by_name(desk_list, "deskName", _name)
    if not desk:
        raise FlowError(f"未找到桌台: {_name}")
    desk_no = desk.get("deskNo", "")
    desk_id = desk.get("id")
    log.info(f"      桌台校验通过! deskNo={desk_no}, ID={desk_id}")
    time.sleep(10)
    return desk_no, desk_id


# ============================================================
#  步骤: listV3 校验桌台空闲
# ============================================================
def verify_desk_idle(token, name=None):
    # listV3 是系统调度接口，创建桌台后需等待约10秒才会刷新
    time.sleep(10)
    url = f"{BASE_URL}/merchant-api/store/desk/listV3"
    headers = make_headers(token)
    payload = {
        "filter": {"storeNo": STORE_NO},
        "storeNo": STORE_NO,
        "statusList": [1, 2, 3, 5],
    }
    log.info(f"  listV3 校验桌台状态...")
    data = request_post(url, payload, headers, "listV3")
    desk_list = data.get("data", [])
    desk = find_by_name(desk_list, "deskName", name or DESK_NAME)
    if not desk:
        raise FlowError(f"listV3 中未找到桌台: {name or DESK_NAME}")
    status = desk.get("deskStatus")
    if status == "3":
        log.info(f"      桌台状态校验通过! 状态=3(关闭), 空闲无订单")
    elif status == "2":
        log.info(f"      桌台已开台，先执行关台...")
        _close_desk(token, desk.get("orderNo"))
        time.sleep(2)
    else:
        raise FlowError(f"桌台状态异常! status={status}")
    return desk


# ============================================================
#  步骤: 计时开台
# ============================================================
def open_desk(token, desk_no):
    url = f"{BASE_URL}/merchant-api/store/desk/orders/createClockOpen"
    headers = make_headers(token)
    log.info(f"  计时开台... deskNo={desk_no}")
    data = request_post(url, {"deskNo": desk_no}, headers, "计时开台")
    order_no = data.get("data", {}).get("orderNo") if isinstance(data.get("data"), dict) else data.get("data")
    if not order_no:
        order_no = data.get("data")
    log.info(f"      开台成功! orderNo={order_no}")
    log.info(f"      等待65秒，确保产生至少1分钟计费...")
    time.sleep(65)
    return order_no


# ============================================================
#  步骤: 结账 + 计算金额（返回子订单号和应付金额）
# ============================================================
def checkout_and_calc(token, order_no, golfer_no):
    # 结账
    log.info(f"  结账（closeDesk, close=false）... orderNo={order_no}")
    data = _close_desk(token, order_no, close=False)
    child_order_no = data.get("data") if isinstance(data, dict) else data
    if not child_order_no:
        child_order_no = order_no
    log.info(f"      结账成功! 子订单号={child_order_no}")

    # 计算金额
    url = f"{BASE_URL}/merchant-api/store/desk/orders/pay"
    headers = make_headers(token)
    payload = {"orderNo": child_order_no}
    if golfer_no:
        payload["golferNo"] = golfer_no
    log.info(f"  计算金额（pay）... orderNo={child_order_no}, golferNo={golfer_no or '无'}")
    request_post(url, payload, headers, "计算金额")

    # 获取真实金额
    url2 = f"{BASE_URL}/merchant-api/store/desk/orders/detail"
    payload2 = {"id": child_order_no, "filter": {"storeNo": STORE_NO}}
    data2 = request_post(url2, payload2, headers, "获取金额")
    total_amount = data2.get("data", {}).get("totalAmount", 0)
    log.info(f"      应付金额={total_amount}元")

    return child_order_no, total_amount


# ============================================================
#  步骤: 查询会员并绑定桌台
# ============================================================
def find_and_bind_member(token, desk_no, member_phone):
    headers = make_headers(token)

    # 查询会员
    log.info(f"  查询会员... 手机号={member_phone}")
    url = f"{BASE_URL}/merchant-api/store/golfer/pageV2"
    payload = {
        "storeNo": STORE_NO,
        "pageNo": 1,
        "pageSize": 10,
        "searchName": member_phone,
        "filter": {"storeNo": STORE_NO},
    }
    data = request_post(url, payload, headers, "查询会员")
    golfer_list = data.get("data", {}).get("list", [])
    if not golfer_list:
        raise FlowError(f"未找到手机号={member_phone}的会员")
    golfer_no = golfer_list[0].get("golferNo")
    golfer_name = golfer_list[0].get("golferName")
    balance = golfer_list[0].get("totalBalance", 0)
    log.info(f"      会员: golferNo={golfer_no}, 姓名={golfer_name}, 余额={balance}元")

    # 绑定会员到桌台
    log.info(f"  绑定会员到桌台... deskNo={desk_no}, golferNo={golfer_no}")
    url2 = f"{BASE_URL}/merchant-api/store/desk/addGolfer"
    payload2 = {
        "deskNo": desk_no,
        "golferNoList": [golfer_no],
        "filter": {"storeNo": STORE_NO},
    }
    request_post(url2, payload2, headers, "绑定会员")
    log.info(f"      会员绑定成功!")

    return golfer_no


# ============================================================
#  步骤: 创建支付单
# ============================================================
def create_payment(token, order_no, payment_price, golfer_no):
    url = f"{BASE_URL}/merchant-api/store/desk/orders/payment/create"
    headers = make_headers(token)
    payload = {
        "orderNo": order_no,
        "paymentPrice": payment_price,
        "needPrintBill": False,
    }
    if golfer_no:
        payload["golferNo"] = golfer_no
    log.info(f"  创建支付单... orderNo={order_no}, 金额={payment_price}元")
    data = request_post(url, payload, headers, "创建支付单")
    pay_order_id = data.get("data")
    if isinstance(pay_order_id, dict):
        pay_order_id = pay_order_id.get("payOrderId") or pay_order_id.get("id")
    log.info(f"      支付单创建成功! payOrderId={pay_order_id}")
    return pay_order_id


# ============================================================
#  步骤: 提交支付（余额支付需要 channelExtras）
# ============================================================
def submit_payment(token, pay_order_id, order_no, payment_price, golfer_no, channel_code="czk"):
    url = f"{BASE_URL}/merchant-api/pay/order/submit"
    headers = make_headers(token)
    payload = {
        "id": pay_order_id,
        "channelCode": channel_code,
    }
    if golfer_no:
        extra_obj = {
            "orderType": "桌台订单",
            "givePrice": "0",
            "storeNo": STORE_NO,
            "couponName": "",
            "orderNo": order_no,
            "price": str(payment_price),
            "couponPrice": "0",
            "TfkGivenPrice": "0",
        }
        payload["channelExtras"] = {
            "flow_type": "1",
            "extra": json.dumps(extra_obj, ensure_ascii=False),
            "golfer_no": golfer_no,
            "channelCode": channel_code,
        }
        payload["filter"] = {"storeNo": STORE_NO}

    log.info(f"  提交支付... payOrderId={pay_order_id}, channelCode={channel_code}")
    data = request_post(url, payload, headers, "提交支付", expect_code=200)
    log.info(f"      支付提交成功!")
    return data


# ============================================================
#  步骤: 校验支付结果（查 pay 接口确认支付笔数）
# ============================================================
def verify_no_duplicate(token, child_order_no, expected_amount):
    url = f"{BASE_URL}/merchant-api/store/desk/orders/pay"
    headers = make_headers(token)
    payload = {
        "orderNo": child_order_no,
        "golferNo": "",
        "filter": {"storeNo": STORE_NO},
    }
    log.info(f"  校验支付结果... orderNo={child_order_no}")
    data = request_post(url, payload, headers, "校验支付")
    result = data.get("data", {})

    payment_list = result.get("paymentList", [])
    success_count = sum(1 for p in payment_list if p.get("paymentStatus") == "success")
    total_paid = sum(p.get("paymentPrice", 0) for p in payment_list if p.get("paymentStatus") == "success")

    log.info(f"      支付记录: 共{len(payment_list)}笔, 成功{success_count}笔")
    for p in payment_list:
        log.info(f"        - {p.get('payTypeName')} {p.get('paymentPrice')}元, 状态={p.get('paymentStatusName')}")
    log.info(f"      实付总额={total_paid}元, 应付={expected_amount}元")

    if success_count > 1:
        log.error(f"      ❌ Bug复现! 同一订单有 {success_count} 笔成功支付，累计 {total_paid}元")
        raise FlowError(f"重复收款! {success_count}笔成功支付, 累计{total_paid}元")
    elif success_count == 1 and total_paid > expected_amount:
        log.error(f"      ❌ Bug复现! 单笔支付金额 {total_paid}元 > 应付 {expected_amount}元")
        raise FlowError(f"超额收款! 实付{total_paid}元 > 应付{expected_amount}元")
    else:
        log.info(f"      ✓ 未发生重复收款，支付结果正常")

    return result


# ============================================================
#  多进程 submit worker（模块级函数，multiprocessing 要求可 pickle）
# ============================================================
def _submit_worker(url_submit, payload, headers, fire, result_queue):
    """
    多进程并发 submit worker。
    模拟 JMeter 线程组：每个进程是独立的 HTTP 客户端，
    等待 fire 信号后同时发出请求。
    """
    fire.wait()
    try:
        resp = http_requests.post(url_submit, json=payload, headers=headers, timeout=15, verify=False)
        data = resp.json()
    except Exception as e:
        data = {"code": 0, "msg": str(e)}
    result_queue.put(data)


# ============================================================
#  pytest 测试类
# ============================================================
class TestDuplicatePayment:
    """重复收款 Bug 测试 - 余额支付异常场景（5条用例）"""

    # ---- 公共 setup: 创建完整环境并结账就绪 ----
    def _setup_ready_to_pay(self, auth, cleanup_data):
        """返回 (token, merchant_no, golfer_no, child_order_no, total_amount)"""
        global _case_counter
        _case_counter += 1
        import config as _cfg
        tag = f"{_cfg._SUFFIX}_{_case_counter}"  # 每条用例唯一后缀
        region_name = f"测试区{tag}"
        fee_name = f"测试费{tag}"
        desk_name = f"测试桌台{tag}"

        token, merchant_no = auth

        region_id = create_region(token, merchant_no, name=region_name)
        cleanup_data["region_id"] = region_id
        verify_region(token, name=region_name)

        fee_id = create_fee(token, merchant_no, name=fee_name)
        cleanup_data["fee_id"] = fee_id
        fee_no, fee_id = verify_fee(token, name=fee_name)
        cleanup_data["fee_id"] = fee_id

        desk_id = create_desk(token, verify_region(token, name=region_name), fee_no, name=desk_name, fee_name=fee_name)
        cleanup_data["desk_id"] = desk_id
        desk_no, desk_id = verify_desk(token, name=desk_name)
        cleanup_data["desk_id"] = desk_id
        verify_desk_idle(token, name=desk_name)

        golfer_no = find_and_bind_member(token, desk_no, "13538506002")
        order_no = open_desk(token, desk_no)
        child_order_no, total_amount = checkout_and_calc(token, order_no, golfer_no)

        return token, merchant_no, golfer_no, child_order_no, total_amount

    # ============================================================
    #  用例1: 同一子订单并发 create（同一秒发出两个请求）
    # ============================================================
    def test_01_concurrent_create(self, auth, cleanup_data):
        """
        风险: payment/create 未校验同一子订单是否已有 pay_order
        预期: 第二次 create 应被拒绝，或两条 create 只有一条能 submit 成功
        """
        log.info("=" * 60)
        log.info("  用例1: 并发 create - 同一子订单同一秒两次创建支付单")
        log.info("=" * 60)
        token, _, golfer_no, child_order_no, total_amount = self._setup_ready_to_pay(auth, cleanup_data)

        fire = threading.Event()
        results = {}

        def _create(idx):
            url = f"{BASE_URL}/merchant-api/store/desk/orders/payment/create"
            headers = make_headers(token)
            payload = {"orderNo": child_order_no, "paymentPrice": total_amount,
                       "needPrintBill": False, "golferNo": golfer_no}
            fire.wait()
            data = http_post(url, payload, headers, f"并发create-线程{idx}")
            results[idx] = data
            log.info(f"      线程{idx}: code={data.get('code')}, msg={data.get('msg')}, payOrderId={data.get('data')}")

        t1 = threading.Thread(target=_create, args=(1,))
        t2 = threading.Thread(target=_create, args=(2,))
        t1.start(); t2.start()
        time.sleep(0.1)
        fire.set()
        t1.join(); t2.join()

        success_ids = [r.get("data") for r in results.values() if r.get("code") == 200 and r.get("data")]
        log.info(f"  成功创建 {len(success_ids)} 笔支付单: {success_ids}")

        for pid in success_ids:
            try:
                submit_payment(token, pid, child_order_no, total_amount, golfer_no)
            except Exception as e:
                log.info(f"      submit {pid} 失败(预期内): {e}")

        time.sleep(3)
        verify_no_duplicate(token, child_order_no, total_amount)

    # ============================================================
    #  用例2: 同一 payOrderId 重复 submit（储值卡）
    # ============================================================
    def test_02_double_submit(self, auth, cleanup_data):
        """储值卡(czk)并发 submit - 同一 payOrderId 异步同时提交两次"""
        self._do_concurrent_submit(auth, cleanup_data, channel_code="czk")

    # ============================================================
    #  用例2-tfk: 同一 payOrderId 重复 submit（台费卡）
    # ============================================================
    def test_02_double_submit_tfk(self, auth, cleanup_data):
        """台费卡(tfk)并发 submit - 同一 payOrderId 异步同时提交两次"""
        self._do_concurrent_submit(auth, cleanup_data, channel_code="tfk")

    def _do_concurrent_submit(self, auth, cleanup_data, channel_code="czk"):
        """
        并发 submit 核心逻辑，支持不同支付渠道
        风险: pay/order/submit 未做分布式锁，并发提交同一 payOrderId 导致重复扣款
        预期: 只有一笔成功，另一笔被拒绝，不能重复扣款
        """
        log.info("=" * 60)
        log.info(f"  用例2[{channel_code}]: 并发 submit - 同一 payOrderId 异步同时提交两次")
        log.info("=" * 60)
        token, _, golfer_no, child_order_no, total_amount = self._setup_ready_to_pay(auth, cleanup_data)

        pay_order_id = create_payment(token, child_order_no, total_amount, golfer_no)

        # 用 threading.Event 同步，确保两个请求同时发出
        fire = threading.Event()
        results = [None, None]

        def do_submit(idx):
            fire.wait()  # 等待发令信号
            try:
                submit_payment(token, pay_order_id, child_order_no, total_amount, golfer_no, channel_code)
                log.info(f"      第{idx+1}次 submit 成功 ✅")
                results[idx] = "success"
            except Exception as e:
                log.info(f"      第{idx+1}次 submit 失败: {e}")
                results[idx] = str(e)

        t1 = threading.Thread(target=do_submit, args=(0,), name="submit-1")
        t2 = threading.Thread(target=do_submit, args=(1,), name="submit-2")
        t1.start()
        t2.start()
        fire.set()  # 同时发令
        t1.join()
        t2.join()

        success_count = results.count("success")
        log.info(f"      结果: {success_count} 笔成功, {2 - success_count} 笔失败")
        if success_count >= 2:
            log.error(f"      ⚠️⚠️⚠️ 两次 submit 都成功! 发生重复扣款!")

        time.sleep(3)
        verify_no_duplicate(token, child_order_no, total_amount)

    # ============================================================
    #  用例3: 支付成功后再 create
    # ============================================================
    def test_03_create_after_paid(self, auth, cleanup_data):
        """
        风险: 支付成功后订单状态已变，但 create 未校验订单状态仍允许创建新支付单
        预期: 支付成功后再次 create 应被拒绝
        """
        log.info("=" * 60)
        log.info("  用例3: 支付成功后再 create - 已支付订单能否再创建支付单")
        log.info("=" * 60)
        token, _, golfer_no, child_order_no, total_amount = self._setup_ready_to_pay(auth, cleanup_data)

        # 第1笔: 正常创建+提交+成功
        pay_order_id = create_payment(token, child_order_no, total_amount, golfer_no)
        try:
            submit_payment(token, pay_order_id, child_order_no, total_amount, golfer_no)
            log.info(f"      第1笔支付成功")
        except Exception as e:
            log.info(f"      第1笔支付失败: {e}")

        time.sleep(2)

        # 支付成功后再 create
        try:
            pay_order_id_2 = create_payment(token, child_order_no, total_amount, golfer_no)
            log.info(f"      ⚠️ 支付成功后仍创建成功! payOrderId={pay_order_id_2}")
            # 如果创建成功，尝试提交
            try:
                submit_payment(token, pay_order_id_2, child_order_no, total_amount, golfer_no)
                log.info(f"      ⚠️ 第2笔也提交成功! 可能重复收款")
            except Exception as e:
                log.info(f"      第2笔提交失败(预期内): {e}")
        except Exception as e:
            log.info(f"      支付成功后 create 被拒绝(预期内): {e}")

        time.sleep(3)
        verify_no_duplicate(token, child_order_no, total_amount)

    # ============================================================
    #  用例4: 极短间隔连续 submit（非同一 payOrderId）
    # ============================================================
    def test_04_rapid_submit(self, auth, cleanup_data):
        """
        风险: 两笔不同的 payOrderId，极短间隔连续 submit，第二笔可能绕过状态检查
        预期: 只有第一笔成功，第二笔应被拒绝
        """
        log.info("=" * 60)
        log.info("  用例4: 极短间隔连续 submit - 两笔不同 payOrderId 快速提交")
        log.info("=" * 60)
        token, _, golfer_no, child_order_no, total_amount = self._setup_ready_to_pay(auth, cleanup_data)

        # 创建第1笔支付单
        pay_order_id_1 = create_payment(token, child_order_no, total_amount, golfer_no)

        # 尝试创建第2笔（系统可能拒绝：同一子订单只允许一笔未支付订单）
        pay_order_id_2 = None
        try:
            time.sleep(1)
            pay_order_id_2 = create_payment(token, child_order_no, total_amount, golfer_no)
            log.info(f"  ⚠️ 第2笔支付单也创建成功! {pay_order_id_2}")
        except Exception as e:
            log.info(f"  第2笔 create 被拒绝(预期内): {e}")
            log.info(f"  系统不允许同一子订单存在多笔未支付订单，改为重复 submit 第1笔")

        if pay_order_id_2:
            # 两笔都创建成功，连续快速 submit
            try:
                submit_payment(token, pay_order_id_1, child_order_no, total_amount, golfer_no)
                log.info(f"      第1笔 submit 成功")
            except Exception as e:
                log.info(f"      第1笔 submit 失败: {e}")
            try:
                submit_payment(token, pay_order_id_2, child_order_no, total_amount, golfer_no)
                log.info(f"      ⚠️ 第2笔 submit 也成功! 需校验是否重复扣款")
            except Exception as e:
                log.info(f"      第2笔 submit 失败(预期内): {e}")
        else:
            # 只有1笔支付单，重复 submit 同一个 ID
            try:
                submit_payment(token, pay_order_id_1, child_order_no, total_amount, golfer_no)
                log.info(f"      第1次 submit 成功")
            except Exception as e:
                log.info(f"      第1次 submit 失败: {e}")
            try:
                submit_payment(token, pay_order_id_1, child_order_no, total_amount, golfer_no)
                log.info(f"      ⚠️ 第2次 submit 也成功! 需校验是否重复扣款")
            except Exception as e:
                log.info(f"      第2次 submit 失败(预期内): {e}")

        time.sleep(3)
        verify_no_duplicate(token, child_order_no, total_amount)

    # ============================================================
    #  用例5: 结账未完成就 create（race condition）
    # ============================================================
    def test_05_create_during_checkout(self, auth, cleanup_data):
        """
        风险: closeDesk(close=false) 还未完成时，并发调用 payment/create
        此时订单状态可能仍是1(已开台)，create 可能绕过状态检查
        预期: create 应等待结账完成或被拒绝
        """
        log.info("=" * 60)
        log.info("  用例5: 结账中并发 create - closeDesk 未完成时调用 payment/create")
        log.info("=" * 60)
        token, _, golfer_no, child_order_no_unused, total_amount = self._setup_ready_to_pay(auth, cleanup_data)

        # 重新准备: 再走一遍到结账前
        # 注: _setup_ready_to_pay 已经做了结账，这里直接用结果
        # 我们测试的是 closeDesk 和 create 的并发

        # 用 Event 同步: closeDesk 和 create 同时发出
        fire = threading.Event()
        close_result = {}
        create_result = {}

        def _close():
            url = f"{BASE_URL}/merchant-api/store/desk/orders/closeDesk"
            headers = make_headers(token)
            payload = {"orderNo": child_order_no_unused, "close": False, "filter": {"storeNo": STORE_NO}}
            fire.wait()
            close_result["data"] = http_post(url, payload, headers, "并发closeDesk")

        def _create():
            url = f"{BASE_URL}/merchant-api/store/desk/orders/payment/create"
            headers = make_headers(token)
            payload = {"orderNo": child_order_no_unused, "paymentPrice": total_amount,
                       "needPrintBill": False, "golferNo": golfer_no}
            fire.wait()
            create_result["data"] = http_post(url, payload, headers, "并发create")

        t1 = threading.Thread(target=_close)
        t2 = threading.Thread(target=_create)
        t1.start(); t2.start()
        time.sleep(0.1)
        fire.set()
        t1.join(); t2.join()

        create_code = create_result.get("data", {}).get("code", 0)
        close_code = close_result.get("data", {}).get("code", 0)
        log.info(f"  closeDesk code={close_code}, create code={create_code}")

        if create_code == 200:
            log.info(f"      ⚠️ 结账未完成时 create 成功，需校验是否重复")
            pay_id = create_result["data"].get("data")
            if pay_id:
                try:
                    submit_payment(token, pay_id, child_order_no_unused, total_amount, golfer_no)
                    log.info(f"      ️ submit 也成功!")
                except Exception as e:
                    log.info(f"      submit 失败(预期内): {e}")
        else:
            log.info(f"      ✓ 结账未完成时 create 被拒绝")

        time.sleep(3)
        verify_no_duplicate(token, child_order_no_unused, total_amount)

    # ============================================================
    #  用例6: 双会员余额支付 - A支付 B关闭页面
    # ============================================================
    def test_06_two_golfers_pay_vs_cancel(self, auth, cleanup_data):
        """
        Bug场景: 同一桌台，两个会员都打开支付页面
        A用户点击支付，B用户同一时间关闭支付页面
        预期: 只有A扣款，B不应扣款
        实际Bug: 两个会员都被扣款
        """
        log.info("=" * 60)
        log.info("  用例6: 双会员余额支付 - A支付 + B关闭页面")
        log.info("=" * 60)
        token, _, _, child_order_no, total_amount = self._setup_ready_to_pay(auth, cleanup_data)

        # 查询两个会员
        headers = make_headers(token)
        golfer_nos = []
        for phone in ["15033666201", "13538506002"]:
            url = f"{BASE_URL}/merchant-api/store/golfer/pageV2"
            payload = {"storeNo": STORE_NO, "pageNo": 1, "pageSize": 10,
                       "searchName": phone, "filter": {"storeNo": STORE_NO}}
            data = request_post(url, payload, headers, f"查询会员{phone}")
            g_list = data.get("data", {}).get("list", [])
            if g_list:
                g_no = g_list[0].get("golferNo")
                g_name = g_list[0].get("golferName")
                g_balance = g_list[0].get("totalBalance", 0)
                golfer_nos.append(g_no)
                log.info(f"  会员: {phone} → golferNo={g_no}, 姓名={g_name}, 余额={g_balance}元")
            else:
                log.error(f"  未找到手机号={phone}的会员!")
                raise FlowError(f"未找到会员: {phone}")

        golfer_a, golfer_b = golfer_nos[0], golfer_nos[1]
        log.info(f"  会员A({golfer_a}) 将支付，会员B({golfer_b}) 将关闭页面")

        headers = make_headers(token)
        url_create = f"{BASE_URL}/merchant-api/store/desk/orders/payment/create"
        url_submit = f"{BASE_URL}/merchant-api/pay/order/submit"
        url_cancel = f"{BASE_URL}/merchant-api/store/desk/orders/cancelPay"

        # 第1步: A先创建支付单（串行，避免"点击过快"）
        log.info(f"  第1步: A创建支付单...")
        data_a = http_post(url_create, {
            "orderNo": child_order_no, "paymentPrice": total_amount,
            "needPrintBill": False, "golferNo": golfer_a
        }, headers, "A创建支付单")

        if data_a.get("code") != 200:
            log.error(f"  A创建支付单失败，测试终止")
            return
        pay_data_a = data_a.get("data", {})
        pay_id_a = pay_data_a.get("payOrderId") if isinstance(pay_data_a, dict) else pay_data_a
        log.info(f"      A的payOrderId={pay_id_a}")

        # 间隔1秒
        time.sleep(1)

        # 第2步: B创建支付单（串行）
        log.info(f"  第2步: B创建支付单...")
        data_b = http_post(url_create, {
            "orderNo": child_order_no, "paymentPrice": total_amount,
            "needPrintBill": False, "golferNo": golfer_b
        }, headers, "B创建支付单")

        if data_b.get("code") != 200:
            log.error(f"  B创建支付单失败: {data_b.get('msg')}")
            # B创建失败，只测A单独支付
            log.info(f"  B未生成支付单，直接提交A的支付...")
            extra_obj = {"orderType": "桌台订单", "givePrice": "0", "storeNo": STORE_NO,
                         "couponName": "", "orderNo": child_order_no,
                         "price": str(total_amount), "couponPrice": "0", "TfkGivenPrice": "0"}
            data_sub = http_post(url_submit, {
                "id": pay_id_a, "channelCode": "czk",
                "channelExtras": {"flow_type": "1",
                    "extra": json.dumps(extra_obj, ensure_ascii=False),
                    "golfer_no": golfer_a, "channelCode": "czk"},
                "filter": {"storeNo": STORE_NO}
            }, headers, "A单独submit")
            time.sleep(3)
            _verify_two_golfers(token, child_order_no, ["15033666201", "13538506002"])
            return

        pay_data_b = data_b.get("data", {})
        pay_id_b = pay_data_b.get("payOrderId") if isinstance(pay_data_b, dict) else pay_data_b
        log.info(f"      B的payOrderId={pay_id_b}")

        # 第3步: A提交支付 + B关闭支付页面（并行）
        log.info(f"  第3步: A提交支付 + B关闭页面（并行）...")
        fire = threading.Event()
        result_a = {}
        result_b = {}

        def _a_submit():
            extra_obj = {"orderType": "桌台订单", "givePrice": "0", "storeNo": STORE_NO,
                         "couponName": "", "orderNo": child_order_no,
                         "price": str(total_amount), "couponPrice": "0", "TfkGivenPrice": "0"}
            payload = {
                "id": pay_id_a, "channelCode": "czk",
                "channelExtras": {"flow_type": "1",
                    "extra": json.dumps(extra_obj, ensure_ascii=False),
                    "golfer_no": golfer_a, "channelCode": "czk"},
                "filter": {"storeNo": STORE_NO}
            }
            fire.wait()
            data = http_post(url_submit, payload, headers, "A提交支付")
            result_a["submit"] = data

        def _b_cancel():
            fire.wait()
            data = http_post(url_cancel, {
                "orderNo": child_order_no, "filter": {"storeNo": STORE_NO}
            }, headers, "B关闭页面")
            result_b["cancel"] = data

        t1 = threading.Thread(target=_a_submit)
        t2 = threading.Thread(target=_b_cancel)
        t1.start(); t2.start()
        time.sleep(0.1)
        fire.set()
        t1.join(); t2.join()

        log.info(f"  A结果: {result_a}")
        log.info(f"  B结果: {result_b}")

        time.sleep(3)
        _verify_two_golfers(token, child_order_no, ["15033666201", "13538506002"])


    # ============================================================
    #  用例7: 双会员高并发submit - 检测同一payOrderId重复扣款
    def test_07_two_golfers_concurrent_submit(self, auth, cleanup_data):
        log.info("=" * 60)
        log.info("  用例7: 双会员高并发submit - 检测余额异常扣款")
        log.info("=" * 60)

        global _case_counter
        _case_counter += 1
        import config as _cfg
        tag = f"{_cfg._SUFFIX}_{_case_counter}"
        region_name = f"测试区{tag}"
        fee_name = f"测试费{tag}"
        desk_name = f"测试桌台{tag}"

        token, merchant_no = auth
        region_id = create_region(token, merchant_no, name=region_name)
        cleanup_data["region_id"] = region_id
        verify_region(token, name=region_name)

        fee_id = create_fee(token, merchant_no, name=fee_name)
        cleanup_data["fee_id"] = fee_id
        fee_no, fee_id = verify_fee(token, name=fee_name)
        cleanup_data["fee_id"] = fee_id

        desk_id = create_desk(token, verify_region(token, name=region_name), fee_no, name=desk_name, fee_name=fee_name)
        cleanup_data["desk_id"] = desk_id
        desk_no, desk_id = verify_desk(token, name=desk_name)
        cleanup_data["desk_id"] = desk_id
        verify_desk_idle(token, name=desk_name)

        headers = make_headers(token)
        golfer_info = {}
        for phone in ["13538227451", "13538506002"]:
            url = f"{BASE_URL}/merchant-api/store/golfer/pageV2"
            payload = {"storeNo": STORE_NO, "pageNo": 1, "pageSize": 10,
                       "searchName": phone, "filter": {"storeNo": STORE_NO}}
            data = request_post(url, payload, headers, f"查询会员{phone}")
            g_list = data.get("data", {}).get("list", [])
            if not g_list:
                raise FlowError(f"未找到手机号={phone}的会员")
            g = g_list[0]
            golfer_info[phone] = {
                "golferNo": g.get("golferNo"),
                "name": g.get("golferName"),
                "balance_before": g.get("totalBalance", 0),
            }
            log.info(f"  会员{phone}: golferNo={g.get('golferNo')}, "
                     f"姓名={g.get('golferName')}, 初始余额={g.get('totalBalance', 0)}元")

        golfer_no_list = [golfer_info[p]["golferNo"] for p in golfer_info]
        url_bind = f"{BASE_URL}/merchant-api/store/desk/addGolfer"
        request_post(url_bind, {"deskNo": desk_no, "golferNoList": golfer_no_list,
                                "filter": {"storeNo": STORE_NO}}, headers, "绑定两个会员")
        log.info(f"  两个会员已绑定到桌台: {golfer_no_list}")

        order_no = open_desk(token, desk_no)
        child_order_no, total_amount = checkout_and_calc(token, order_no, golfer_no_list[0])

        golfer_a = golfer_info["13538506002"]["golferNo"]
        golfer_b = golfer_info["13538506002"]["golferNo"]
        balance_a_before = golfer_info["13538506002"]["balance_before"]
        balance_b_before = golfer_info["13538506002"]["balance_before"]

        log.info(f"  应付金额={total_amount}元")
        log.info(f"  会员A初始余额={balance_a_before}元, 会员B初始余额={balance_b_before}元")

        url_submit = f"{BASE_URL}/merchant-api/pay/order/submit"
        pay_order_id = create_payment(token, child_order_no, total_amount, golfer_no=None)
        log.info(f"  payOrderId={pay_order_id}")

        # ---- 多进程并发 submit（模拟 JMeter 线程组） ----
        # 构造统一的请求 payload（5个进程完全一致）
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
        submit_payload = {
            "id": pay_order_id,
            "channelCode": "tfk",
            "channelExtras": {
                "flow_type": "1",
                "extra": json.dumps(extra_obj, ensure_ascii=False),
                "golfer_no": golfer_a,
                "channelCode": "tfk",
            },
            "filter": {"storeNo": STORE_NO},
        }

        CONCURRENCY = 5  # 并发数
        fire = multiprocessing.Event()
        result_queue = multiprocessing.Queue()
        processes = []

        log.info(f"  启动 {CONCURRENCY} 个进程，payload 完全一致...")
        for i in range(CONCURRENCY):
            p = multiprocessing.Process(
                target=_submit_worker,
                args=(url_submit, submit_payload, headers, fire, result_queue),
                name=f"submit-{i+1}",
            )
            processes.append(p)

        # 先启动所有进程（此时都阻塞在 fire.wait()）
        for p in processes:
            p.start()

        # 确认所有进程都已就绪
        time.sleep(0.5)

        log.info(f"  发令！{CONCURRENCY} 个进程同时发出 submit 请求...")
        fire.set()  # 同一时刻释放所有进程

        # 等待所有进程完成
        for p in processes:
            p.join(timeout=30)

        # 收集结果
        results = []
        while not result_queue.empty():
            results.append(result_queue.get())

        success_count = sum(1 for r in results if r.get("code") == 200)
        fail_count = len(results) - success_count
        log.info(f"  结果: 成功{success_count}次, 失败{fail_count}次, 总计{len(results)}次")
        for idx, r in enumerate(results):
            log.info(f"    [{idx+1}] code={r.get('code')}, msg={r.get('msg')}")

        # 等待服务端处理完成
        time.sleep(3)

        # 校验支付记录
        url_pay = f"{BASE_URL}/merchant-api/store/desk/orders/pay"
        pay_data = request_post(url_pay, {"orderNo": child_order_no, "golferNo": "",
                                           "filter": {"storeNo": STORE_NO}}, headers, "校验支付记录")
        payment_list = pay_data.get("data", {}).get("paymentList", [])
        success_pays = [p for p in payment_list if p.get("paymentStatus") == "success"]
        log.info(f"  支付记录: 共{len(payment_list)}笔, 成功{len(success_pays)}笔")
        for p in success_pays:
            log.info(f"    - {p.get('payTypeName')} {p.get('paymentPrice')}元, golferNo={p.get('golferNo')}")

        # 校验余额
        balance_a_after = _get_member_balance(token, headers, "13538227451", "会员A")
        balance_b_after = _get_member_balance(token, headers, "13538506002", "会员B")
        deducted_a = round(balance_a_before - balance_a_after, 2) if balance_a_after is not None else 0
        deducted_b = round(balance_b_before - balance_b_after, 2) if balance_b_after is not None else 0
        total_deducted = round(deducted_a + deducted_b, 2)
        log.info(f"  余额变动:")
        log.info(f"    A: {balance_a_before} -> {balance_a_after}, 扣减={deducted_a}元")
        log.info(f"    B: {balance_b_before} -> {balance_b_after}, 扣减={deducted_b}元")
        log.info(f"    总扣款={total_deducted}元, 应付={round(total_amount, 2)}元")

        bug_found = False
        if len(success_pays) > 1:
            log.error(f"  ❌ Bug复现! 支付记录有{len(success_pays)}笔成功!")
            bug_found = True
        elif success_count > 1:
            log.error(f"  ❌ Bug复现! submit 成功{success_count}次!")
            bug_found = True

        if bug_found:
            raise FlowError("并发扣款Bug复现!")
        else:
            log.info(f"  ✓ 正常: 支付记录{len(success_pays)}笔, submit成功{success_count}次")


def _get_member_balance(token, headers, search_name, label=""):
    """通过手机号查询会员余额，返回 totalBalance"""
    url = f"{BASE_URL}/merchant-api/store/golfer/pageV2"
    payload = {"storeNo": STORE_NO, "pageNo": 1, "pageSize": 10,
               "searchName": search_name, "filter": {"storeNo": STORE_NO}}
    data = request_post(url, payload, headers, f"查余额{label or search_name}")
    g_list = data.get("data", {}).get("list", [])
    if not g_list:
        log.error(f"      未找到会员: {search_name}")
        return None
    g = g_list[0]
    balance = g.get("totalBalance", 0)
    desk_balance = g.get("deskBalance", 0)
    log.info(f"      {label or search_name}: 总余额={balance}元, 台费卡={desk_balance}元")
    return balance


def _verify_two_golfers(token, child_order_no, phones=None):
    """校验双会员支付结果（支付记录 + 余额）"""
    headers = make_headers(token)

    # 查支付记录
    url = f"{BASE_URL}/merchant-api/store/desk/orders/pay"
    payload = {"orderNo": child_order_no, "golferNo": "", "filter": {"storeNo": STORE_NO}}
    data = request_post(url, payload, headers, "校验支付")
    result = data.get("data", {})
    payment_list = result.get("paymentList", [])
    success_count = sum(1 for p in payment_list if p.get("paymentStatus") == "success")
    total_paid = sum(p.get("paymentPrice", 0) for p in payment_list if p.get("paymentStatus") == "success")

    log.info(f"      支付记录: 共{len(payment_list)}笔, 成功{success_count}笔, 实付总额={total_paid}元")
    for p in payment_list:
        log.info(f"        - {p.get('payTypeName')} {p.get('paymentPrice')}元, "
                 f"状态={p.get('paymentStatusName')}")

    if success_count > 1:
        log.error(f"       ⚠️ 支付记录异常: {success_count}笔成功支付")
    else:
        log.info(f"      ✓ 支付记录正常: {success_count}笔成功")
