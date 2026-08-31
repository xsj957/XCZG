# -*- coding: utf-8 -*-
"""
日志配置

日志文件命名规则:
  正向流程:  logs/cash_20260722_1614.log
             logs/czk_20260722_1614.log
             logs/wx_offline_20260722_1614.log
  异常测试:  logs/test_01_concurrent_create_20260722_1614.log
             logs/test_02_double_submit_20260722_1614.log
             ...
  挡板测试:  logs/test_01_mock_success_20260722_1614.log
             ...
  单条:      logs/test_20260722_1614.log
"""

import glob
import logging
import os
from datetime import datetime, timedelta

# 用例名 → 日志短名映射
# 正向流程（test_payment_flow.py，parametrize 参数含 channel_code）
_TEST_SHORT_NAME = {
    "test_full_payment_flow": None,  # 运行时由 parametrize 的 channel_code 决定
}
# 异常场景（test_duplicate_payment.py）
_TEST_SHORT_NAME.update({
    "test_01_concurrent_create":     "test_01_concurrent_create",
    "test_02_double_submit":         "test_02_double_submit",
    "test_02_double_submit_tfk":     "test_02_double_submit_tfk",
    "test_03_create_after_paid":     "test_03_create_after_paid",
    "test_04_rapid_submit":          "test_04_rapid_submit",
    "test_05_create_during_checkout":"test_05_create_during_checkout",
    "test_06_two_golfers_pay_vs_cancel": "test_06_two_golfers_pay_vs_cancel",
    "test_07_two_golfers_concurrent_submit": "test_07_two_golfers_concurrent_submit",
})
# 挡板测试（test_lakala_mock.py）
_TEST_SHORT_NAME.update({
    "test_01_mock_success":      "test_01_mock_success",
    "test_02_mock_duplicate":    "test_02_mock_duplicate",
    "test_03_mock_delay":        "test_03_mock_delay",
    "test_04_mock_fail":         "test_04_mock_fail",
    "test_05_mock_amount_mismatch": "test_05_mock_amount_mismatch",
})

# 日志目录
_log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")
os.makedirs(_log_dir, exist_ok=True)

# 导入时：清理超过1天的旧日志
_today = datetime.now().date()
_old_logs = glob.glob(os.path.join(_log_dir, "*.log"))
for _f in _old_logs:
    try:
        # 文件名格式: xxx_YYYYMMDD_HHMM.log → 取倒数第二段为日期
        _base = os.path.basename(_f).replace(".log", "")
        _date_str = _base.rsplit("_", 1)[0].rsplit("_", 1)[-1]
        _file_date = datetime.strptime(_date_str, "%Y%m%d").date()
        if _today - _file_date > timedelta(days=1):
            os.remove(_f)
    except (ValueError, OSError, IndexError):
        pass

# 时间戳：年月日时分（不带秒）
_timestamp = datetime.now().strftime("%Y%m%d_%H%M")


def _get_short_name(test_name):
    """
    从 pytest node name 提取短日志名。

    正向流程 parametrize 用例:
      test_full_payment_flow[cash-现金支付-None] → cash
      test_full_payment_flow[czk-储值卡-13538506002] → czk
      test_full_payment_flow[wx_offline-微信线下扫码-None] → wx_offline

    异常/挡板用例:
      test_01_concurrent_create → test_01_concurrent_create
      test_01_mock_success → test_01_mock_success
    """
    # 去掉 pytest parametrize 的 [...] 部分
    base_name = test_name.split("[")[0]

    # 正向流程：从参数中提取 channel_code
    if base_name == "test_full_payment_flow" and "[" in test_name:
        param = test_name.split("[")[1].split("]")[0]
        channel_code = param.split("-")[0]  # cash / czk / wx_offline
        return channel_code

    # 异常/挡板：查映射表
    return _TEST_SHORT_NAME.get(base_name, base_name)



class _FlushFileHandler(logging.FileHandler):
    """每次写入后立即flush，确保并发场景下日志实时可见"""
    def emit(self, record):
        super().emit(record)
        self.flush()


def setup_logger(name="payment_test"):
    """创建并配置 logger（只挂控制台，文件 handler 由 switch_log_file 按需添加）"""
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    logger.setLevel(logging.DEBUG)

    # 控制台 handler
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(logging.Formatter("[%(levelname)s] %(message)s"))
    logger.addHandler(ch)

    return logger


def switch_log_file(test_name):
    """根据用例名切换日志文件（每条用例独立日志）"""
    logger = logging.getLogger("payment_test")

    # 移除旧的文件 handler
    for h in logger.handlers[:]:
        if isinstance(h, logging.FileHandler):
            logger.removeHandler(h)
            h.close()

    short_name = _get_short_name(test_name)
    log_file = os.path.join(_log_dir, f"{short_name}_{_timestamp}.log")

    fh = _FlushFileHandler(log_file, encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(logging.Formatter(
        "%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    ))
    logger.addHandler(fh)

    logger.info("=" * 60)
    logger.info("支付业务流程自动化测试 - 开始")
    logger.info(f"日志文件: {log_file}")
    logger.info("=" * 60)
    return log_file


# 全局 logger
log = setup_logger()
