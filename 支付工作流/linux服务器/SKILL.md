---
name: xczg-linux-log-workflow
description: >
  xczg 项目 Linux 服务器日志排查工作流。
  用于后端 Bug 根因定位、前后端责任判定、与数据库交叉验证。
  覆盖：日志目录结构、grep/awk/tail/zgrep 命令、按订单号/用户ID/traceId/时间范围定位、
  ERROR 堆栈分析、Arthas 线上诊断、Bug 证据链整理。
  触发词：查日志、Linux日志、服务器日志、后端bug、定位根因、前后端责任、
  log排查、日志分析、xczg日志。
agent_created: true
---
# xczg Linux 服务器日志排查工作流

## 日志基本信息

```
服务器路径：/opt/xczg/xczg-server/logs/
主要文件：supervisions-server.log.{日期}.{序号}.{级别}.log
级别：.info.log / .error.log
应用：Java Spring Boot + Supervisor 守护
```

---

## 排查原则

1. **提交 Bug 前先自己定位**：至少确认是前端还是后端问题
2. **先看 error，再看 info**：ERROR 日志通常直接指向根因
3. **用业务 ID 搜，不用描述搜**：订单号 / userId / traceId 最精准
4. **日志 + 数据库双验证**：日志告诉你过程，数据库告诉你结果
5. **保留证据链**：截图/复制日志片段 + SQL 结果，一起贴到 Bug 单

---

## 标准排查流程

```
step 1: 复现并记录关键信息
  - 精确时间
  - userId / 操作账号
  - store_no / 门店
  - order_no / 订单号
  - 接口 URL / 请求参数 / 响应结果

step 2: 进入日志目录
  cd /opt/xczg/xczg-server/logs

step 3: 按日期找到对应 error 日志
  ls -lt supervisions-server.log.2026-07-06.*.error.log

step 4: 用关键字过滤
  grep "订单号" supervisions-server.log.2026-07-06.*.log
  grep "userId=313" supervisions-server.log.2026-07-06.*.log
  grep "traceId=xxx" supervisions-server.log.2026-07-06.*.log

step 5: 查看 ERROR 上下文
  grep -C 5 "ERROR" supervisions-server.log.2026-07-06.0.error.log

step 6: 数据库交叉验证
  - 查订单状态
  - 查支付状态
  - 查通知任务

step 7: 判定责任方并整理证据
```

---

## 关键命令

### 查看日志
```bash
# 最近 100 行 error
tail -100 supervisions-server.log.2026-07-06.0.error.log

# 实时追踪
tail -f supervisions-server.log.2026-07-06.0.error.log

# 按订单号查所有日志
grep "ZT0000xxx" supervisions-server.log.2026-07-06.*.log

# 按时间范围查
awk '/2026-07-06 14:00/,/2026-07-06 14:30/' supervisions-server.log.2026-07-06.0.error.log

# 多文件/压缩日志
zgrep "ZT0000xxx" supervisions-server.log.2026-07-01.*.error.log.gz
```

### 统计分析
```bash
# 统计 ERROR 数
grep -c "ERROR" supervisions-server.log.2026-07-06.0.error.log

# 异常类型 Top10
grep -oP '(?<=\b)[A-Za-z]+Exception(?=:|\b)' *.error.log | sort | uniq -c | sort -rn | head -10
```

### 使用助手脚本
```bash
# 复制到服务器后执行
chmod +x log_helper.sh

./log_helper.sh recent 100              # 最近100条error
./log_helper.sh follow                  # 实时追踪
./log_helper.sh order ZT0000xxx         # 按订单号查
./log_helper.sh trace abc123            # 按traceId查
./log_helper.sh user 313                # 按用户查
./log_helper.sh time '2026-07-06 14:00' '2026-07-06 14:30'
./log_helper.sh stats                   # ERROR类型统计
```

---

## 前后端责任判定

| 日志/数据库特征 | 责任方 |
|----------------|--------|
| 后端抛 Exception（NPE/SQL/业务异常） | 后端 |
| 请求参数错误，后端正常返回错误码 | 前端 |
| 数据库状态正确，前端显示错误 | 前端 |
| 数据库状态错误，前端显示正确 | 后端 |
| 完全无请求日志 | 前端/网络 |
| 支付回调未到达/通知失败 | 后端/第三方 |

---

## 与数据库交叉验证清单

定位到日志后，用以下 SQL 验证：

```sql
-- 桌台订单状态
SELECT order_no, status, actual_pay_money, receive_pay_money, refund_money, pay_time
FROM store_desk_orders_0 WHERE order_no = 'YOUR_ORDER_NO';

-- 支付状态
SELECT id, merchant_order_id, status, price/100 AS price_yuan, channel_code, success_time
FROM pay_order WHERE merchant_order_id = 'YOUR_MERCHANT_ORDER_ID';

-- 通知任务
SELECT id, data_id, type, status, notify_times, next_notify_time
FROM pay_notify_task WHERE merchant_order_id LIKE 'YOUR_ORDER_NO%';

-- 退款
SELECT id, merchant_order_id, status, refund_price/100 AS refund_yuan
FROM pay_refund WHERE merchant_order_id = 'YOUR_ORDER_NO';
```

---

## 提交 Bug 的证据链模板

```markdown
## Bug 标题
[后端/前端] xxx 功能异常

## 复现步骤
1. xxx
2. xxx

## 实际结果 / 期望结果
xxx / xxx

## 环境
- 门店：732739
- 用户：test_sj (userId=313)
- 订单号：ZT0000202607061952126
- 时间：2026-07-06 14:32:15

## 后端日志
```
[关键 ERROR 堆栈片段]
```

## 数据库证据
```sql
SELECT order_no, status, actual_pay_money FROM store_desk_orders_0 WHERE order_no = 'ZT0000202607061952126';
-- 结果：status=1（待支付），但 pay_order.status=10（已支付）
```

## 根因推断
xxx

## 建议修复方向
xxx
```

---

## 常见排查场景

### 订单提交失败
```bash
grep -C 5 "ZT0000xxx" supervisions-server.log.2026-07-06.*.error.log
```

### 支付成功订单未更新
```bash
grep "pay_notify" supervisions-server.log.2026-07-06.*.info.log | grep "ZT0000xxx"
grep "DeskOrderController" supervisions-server.log.2026-07-06.*.info.log | grep "ZT0000xxx"
```

### 接口响应慢
```bash
# 先查慢 SQL
grep "slow sql" supervisions-server.log.2026-07-06.*.log

# 再用 Arthas
trace com.xczg.module.service.DeskOrderService xxx '#cost>1000' -n 5
```

---

## 效率习惯

1. 复现 Bug 时立刻记录 traceId
2. 双窗口：一个 tail -f error，一个操作复现
3. 建立关键字库：DeskOrderController / PayOrderController / StoredOrderController / golfer_no
4. 先 error 后 info，避免信息过载
5. 每次提交 Bug 必须附日志或数据库证据
