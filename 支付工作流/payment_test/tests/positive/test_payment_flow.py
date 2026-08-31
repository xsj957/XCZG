# -*- coding: utf-8 -*-
"""
支付业务流程自动化测试 - pytest 模式

业务流程:
  登录 → 新增区域 → 查询校验区域 → 新增台费 → 查询校验台费
  → 新增桌台 → 查询校验桌台 → listV3校验桌台空闲
  → 计时开台 → 订单详情(detail) → 查询支付(needPay) → 结账(closeDesk)
  → 计算金额(pay) → 创建支付单 → 提交支付
  → 支付后校验(pay) → 关闭支付会话(cancelPay) → 最终详情校验(detail)
  → 清理数据(删除桌台 → 删除台费 → 删除区域)
"""

import json
import time
import pytest

from config import *
from log_config import log
from utils import make_headers, request_post, find_by_name, log_payment_info


# ============================================================
#  自定义异常
# ============================================================
class FlowError(Exception):
    """测试流程异常"""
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
#  步骤 2: 新增区域
# ============================================================
def step2_create_region(token, merchant_no):
    url = f"{BASE_URL}/merchant-api/store/desk/region/create"
    headers = make_headers(token)
    payload = {
        "regionName": REGION_NAME,
        "regionSort": REGION_SORT,
        "regionStatus": REGION_STATUS,
        "regionType": REGION_TYPE,
        "storeNo": STORE_NO,
        "merchantNo": merchant_no,
    }
    log.info(f"[2/18] 新增区域... 名称: {REGION_NAME}")
    data = request_post(url, payload, headers, "新增区域")
    region_id = data.get("data")
    log.info(f"      区域创建成功! ID={region_id}")
    return region_id


# ============================================================
#  步骤 3: 查询区域列表，校验添加成功
# ============================================================
def step3_verify_region(token):
    url = f"{BASE_URL}/merchant-api/store/desk/region/list"
    headers = make_headers(token)

    log.info(f"[3/18] 查询区域列表，校验区域添加成功...")
    data = request_post(url, {}, headers, "查询区域")

    region_list = data.get("data", [])
    region = find_by_name(region_list, "regionName", REGION_NAME)

    if not region:
        raise FlowError(f"未找到区域: {REGION_NAME}")

    region_no = region.get("regionNo", "")
    log.info(f"      区域校验通过! ID={region.get('id')}, regionNo={region_no}, "
             f"名称={region.get('regionName')}")
    return region_no


# ============================================================
#  步骤 4: 新增台费
# ============================================================
def step4_create_fee(token, merchant_no):
    url = f"{BASE_URL}/merchant-api/store/desk/fee/create"
    headers = make_headers(token)
    payload = {
        "feeStatus": "1",
        "feePrice": FEE_PRICE,
        "maxPauseTime": MAX_PAUSE_TIME,
        "minTime": MIN_TIME,
        "feeName": FEE_NAME,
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
    log.info(f"[4/18] 新增台费... 名称: {FEE_NAME}, 价格: {FEE_PRICE}元/{FEE_TIME}分钟")
    data = request_post(url, payload, headers, "新增台费")
    fee_id = data.get("data")
    log.info(f"      台费创建成功! ID={fee_id}")
    return fee_id


# ============================================================
#  步骤 5: 查询台费列表，校验添加成功
# ============================================================
def step5_verify_fee(token):
    url = f"{BASE_URL}/merchant-api/store/desk/fee/page"
    headers = make_headers(token)
    payload = {
        "filter": {"storeNo": STORE_NO},
        "pageNo": 1,
        "pageSize": 10,
    }
    log.info(f"[5/18] 查询台费列表，校验台费添加成功...")
    data = request_post(url, payload, headers, "查询台费")

    fee_list = data.get("data", {}).get("list", [])
    fee = find_by_name(fee_list, "feeName", FEE_NAME)

    if not fee:
        raise FlowError(f"未找到台费: {FEE_NAME}")

    fee_no = fee.get("feeNo", "")
    fee_id = fee.get("id")
    log.info(f"      台费校验通过! ID={fee_id}, feeNo={fee_no}, "
             f"名称={fee.get('feeName')}, 状态={fee.get('feeStatusName')}")
    return fee_no, fee_id


# ============================================================
#  步骤 6: 新增桌台
# ============================================================
def step6_create_desk(token, region_no, fee_no):
    url = f"{BASE_URL}/merchant-api/store/desk/create"
    headers = make_headers(token)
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
        "deskName": DESK_NAME,
        "isOrder": IS_ORDER,
        "isStand": IS_STAND,
        "activeKey": ACTIVE_KEY,
        "powerfulDevice": {},
        "canBalance": CAN_BALANCE,
        "feeFeeName": FEE_NAME,
        "isReserve": IS_RESERVE,
        "filter": {"storeNo": STORE_NO},
    }
    log.info(f"[6/18] 新增桌台... 名称: {DESK_NAME}, 区域: {region_no}, 台费: {fee_no}")
    data = request_post(url, payload, headers, "新增桌台")
    desk_id = data.get("data")
    log.info(f"      桌台创建成功! ID={desk_id}")
    return desk_id


# ============================================================
#  步骤 7: 查询桌台列表，校验添加成功
# ============================================================
def step7_verify_desk(token):
    url = f"{BASE_URL}/merchant-api/store/desk/list"
    headers = make_headers(token)
    payload = {
        "filter": {"storeNo": STORE_NO, "deskName": DESK_NAME},
        "op": {"deskName": "LIKE"},
    }
    log.info(f"[7/18] 查询桌台列表，校验桌台添加成功...")
    data = request_post(url, payload, headers, "查询桌台")

    desk_list = data.get("data", [])
    desk = find_by_name(desk_list, "deskName", DESK_NAME)

    if not desk:
        raise FlowError(f"未找到桌台: {DESK_NAME}")

    desk_no = desk.get("deskNo", "")
    desk_id = desk.get("id")
    log.info(f"      桌台校验通过! ID={desk_id}, deskNo={desk_no}, "
             f"名称={desk.get('deskName')}, 状态={desk.get('deskStatusName')}")
    time.sleep(10)
    return desk_no, desk_id


# ============================================================
#  步骤 8: listV3 校验桌台状态为空闲
# ============================================================
def step8_verify_desk_idle(token, desk_name):
    url = f"{BASE_URL}/merchant-api/store/desk/listV3"
    headers = make_headers(token)
    payload = {
        "filter": {"storeNo": STORE_NO},
        "storeNo": STORE_NO,
        "statusList": [1, 2, 3, 5],
    }
    log.info(f"[8/18] listV3 校验桌台状态...")
    data = request_post(url, payload, headers, "listV3")

    desk_list = data.get("data", [])
    for item in desk_list:
        log.debug(f"      桌台: {item['deskName']}, 状态={item.get('deskStatusName')}")

    desk = find_by_name(desk_list, "deskName", desk_name)
    if not desk:
        raise FlowError(f"listV3 中未找到桌台: {desk_name}")

    status = desk.get("deskStatus")
    status_name = desk.get("deskStatusName", "")
    order_no = desk.get("orderNo")

    if status == "3":
        log.info(f"      桌台状态校验通过! 状态={status}({status_name}), 空闲无订单")
    elif status == "2":
        log.info(f"      桌台已开台! 状态={status}({status_name}), orderNo={order_no}")
        log.info(f"      -> 先执行关台操作...")
        _close_desk(token, order_no)
        time.sleep(2)
        data2 = request_post(url, payload, headers, "listV3重查")
        desk2 = find_by_name(data2.get("data", []), "deskName", desk_name)
        if desk2 and desk2.get("deskStatus") == "3":
            log.info(f"      关台后重新校验通过! 状态=3(关闭), 空闲")
        else:
            raise FlowError("关台后状态仍异常!")
    else:
        raise FlowError(f"桌台状态异常! status={status}, statusName={status_name}")

    return desk


# ============================================================
#  步骤 9: 计时开台
# ============================================================
def step9_open_desk(token, desk_no):
    url = f"{BASE_URL}/merchant-api/store/desk/orders/createClockOpen"
    headers = make_headers(token)
    payload = {"deskNo": desk_no}

    log.info(f"[9/18] 计时开台... deskNo={desk_no}")
    data = request_post(url, payload, headers, "计时开台")

    order_no = data.get("data", {}).get("orderNo") if isinstance(data.get("data"), dict) else data.get("data")
    if not order_no:
        order_no = data.get("data")
    log.info(f"      开台成功! orderNo={order_no}")
    log.info(f"      等待65秒，确保产生至少1分钟计费...")
    time.sleep(65)
    return order_no


# ============================================================
#  步骤 10: 获取订单详情（detail）
# ============================================================
def step10_order_detail(token, order_no):
    url = f"{BASE_URL}/merchant-api/store/desk/orders/detail"
    headers = make_headers(token)
    payload = {
        "id": order_no,
        "filter": {"storeNo": STORE_NO},
    }
    log.info(f"[10/18] 获取订单详情（detail）... orderNo={order_no}")
    data = request_post(url, payload, headers, "订单详情")
    detail = data.get("data", {})
    log.info(f"      总额={detail.get('totalAmount', 0)}元, "
             f"台费={detail.get('feePrice', 0)}元, "
             f"商品={detail.get('productPrice', 0)}元, "
             f"服务={detail.get('servePrice', 0)}元")
    log.info(f"      桌台状态={detail.get('deskStatus', '')}({detail.get('statusName', '')})")
    return detail


# ============================================================
#  步骤 11: 查询是否需要支付（needPay）
# ============================================================
def step11_need_pay(token, order_no, merchant_no):
    url = f"{BASE_URL}/merchant-api/store/desk/needPay"
    headers = make_headers(token)
    payload = {
        "merchantNo": merchant_no,
        "orderNo": order_no,
        "filter": {"storeNo": STORE_NO},
    }
    log.info(f"[11/18] 查询是否需要支付（needPay）... orderNo={order_no}")
    data = request_post(url, payload, headers, "needPay")
    pay_info = data.get("data", {})
    log.info(f"      needPay={pay_info.get('needPay', False)}, "
             f"应付金额={pay_info.get('totalAmount', 0)}元")
    return pay_info


# ============================================================
#  步骤 12: 结账（closeDesk, close=false）
# ============================================================
def step12_checkout(token, order_no):
    log.info(f"[12/18] 结账（closeDesk, close=false）... orderNo={order_no}")
    data = _close_desk(token, order_no, close=False)
    child_order_no = data.get("data") if isinstance(data, dict) else data
    if child_order_no:
        log.info(f"      结账成功! 子订单号={child_order_no}")
    else:
        log.info(f"      结账成功! (无子订单号，使用原订单号)")
        child_order_no = order_no
    return child_order_no


# ============================================================
#  步骤 13: 计算金额（pay）
# ============================================================
def step13_calculate_pay(token, order_no, golfer_no=None):
    url = f"{BASE_URL}/merchant-api/store/desk/orders/pay"
    headers = make_headers(token)
    payload = {"orderNo": order_no}
    if golfer_no:
        payload["golferNo"] = golfer_no
    log.info(f"[13/18] 计算金额（pay）... orderNo={order_no}, golferNo={golfer_no or '无'}")
    data = request_post(url, payload, headers, "计算金额")
    log.info(f"      计算金额成功!")
    return data


# ============================================================
#  步骤 14: 创建支付单
# ============================================================
def step14_create_payment(token, order_no, payment_price, golfer_no=None):
    url = f"{BASE_URL}/merchant-api/store/desk/orders/payment/create"
    headers = make_headers(token)
    payload = {
        "orderNo": order_no,
        "paymentPrice": payment_price,
        "needPrintBill": False,
    }
    if golfer_no:
        payload["golferNo"] = golfer_no
    log.info(f"[14/18] 创建支付单... orderNo={order_no}, 金额={payment_price}元, golferNo={golfer_no or '无'}")
    time.sleep(2)  # 防止连续创建被限流
    data = request_post(url, payload, headers, "创建支付单")
    pay_order_id = data.get("data")
    if isinstance(pay_order_id, dict):
        pay_order_id = pay_order_id.get("payOrderId") or pay_order_id.get("id")
    log.info(f"      支付单创建成功! payOrderId={pay_order_id}")
    return pay_order_id


# ============================================================
#  步骤 15: 提交支付订单
# ============================================================
def step15_submit_payment(token, pay_order_id, channel_code, golfer_no=None, order_no=None, payment_price=None):
    url = f"{BASE_URL}/merchant-api/pay/order/submit"
    headers = make_headers(token)
    payload = {
        "id": pay_order_id,
        "channelCode": channel_code,
    }

    # 余额支付需要 channelExtras
    if golfer_no and channel_code == "czk":
        extra_obj = {
            "orderType": "桌台订单",
            "givePrice": "0",
            "storeNo": STORE_NO,
            "couponName": "",
            "orderNo": order_no or "",
            "price": str(payment_price or 0),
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

    log.info(f"[15/18] 提交支付... payOrderId={pay_order_id}, channelCode={channel_code}, golferNo={golfer_no or '无'}")
    data = request_post(url, payload, headers, "提交支付")
    log.info(f"      支付提交成功!")
    return data


# ============================================================
#  步骤 16: 支付后校验（pay，获取支付结果）
# ============================================================
def step16_pay_verify(token, child_order_no):
    url = f"{BASE_URL}/merchant-api/store/desk/orders/pay"
    headers = make_headers(token)
    payload = {
        "orderNo": child_order_no,
        "golferNo": "",
        "filter": {"storeNo": STORE_NO},
    }
    log.info(f"[16/18] 支付后校验（pay）... orderNo={child_order_no}")
    data = request_post(url, payload, headers, "支付后pay")
    pay_result = data.get("data", {})

    # 记录核心支付信息
    log_payment_info(pay_result, prefix="  支付后校验: ")

    desk_status = pay_result.get("deskStatus", "")
    if desk_status == "3":
        log.info(f"      ✓ 桌台已自动关闭! deskStatus=3")
    else:
        raise FlowError(f"桌台未关闭! deskStatus={desk_status}")
    return pay_result


# ============================================================
#  步骤 17: 关闭支付会话（cancelPay）
# ============================================================
def step17_cancel_pay(token, child_order_no):
    url = f"{BASE_URL}/merchant-api/store/desk/orders/cancelPay"
    headers = make_headers(token)
    payload = {
        "orderNo": child_order_no,
        "filter": {"storeNo": STORE_NO},
    }
    log.info(f"[17/18] 关闭支付会话（cancelPay）... orderNo={child_order_no}")
    data = request_post(url, payload, headers, "cancelPay")
    log.info(f"      支付会话已关闭!")
    return data


# ============================================================
#  步骤 18: 最终详情校验（detail，查父订单）
# ============================================================
def step18_final_detail(token, order_no):
    url = f"{BASE_URL}/merchant-api/store/desk/orders/detail"
    headers = make_headers(token)
    payload = {
        "id": order_no,
        "filter": {"storeNo": STORE_NO},
    }
    log.info(f"[18/18] 最终详情校验（detail）... orderNo={order_no}")
    data = request_post(url, payload, headers, "最终detail")
    detail = data.get("data", {})

    # 记录核心支付信息
    log_payment_info(detail, prefix="  最终校验: ")

    desk_status = detail.get("deskStatus", "")
    if desk_status == "3":
        log.info(f"      ✓ 父订单桌台已关闭! deskStatus=3")
    else:
        raise FlowError(f"父订单桌台状态异常! deskStatus={desk_status}")
    return detail


# ============================================================
#  pytest 测试类
# ============================================================
class TestPaymentFlow:
    """支付业务流程自动化测试"""

    @pytest.mark.parametrize("channel_code,channel_name,member_phone", PAYMENT_CHANNELS)
    def test_full_payment_flow(self, auth, cleanup_data, channel_code, channel_name, member_phone):
        """
        完整支付流程测试:
        登录 → 区域 → 台费 → 桌台 → 开台 → detail → needPay → 结账
        → pay → 创建支付单 → 提交支付 → 支付后校验 → cancelPay → 最终detail
        """
        token, merchant_no = auth
        golfer_no = None

        log.info("=" * 60)
        log.info(f"   支付业务流程自动化测试 [支付方式: {channel_name} ({channel_code})]")
        if member_phone:
            log.info(f"   会员手机号: {member_phone} → 开台前需绑定会员到桌台")
        log.info("   流程: 登录 → 区域 → 台费 → 桌台 → 开台 → detail → needPay"
                 " → 结账 → pay → 支付 → 校验 → 验证关闭")
        log.info("=" * 60)

        # Step 2: 新增区域
        region_id = step2_create_region(token, merchant_no)
        cleanup_data["region_id"] = region_id

        # Step 3: 查询校验区域
        region_no = step3_verify_region(token)

        # Step 4: 新增台费
        fee_id = step4_create_fee(token, merchant_no)
        cleanup_data["fee_id"] = fee_id

        # Step 5: 查询校验台费
        fee_no, fee_id = step5_verify_fee(token)
        cleanup_data["fee_id"] = fee_id

        # Step 6: 新增桌台
        desk_id = step6_create_desk(token, region_no, fee_no)
        cleanup_data["desk_id"] = desk_id

        # Step 7: 查询校验桌台
        desk_no, desk_id = step7_verify_desk(token)
        cleanup_data["desk_id"] = desk_id

        # Step 8: listV3 校验桌台空闲
        step8_verify_desk_idle(token, DESK_NAME)

        # --- 余额支付: 开台前绑定会员 ---
        if member_phone:
            log.info(f"[8.1] 查询会员... 手机号={member_phone}")
            url = f"{BASE_URL}/merchant-api/store/golfer/pageV2"
            headers = make_headers(token)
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

            log.info(f"[8.2] 绑定会员到桌台... deskNo={desk_no}, golferNo={golfer_no}")
            url = f"{BASE_URL}/merchant-api/store/desk/addGolfer"
            payload = {
                "deskNo": desk_no,
                "golferNoList": [golfer_no],
                "filter": {"storeNo": STORE_NO},
            }
            request_post(url, payload, headers, "绑定会员")
            log.info(f"      会员绑定成功!")
        else:
            log.info(f"[8.1] 非余额支付，跳过会员绑定")
        # --- 会员绑定结束 ---

        # Step 9: 计时开台
        order_no = step9_open_desk(token, desk_no)

        # Step 10: 获取订单详情 → 真实应付金额
        detail = step10_order_detail(token, order_no)
        total_amount = detail.get("totalAmount", 0)

        # Step 11: 查询是否需要支付
        step11_need_pay(token, order_no, merchant_no)

        # Step 12: 结账 → 订单状态 1→2
        child_order_no = step12_checkout(token, order_no)

        # Step 13: 计算金额
        step13_calculate_pay(token, child_order_no, golfer_no)

        # Step 14: 创建支付单（真实金额）
        pay_order_id = step14_create_payment(token, child_order_no, total_amount, golfer_no)

        # Step 15: 提交支付
        step15_submit_payment(token, pay_order_id, channel_code, golfer_no, child_order_no, total_amount)

        # 等待支付回调处理
        log.info("      等待支付处理...")
        time.sleep(3)

        # Step 16: 支付后校验
        step16_pay_verify(token, child_order_no)

        # Step 17: 关闭支付会话
        step17_cancel_pay(token, child_order_no)

        # Step 18: 最终详情校验
        step18_final_detail(token, order_no)

        log.info("=" * 60)
        log.info("   支付业务流程测试全部通过!")
        log.info("=" * 60)
