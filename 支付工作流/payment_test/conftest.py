# -*- coding: utf-8 -*-
"""
pytest 全局配置 - 登录 fixture + 数据清理 + 日志切换
"""

import pytest

from config import *
from log_config import log, switch_log_file
from utils import make_headers, request_post


@pytest.fixture(scope="function", autouse=True)
def per_test_log(request):
    """每条用例自动切换独立日志文件"""
    switch_log_file(request.node.name)


@pytest.fixture(scope="session")
def auth():
    """全局前置：登录获取 token 和 merchantNo（整个会话只登录一次）"""
    url = f"{BASE_URL}/merchant-api/system/auth/login"
    payload = {
        "username": USERNAME,
        "password": PASSWORD,
        # "captchaVerification": "",
        # "socialCode": "",
        # "socialState": "",
        # "socialType": None,
    }

    log.info("[1/18] 登录...")
    data = request_post(url, payload, {}, "登录")

    token = data["data"]["accessToken"]
    merchant_no = data["data"].get("merchantNo", MERCHANT_NO)
    log.info(f"      登录成功! merchantNo={merchant_no}")

    return token, merchant_no


@pytest.fixture(scope="session")
def cleanup_data(auth):
    """全局后置：测试结束后清理数据"""
    token, _ = auth
    _ids = {"desk_id": None, "fee_id": None, "region_id": None}
    yield _ids

    # --- teardown ---
    log.info("")
    log.info("-" * 60)
    log.info("   开始清理测试数据...")
    log.info("-" * 60)

    headers = make_headers(token)

    if _ids["desk_id"]:
        try:
            url = f"{BASE_URL}/merchant-api/store/desk/del"
            request_post(url, {"ids": [_ids["desk_id"]]}, headers, "删除桌台")
            log.info(f"      删除桌台成功! ID={_ids['desk_id']}")
        except Exception as e:
            log.error(f"      删除桌台失败: {e}")

    if _ids["fee_id"]:
        try:
            url = f"{BASE_URL}/merchant-api/store/desk/fee/del"
            request_post(url, {"ids": [_ids["fee_id"]]}, headers, "删除台费")
            log.info(f"      删除台费成功! ID={_ids['fee_id']}")
        except Exception as e:
            log.error(f"      删除台费失败: {e}")

    if _ids["region_id"]:
        try:
            url = f"{BASE_URL}/merchant-api/store/desk/region/del"
            request_post(url, {"ids": [_ids["region_id"]]}, headers, "删除区域")
            log.info(f"      删除区域成功! ID={_ids['region_id']}")
        except Exception as e:
            log.error(f"      删除区域失败: {e}")

    log.info("-" * 60)
    log.info("   清理完成!")
    log.info("-" * 60)
