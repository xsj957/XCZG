# -*- coding: utf-8 -*-
"""
拉卡拉支付挡板服务

模拟拉卡拉 API，用于测试环境无法使用真实拉卡拉设备时的支付流程测试。

功能:
  - 模拟 submit 接口（接收付款码，返回支付结果）
  - 模拟 callback 推送（异步通知小超智管后端支付结果）
  - 支持多种测试场景（成功/失败/延迟/重复扣款等）
  - Web 管理页面（切换场景、查看请求记录）

启动:
  python app.py                  # 默认端口 8899
  python app.py --port 9900      # 指定端口
"""

import json
import time
import uuid
import threading
from datetime import datetime
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)

# ============================================================
#  全局状态
# ============================================================
# 当前场景: success / fail / delay / duplicate / amount_mismatch
_current_scenario = "success"

# 延迟时间（秒），仅 delay 场景有效
_delay_seconds = 5

# 请求记录
_request_log = []

# 挡板服务地址（小超智管回调地址）
_notify_url = "http://localhost:8080/fast/merchant-api/pay/order/callback"

# 场景说明
_SCENARIOS = {
    "success": "正常支付成功（立即回调）",
    "fail": "支付失败（余额不足/付款码无效）",
    "delay": "延迟回调（模拟网络延迟）",
    "duplicate": "重复扣款 Bug（同一订单回调两次成功）",
    "amount_mismatch": "金额不一致（回调金额与请求金额不同）",
    "timeout": "超时（不返回任何响应）",
}


# ============================================================
#  场景管理 API
# ============================================================
@app.route("/api/scenario", methods=["GET"])
def get_scenario():
    """获取当前场景"""
    return jsonify({
        "current": _current_scenario,
        "description": _SCENARIOS.get(_current_scenario, ""),
        "scenarios": _SCENARIOS,
        "delay_seconds": _delay_seconds,
        "notify_url": _notify_url,
    })


@app.route("/api/scenario", methods=["POST"])
def set_scenario():
    """切换场景"""
    global _current_scenario, _delay_seconds, _notify_url
    data = request.json
    if "scenario" in data and data["scenario"] in _SCENARIOS:
        _current_scenario = data["scenario"]
    if "delay_seconds" in data:
        _delay_seconds = int(data["delay_seconds"])
    if "notify_url" in data:
        _notify_url = data["notify_url"]
    return jsonify({"success": True, "current": _current_scenario})


@app.route("/api/log", methods=["GET"])
def get_log():
    """获取请求记录"""
    return jsonify({"count": len(_request_log), "records": _request_log[-100:]})


@app.route("/api/log/clear", methods=["POST"])
def clear_log():
    """清空请求记录"""
    _request_log.clear()
    return jsonify({"success": True})


# ============================================================
#  拉卡拉 API 模拟
# ============================================================
@app.route("/lakala/v2/micropay", methods=["POST"])
def lakala_micropay():
    """
    模拟拉卡拉 microPay 接口（扫码支付）
    小超智管 submit 支付时调用此接口
    """
    req_data = request.json or {}
    req_id = str(uuid.uuid4())[:8]
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    record = {
        "time": timestamp,
        "type": "micropay",
        "request": req_data,
        "scenario": _current_scenario,
    }
    _request_log.append(record)

    # 根据场景返回不同结果
    if _current_scenario == "timeout":
        time.sleep(30)  # 超时不返回
        return jsonify({"error": "timeout"}), 504

    if _current_scenario == "fail":
        record["response"] = {"code": "FAIL", "message": "付款码无效或余额不足"}
        return jsonify({
            "code": "FAIL",
            "message": "付款码无效或余额不足",
            "out_trade_no": req_data.get("out_trade_no", ""),
        })

    if _current_scenario == "amount_mismatch":
        # 回调金额与请求金额不同
        record["response"] = {"code": "SUCCESS", "message": "金额不一致测试"}
        # 异步回调，但金额不同
        threading.Thread(
            target=_send_callback,
            args=(req_data, "SUCCESS", "amount_mismatch"),
            daemon=True
        ).start()
        return jsonify({
            "code": "SUCCESS",
            "message": "支付受理成功",
            "out_trade_no": req_data.get("out_trade_no", ""),
        })

    # 默认 success / delay / duplicate 场景
    record["response"] = {"code": "SUCCESS", "message": "支付受理成功"}

    # 异步发送回调
    if _current_scenario == "delay":
        threading.Thread(
            target=_send_callback_delayed,
            args=(req_data, _delay_seconds),
            daemon=True
        ).start()
    elif _current_scenario == "duplicate":
        # 发送两次回调
        threading.Thread(
            target=_send_callback,
            args=(req_data, "SUCCESS", "duplicate_1st"),
            daemon=True
        ).start()
        threading.Thread(
            target=_send_callback_delayed,
            args=(req_data, 3, "SUCCESS", "duplicate_2nd"),
            daemon=True
        ).start()
    else:
        # 立即回调
        threading.Thread(
            target=_send_callback,
            args=(req_data, "SUCCESS", "normal"),
            daemon=True
        ).start()

    return jsonify({
        "code": "SUCCESS",
        "message": "支付受理成功",
        "out_trade_no": req_data.get("out_trade_no", ""),
    })


# ============================================================
#  回调推送
# ============================================================
def _send_callback(req_data, result_code, tag=""):
    """向小超智管后端推送支付结果回调"""
    import requests as http_req

    out_trade_no = req_data.get("out_trade_no", "")
    total_amount = req_data.get("total_amount", 0)
    auth_code = req_data.get("auth_code", "")

    callback_data = {
        "out_trade_no": out_trade_no,
        "trade_no": f"LK{uuid.uuid4().hex[:16]}",
        "result_code": result_code,
        "total_amount": total_amount,
        "auth_code": auth_code,
        "success_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "tag": tag,
    }

    try:
        resp = http_req.post(_notify_url, json=callback_data, timeout=10)
        record = {
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "type": "callback",
            "tag": tag,
            "data": callback_data,
            "response_code": resp.status_code,
        }
        _request_log.append(record)
    except Exception as e:
        record = {
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "type": "callback_failed",
            "tag": tag,
            "error": str(e),
        }
        _request_log.append(record)


def _send_callback_delayed(req_data, delay, result_code="SUCCESS", tag="delayed"):
    """延迟回调"""
    time.sleep(delay)
    _send_callback(req_data, result_code, tag)


# ============================================================
#  管理页面
# ============================================================
HTML_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <title>拉卡拉挡板服务</title>
    <style>
        body { font-family: Arial; margin: 40px; background: #f5f5f5; }
        .card { background: white; padding: 20px; margin: 10px 0; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        h1 { color: #333; }
        h2 { color: #666; }
        .scenario-btn { padding: 10px 20px; margin: 5px; border: none; border-radius: 4px; cursor: pointer; font-size: 14px; }
        .scenario-btn.active { background: #4CAF50; color: white; }
        .scenario-btn:not(.active) { background: #e0e0e0; color: #333; }
        .scenario-btn:hover { opacity: 0.8; }
        .log-entry { padding: 8px; margin: 4px 0; background: #f9f9f9; border-left: 3px solid #4CAF50; font-family: monospace; font-size: 13px; }
        .log-entry.callback { border-left-color: #2196F3; }
        .log-entry.callback_failed { border-left-color: #f44336; }
        input { padding: 8px; margin: 5px; border: 1px solid #ddd; border-radius: 4px; }
        .status { padding: 5px 10px; border-radius: 4px; display: inline-block; margin: 5px 0; }
        .status.success { background: #e8f5e9; color: #2e7d32; }
        .status.fail { background: #ffebee; color: #c62828; }
    </style>
</head>
<body>
    <h1>🔧 拉卡拉支付挡板服务</h1>

    <div class="card">
        <h2>当前场景: <span id="current">{{ current }}</span></h2>
        <p>说明: <span id="description">{{ description }}</span></p>
    </div>

    <div class="card">
        <h2>切换场景</h2>
        {% for key, desc in scenarios.items() %}
        <button class="scenario-btn {% if key == current %}active{% endif %}"
                onclick="setScenario('{{ key }}')">{{ key }} - {{ desc }}</button>
        {% endfor %}
    </div>

    <div class="card">
        <h2>设置</h2>
        <label>延迟秒数: <input type="number" id="delay" value="{{ delay_seconds }}" min="1" max="60"></label>
        <label>回调地址: <input type="text" id="notify_url" value="{{ notify_url }}" style="width: 400px;"></label>
        <button onclick="saveSettings()" style="padding: 8px 16px;">保存设置</button>
    </div>

    <div class="card">
        <h2>请求记录 (<span id="log_count">{{ log|length }}</span>)</h2>
        <button onclick="clearLog()" style="padding: 8px 16px; margin-bottom: 10px;">清空记录</button>
        <div id="log_list">
            {% for entry in log %}
            <div class="log-entry {{ entry.type }}">
                [{{ entry.time }}] <b>{{ entry.type }}</b>
                {% if entry.tag %} ({{ entry.tag }}){% endif %}
                <pre style="margin: 4px 0; white-space: pre-wrap;">{{ entry | tojson(indent=2) }}</pre>
            </div>
            {% endfor %}
        </div>
    </div>

    <script>
        function setScenario(scenario) {
            fetch('/api/scenario', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({scenario: scenario})
            }).then(() => location.reload());
        }
        function saveSettings() {
            fetch('/api/scenario', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    delay_seconds: document.getElementById('delay').value,
                    notify_url: document.getElementById('notify_url').value
                })
            }).then(() => alert('设置已保存'));
        }
        function clearLog() {
            fetch('/api/log/clear', {method: 'POST'}).then(() => location.reload());
        }
        // 每10秒自动刷新
        setTimeout(() => location.reload(), 10000);
    </script>
</body>
</html>
"""


@app.route("/")
def index():
    """管理页面"""
    return render_template_string(
        HTML_PAGE,
        current=_current_scenario,
        description=_SCENARIOS.get(_current_scenario, ""),
        scenarios=_SCENARIOS,
        delay_seconds=_delay_seconds,
        notify_url=_notify_url,
        log=_request_log[-50:],
    )


# ============================================================
#  启动
# ============================================================
if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="拉卡拉支付挡板服务")
    parser.add_argument("--port", type=int, default=8899, help="服务端口")
    parser.add_argument("--notify-url", type=str, default=_notify_url, help="小超智管回调地址")
    args = parser.parse_args()

    _notify_url = args.notify_url

    print("=" * 60)
    print("  拉卡拉支付挡板服务")
    print(f"  端口: {args.port}")
    print(f"  回调地址: {_notify_url}")
    print(f"  管理页面: http://localhost:{args.port}/")
    print(f"  拉卡拉接口: http://localhost:{args.port}/lakala/v2/micropay")
    print("=" * 60)

    app.run(host="0.0.0.0", port=args.port, debug=False)
