# -*- coding: utf-8 -*-
"""
支付业务流程自动化测试 - 配置文件
"""

import random
import os
from datetime import datetime

# 随机后缀：时间戳 + 随机2位 + worker编号（并行时隔离）
_worker = os.environ.get("PYTEST_XDIST_WORKER", "gw0")[-1]  # gw0→0, gw1→1
_SUFFIX = datetime.now().strftime("%H%M%S") + str(random.randint(10, 99)) + _worker

# ======================== 服务配置 ========================
BASE_URL = "https://uat.supervisionsstore.com/fast"
# BASE_URL = "https://xczg.supervisions.cn/fast"


# ======================== 登录凭证 ========================
USERNAME = "xsj123"
PASSWORD = "123456"

# ======================== 门店 & 商户 ========================
STORE_NO = "344917"
# STORE_NO = "219441"
MERCHANT_NO = "MI000026040120548192"
# MERCHANT_NO = "MI000024110613273866"

# ======================== 区域 ========================
REGION_NAME = f"测试区{_SUFFIX}"           # 区域名称 (1-15字符)
REGION_SORT = 1                       # 排序
REGION_STATUS = 1                     # 状态 (1=启用, 0=禁用)
REGION_TYPE = "1"                     # 区域类型

# ======================== 台费 ========================
FEE_NAME = f"测试费{_SUFFIX}"            # 台费名称 (1-15字符)
FEE_PRICE = 20                        # 计费价格 (元)
FEE_TIME = 60                         # 计费时间 (分钟)
MAX_PAUSE_TIME = 10                   # 最大暂停时间 (分钟)
MIN_PAUSE_INTERVAL = 1                # 暂停最小间隔 (分钟)
MIN_TIME = 1                          # 最小计费时间 (分钟)
CAN_PAUSE = 1                         # 是否可暂停 (0不可以, 1可以)
LOW_CONSUME_TYPE = 0                  # 最低消费类型 (0按时间, 1按金额)
UNIT_TIME = 1                         # 单位时间
OVER_UNIT_TIME = 0                    # 超出单位时间

# ======================== 桌台 ========================
DESK_NAME = f"测试桌台{_SUFFIX}"          # 桌台名称 (1-15字符)
DESK_TYPE = "1"                       # 桌台类型 ("1"=斯诺克, "2"=中式台球)
DESK_STATUS_INIT = 2                  # 初始状态 (2=桌台状态开启)
USER_DISCOUNT = 2                     # 用户折扣 (2=不支持)
CAN_CLOCK = 1                         # 是否可开钟
CLOCK_CASHIER = 1                     # 收银台可开钟
CLOCK_MINI_PROGRAM = 1                # 小程序可开钟
IS_SYNC_SETTING = "1"                 # 同步设置
IS_CLOSE = 0                          # 是否关闭
IS_ACCOUNT = 0                        # 是否计次
IS_ORDER = 0                          # 是否点单
IS_STAND = 0                          # 是否标准
IS_RESERVE = 0                        # 是否预定
ACTIVE_KEY = 1                        # 激活键
CAN_BALANCE = 1                       # 是否可余额支付

# ======================== 通用 ========================
SUCCESS_CODE = 200                    # 接口成功返回码

# ======================== 支付方式 ========================
# 格式: (channelCode, 显示名称, 会员手机号/None)
# czk(储值卡) 需要绑定会员，其他不需要
PAYMENT_CHANNELS = [
    ("cash", "现金支付", None),
    ("czk", "储值卡余额支付", "13538506002"),
    ("wx_offline", "微信线下扫码", None),
    ("tfk", "台费卡余额支付", "13538506002"),
]
