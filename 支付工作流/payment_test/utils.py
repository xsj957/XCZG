# -*- coding: utf-8 -*-
"""
支付业务流程自动化测试 - 工具函数
"""

import json
import warnings
import requests
from urllib3.exceptions import InsecureRequestWarning

# 测试环境：关闭 SSL 验证警告（本地代理会替换证书）
warnings.filterwarnings("ignore", category=InsecureRequestWarning)
requests.packages.urllib3.disable_warnings(InsecureRequestWarning)

from log_config import log


def make_headers(access_token):
    """构造带 token 的请求头"""
    return {
        "Authorization": access_token,
        "Content-Type": "application/json",
    }


def request_post(url, payload, headers, action_name, expect_code=200):
    """
    统一 POST 请求，返回响应 JSON；失败时记录日志并抛异常。
    """
    log.info(f"[{action_name}] 请求地址: {url}")
    log.debug(f"[{action_name}] 请求参数: {json.dumps(payload, ensure_ascii=False, indent=2)}")

    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=15, verify=False)
        data = resp.json()
    except requests.exceptions.RequestException as e:
        log.error(f"[{action_name}] 请求异常: {e}")
        raise

    code = data.get("code")
    msg = data.get("msg", "")
    log.info(f"[{action_name}] 响应 code={code}, msg={msg}")

    if code != expect_code:
        log.error(f"[{action_name}] 失败! 期望 code={expect_code}, 实际 code={code}")
        log.error(f"[{action_name}] 完整响应: {json.dumps(data, ensure_ascii=False, indent=2)}")
        raise RuntimeError(f"[{action_name}] 失败! code={code}, msg={msg}")

    return data


def find_by_name(item_list, name_field, target_name):
    """在列表中按名称字段查找目标项"""
    for item in item_list:
        if item.get(name_field) == target_name:
            return item
    return None


def log_payment_info(detail, prefix=""):
    """记录支付相关的核心字段"""
    if not detail:
        return
    log.info(f"{prefix}订单号={detail.get('orderNo', 'N/A')}")
    log.info(f"{prefix}桌台状态={detail.get('deskStatus', 'N/A')}({detail.get('statusName', 'N/A')})")
    log.info(f"{prefix}订单总额={detail.get('totalAmount', 0)}元")
    log.info(f"{prefix}台费={detail.get('feePrice', 0)}元")
    log.info(f"{prefix}商品={detail.get('productPrice', 0)}元")
    log.info(f"{prefix}服务={detail.get('servePrice', 0)}元")
    log.info(f"{prefix}实付金额={detail.get('actualPayMoney', 0)}元")
    log.info(f"{prefix}已收金额={detail.get('receivePayMoney', 0)}元")
    log.info(f"{prefix}未付金额={detail.get('noPayMoney', 0)}元")

    # 支付记录
    payment_list = detail.get("paymentList", [])
    if payment_list:
        log.info(f"{prefix}支付记录: 共{len(payment_list)}笔")
        for p in payment_list:
            log.info(f"{prefix}  - {p.get('payTypeName', 'N/A')} {p.get('paymentPrice', 0)}元, "
                     f"状态={p.get('paymentStatusName', 'N/A')}, "
                     f"payOrderId={p.get('payOrderId', 'N/A')}")

    # 子订单关联
    relations = detail.get("ordersRelations", [])
    if relations:
        log.info(f"{prefix}关联子订单: {len(relations)}个")
        for r in relations:
            log.info(f"{prefix}  - {r.get('orderNo', 'N/A')}, 状态={r.get('status', 'N/A')}")

    # 已支付子订单
    paid = detail.get("paidOrderNos", [])
    if paid:
        log.info(f"{prefix}已支付子订单: {paid}")

    # 计费时长
    fee_time = detail.get("totalFeeTimeMinutes", 0)
    if fee_time:
        log.info(f"{prefix}总计费时长={fee_time}分钟")

    # 台费明细
    fee_list = detail.get("feeList", [])
    if fee_list:
        log.info(f"{prefix}台费明细: 共{len(fee_list)}条")
        for f in fee_list:
            log.info(f"{prefix}  - 时长={f.get('feeTimeMinute', 0)}分钟, "
                     f"金额={f.get('feePrice', 0)}元, "
                     f"规则={f.get('segmentRule', 'N/A')}")
