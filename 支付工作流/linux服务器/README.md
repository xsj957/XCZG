# xczg Linux 服务器日志排查工作流

> 适用：xczg 台球 SaaS 后端服务  
> 日志目录：`/opt/xczg/xczg-server/logs/`  
> 目标：提交 Bug 前先自己定位根因，区分前端/后端责任，提高测试专业度

---

## 一、先建立基本认知

### 1.1 日志目录结构

```
/opt/xczg/xczg-server/logs/
├── supervisions-server.log.2026-07-06.0.info.log   # 当日 info 级别日志
├── supervisions-server.log.2026-07-06.0.error.log  # 当日 error 级别日志
├── supervisions-server.log.2026-07-06.1.info.log   # 当日滚动后的 info 日志
├── supervisions-server.log.2026-07-06.1.error.log
├── info.log                                         # 当前实时 info 日志（可能软链）
├── debug-boot.jar
└── arthas-boot.jar
```

- 文件名格式：`supervisions-server.log.{日期}.{序号}.{级别}.log`
- `.error.log`：只包含 ERROR 及以上级别，**排查 Bug 优先看这里**
- `.info.log`：包含 INFO/DEBUG 等，量大，用于查请求链路
- 同一天可能有多个 `.0` `.1` `.2` 等分片，按时间滚动

### 1.2 日志常见格式

Spring Boot 一般格式：

```
2026-07-06 14:32:15.123 [http-nio-9135-exec-8] INFO  c.x.m.d.c.DeskOrderController - [traceId=abc123] [userId=313] 创建桌台订单，参数：{...}
```

关键字段：
- 时间戳
- 线程名
- 日志级别（ERROR/WARN/INFO/DEBUG）
- 类名（如 `c.x.m.d.c.DeskOrderController`）
- traceId / requestId（链路追踪 ID）
- userId / 操作人
- 业务参数

---

## 二、核心排查流程

```
1. 复现 Bug，记录关键信息
   └─ 时间（精确到秒）
   └─ 操作账号 / userId
   └─ 门店 / store_no
   └─ 订单号 / order_no
   └─ 请求 URL / 接口名
   └─ 前端截图 / 请求参数 / 响应结果

2. 快速定位日志文件
   └─ 按日期找到对应 .error.log
   └─ 如果无 error，再查 .info.log

3. 用关键字过滤
   └─ 订单号、userId、traceId、接口名

4. 分析 ERROR 堆栈
   └─ 找到异常类、异常信息、出错的代码行

5. 与数据库交叉验证
   └─ 订单状态、支付状态、字段值是否符合预期

6. 判定责任方
   └─ 后端抛异常 / 数据错误 → 后端 Bug
   └─ 请求参数错误但后端正常处理 → 前端 Bug
   └─ 无日志但前端显示错误 → 前端 Bug 或 网络问题

7. 整理证据链，提交 Bug
   └─ 现象 + 日志片段 + 数据库证据 + 根因推断
```

---

## 三、常用命令速查

### 3.1 查看最近日志

```bash
# 进入日志目录
cd /opt/xczg/xczg-server/logs

# 查看最新 error 日志最后 100 行
tail -100 supervisions-server.log.2026-07-06.0.error.log

# 实时追踪最新 error（开发复现时开两个窗口）
tail -f supervisions-server.log.2026-07-06.0.error.log

# 查看最新 info 日志
tail -100 supervisions-server.log.2026-07-06.0.info.log
```

### 3.2 按关键字搜索

```bash
# 按订单号查（最常用）
grep "ZT0000202607061952126" supervisions-server.log.2026-07-06.*.log

# 按 userId 查
grep "userId=313" supervisions-server.log.2026-07-06.*.log

# 按 traceId 查（链路追踪）
grep "traceId=abc123" supervisions-server.log.2026-07-06.*.log

# 按接口名/类名查
grep "DeskOrderController" supervisions-server.log.2026-07-06.*.log

# 搜索 ERROR，显示前后 3 行上下文
grep -C 3 "ERROR" supervisions-server.log.2026-07-06.0.error.log
```

### 3.3 按时间范围搜索

```bash
# 查 14:00 到 14:30 之间的日志
awk '/2026-07-06 14:00/,/2026-07-06 14:30/' supervisions-server.log.2026-07-06.0.error.log

# 查最近 5 分钟（结合 tail -f 使用）
tail -f supervisions-server.log.2026-07-06.0.info.log | grep "ERROR"
```

### 3.4 多个日志文件一起查

```bash
# 查当天所有 error 日志
grep "ZT0000202607061952126" supervisions-server.log.2026-07-06.*.error.log

# 查最近 3 天所有 error 日志
grep "ZT0000202607061952126" supervisions-server.log.2026-07-0{4,5,6}.*.error.log

# 如果日志被压缩成 .gz，用 zgrep
zgrep "ZT0000202607061952126" supervisions-server.log.2026-07-01.*.error.log.gz
```

### 3.5 统计与分析

```bash
# 统计当天 ERROR 出现次数
grep -c "ERROR" supervisions-server.log.2026-07-06.0.error.log

# 按异常类统计 Top10
grep -oP '(?<=Exception: ).*' supervisions-server.log.2026-07-06.0.error.log | sort | uniq -c | sort -rn | head -10

# 查看某个接口的响应时间（假设日志打印了耗时）
grep "DeskOrderController.create" supervisions-server.log.2026-07-06.0.info.log | grep -oP 'cost=\d+' | sort -n | tail -10
```

### 3.6 Arthas 线上诊断（高级）

```bash
# 进入日志目录已经有 arthas-boot.jar
java -jar arthas-boot.jar

# 选择对应 Java 进程后，常用命令：
# 查看方法入参和返回值
watch com.xczg.module.controller.DeskOrderController createOrder '{params,returnObj,throwExp}' -n 5 -x 3

# 查看方法执行路径
trace com.xczg.module.service.DeskOrderService createOrder '#cost>100' -n 5
```

---

## 四、实战排查模板

### 场景 1：提交订单报错，定位前后端

```bash
# 1. 找到报错时间点的 error 日志
tail -200 supervisions-server.log.2026-07-06.0.error.log | grep -C 5 "订单号"

# 2. 用订单号查完整链路
grep "ZT0000202607061952126" supervisions-server.log.2026-07-06.*.log

# 3. 如果 error 里有具体异常，搜这个异常出现的所有地方
grep "NullPointerException" supervisions-server.log.2026-07-06.0.error.log
```

**判定：**
- 如果日志显示后端抛 `NullPointerException` / `SQLSyntaxErrorException` / `BusinessException` → **后端 Bug**
- 如果日志显示请求参数是 `null` 或格式错误，且后端已经正确校验并返回错误码 → **前端 Bug**
- 如果完全搜不到这个订单号/用户操作日志 → **前端没发请求 或 网络问题**

### 场景 2：支付成功但订单状态未更新

```bash
# 1. 查支付回调通知日志
grep "pay_notify" supervisions-server.log.2026-07-06.*.info.log | grep "ZT0000202607061952126"

# 2. 查订单处理日志
grep "DeskOrderController" supervisions-server.log.2026-07-06.*.info.log | grep "ZT0000202607061952126"
```

**配合数据库：**
```sql
-- 查支付状态
SELECT id, merchant_order_id, status, price/100 AS price_yuan, channel_code
FROM pay_order WHERE merchant_order_id = 'ZT0000202607061952126-1';

-- 查通知任务
SELECT id, data_id, type, status, notify_times, next_notify_time
FROM pay_notify_task WHERE merchant_order_id LIKE 'ZT0000202607061952126%';

-- 查订单状态
SELECT order_no, status, actual_pay_money, pay_time FROM store_desk_orders_0 WHERE order_no = 'ZT0000202607061952126';
```

### 场景 3：性能慢，接口响应超时

```bash
# 1. 找到接口入口日志
grep "DeskOrderController.list" supervisions-server.log.2026-07-06.0.info.log | tail -20

# 2. 看是否有慢 SQL 打印（如果项目集成了 Druid/慢查询日志）
grep "slow sql" supervisions-server.log.2026-07-06.*.log

# 3. 用 Arthas trace 看方法耗时
trace com.xczg.module.service.DeskOrderService list '#cost>1000' -n 5
```

---

## 五、前后端责任判定标准

| 现象 | 日志特征 | 责任方 |
|------|---------|--------|
| 后端抛异常（NPE、SQL异常、业务异常） | ERROR 堆栈指向 Java 代码 | 后端 |
| 后端返回了明确错误码和错误信息 | 请求正常到达，响应 200/400/500 | 视情况而定 |
| 请求参数为空/格式错误 | 后端日志显示参数校验失败 | 前端 |
| 数据库状态正确，但前端显示错误 | 后端数据正常 | 前端 |
| 数据库状态错误，前端显示正确 | 后端数据错误 | 后端 |
| 完全没有请求到达后端 | 搜不到 userId/订单号/traceId | 前端/网络 |
| 支付回调未到 | pay_notify_task 状态异常 | 第三方/网络/后端 |

---

## 六、提交 Bug 的证据链模板

```markdown
## Bug 标题
[后端/前端] xxx 功能异常

## 复现步骤
1. xxx
2. xxx

## 实际结果
xxx

## 期望结果
xxx

## 环境
- 门店：732739
- 用户：test_sj (userId=313)
- 订单号：ZT0000202607061952126
- 时间：2026-07-06 14:32:15

## 后端日志
```
[粘贴关键 ERROR 堆栈]
```

## 数据库证据
```sql
-- 订单状态
SELECT order_no, status, actual_pay_money FROM store_desk_orders_0 WHERE order_no = 'ZT0000202607061952126';
-- 结果：status=1（待支付），但 pay_order.status=10（已支付）
```

## 根因推断
支付回调通知未成功，导致订单状态未更新。

## 建议修复方向
检查 pay_notify_task 通知逻辑 / 回调处理幂等性。
```

---

## 七、效率提升技巧

1. **第一时间记录 traceId**：前端请求头或响应里通常有 traceId，有这个 ID 可以直接定位整条链路
2. **双窗口排查**：一个窗口 `tail -f error.log`，一个窗口复现操作
3. **先看 error，再看 info**：ERROR 日志通常直接定位问题，避免在大量 INFO 中迷失
4. **用订单号而非用户描述**：用户说"刚才下单失败了"，用订单号/时间戳搜更准确
5. **建立个人关键字库**：
   - 桌台订单：`DeskOrderController`, `DeskOrderService`, `order_no`
   - 支付：`PayOrderController`, `pay_notify`, `merchant_order_id`
   - 储值：`StoredOrderController`, `marketing_stored_orders`
   - 球友：`GolferController`, `golfer_no`
6. **与数据库交叉验证**：日志只能告诉你发生了什么，数据库能告诉你结果是什么

---

## 八、推荐工作习惯

| 阶段 | 应该做的事 |
|------|-----------|
| 发现 Bug | 截图、录屏、记录时间、记录账号 |
| 初步定位 | 查数据库验证数据状态 |
| 深入定位 | 上 Linux 查日志，找到 ERROR 或异常请求 |
| 判定责任 | 根据日志+数据，明确是前端/后端/第三方 |
| 提交 Bug | 附日志片段+数据库证据+根因推断 |
| 回归验证 | 修复后再次查看日志确认无 ERROR |
