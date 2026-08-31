# cjsj工作笔记



/fast/merchant-api/store/desk/orders/createClockOpen

/fast/merchant-api/store/desk/orders/createClockOpen

/fast/merchant-api/store/desk/orders/createGroupOpen

SELECT *
FROM infra_api_access_log iaal
WHERE request_url LIKE '%switchLight%' ORDER BY begin_time desc limit 100;
  AND create_time BETWEEN '2026:15:49:00' AND '2026:15:50:59';



SELECT *
FROM infra_api_access_log iaal
WHERE request_url LIKE '%switchLight%';
  AND create_time BETWEEN '{{begin_time}}' AND '{{end_time}}';





jenkins链接: http://jenkins.chatsnooker.com/

jenkins账号密码: xieshijie
xieshijie

斯诺克大师海外版APP包:

https://xczgcos.supervisions.cn/xckt-1317568097/apk/SnookerMaster_v1.0.0_beta.apk

公司服务器账号密码: xsj
cEliog#89Eo       服务器IP地址:121.40.243.17

小超卓铭生产环境账号密码:longzifan cjsj9527

卓铭账号密码:xsj123 123456

悠莱德账号密码: wxn666 123456

网口账号密码:Cheungzc 123456

apifox密钥: afxp_acf737G94hh9IuJitRPm7P4PGVv8aRojmozH

工作邮箱:
xieshijie@supervisions.cn
密码: xsj975200011

小超智管商户后台账号密码:

xsj123      123456

电脑登录密码: 200011957

工作邮箱:
xieshijie@supervisions.cn
初始密码：Xsj159246

斯诺克管理后台：
https://test.supervisions.cn:8080/index
账号：admin  密码：cjsj9527

超级赛事系统：
https://test.supervisions.cn/super/match/index
账号：17735034236  密码：111111
备注: 后续不使用

小超智管（总后台）(UAT)：
https://uat.supervisionsstore.com/admin/#/login
账号：13538506002  密码：cjsj9527

小超智管（商户后台）(网页版UAT)：
https://uat.supervisionsstore.com/store/#/cashier
账号：xiaowei  密码：123456
 13209266626 cjsj9527 

小超智管 (商户后台) (网页版生产) 

https://xczg.supervisions.cn/store/#/operate/match-manager/management/index

xsj123      123456

小超智管 (商户总后台) (生产环境)

https://xczg.supervisions.cn/admin/#/role-permission/user-manage

13538506002   cjsj9527

球房助手小程序账号密码: 13538506002  123456

超级俱乐部生产账号密码:

xieshijie    xieshijie

## RTMP与RTSP的核心区别

很多人会混淆这两个协议，我直接给你一个清晰的对比表：

| 对比项           | **RTMP**                        | **RTSP**                                 |
| :--------------- | :------------------------------ | :--------------------------------------- |
| 全称             | Real-Time Messaging Protocol    | Real-Time Streaming Protocol             |
| 开发者           | Adobe                           | IETF（互联网工程任务组）                 |
| 主要用途         | **直播推流**（主播→平台）       | **视频监控、点播控制**（拉取摄像头画面） |
| 默认端口         | 1935                            | 554                                      |
| 底层协议         | TCP                             | TCP或UDP                                 |
| 典型地址格式     | `rtmp://xxx.com/live/streamkey` | `rtsp://192.168.1.100:554/0`             |
| 控制能力         | 弱（推流为主）                  | **强**（支持播放/暂停/快进/倒退）        |
| 延迟             | **较低**（3-5秒）               | 较高（5-10秒，取决于配置）               |
| 浏览器原生支持   | ❌ 不支持（需Flash或插件）       | ❌ 不支持                                 |
| **你的使用场景** | **OBS推流到直播平台**           | **OBS拉取摄像头画面**                    |

**一句话总结**：

- RTSP：你去**取**摄像头的画面（拉流）
- RTMP：你把画面**送**到直播平台（推流）



### RTSP的核心特性

| **有状态协议** | RTSP会记住会话状态（如是否已暂停、播放位置），不同于HTTP的无状态 |
| -------------- | ------------------------------------------------------------ |
| **双向通信**   | 客户端和服务器**都可以发送请求**，HTTP只能客户端发请求       |
| **独立于传输** | 可使用TCP或UDP作为底层传输协议                               |
| **默认端口**   | 554（TCP）                                                   |
| **基于文本**   | 语法类似HTTP/1.1，易于解析和调试                             |



## 计分系统启动流程

摄像头（RTSP）→ OBS媒体源（拉流）
        ↓
OBS添加比分条（浏览器源）
        ↓
OBS输出设置（编码、分辨率）
        ↓
OBS推流设置 → 服务器：rtmp://公司或平台地址
                          ↓
                    推流码：本场直播的密钥
        ↓
   【开始推流】
        ↓
   观众通过虎牙/视频号/自建网页观看



## 小超智管两个后台区别:

| 对比维度     | **总后台**                                             | **商户后台**                             |
| :----------- | :----------------------------------------------------- | :--------------------------------------- |
| **登录地址** | `/admin/#/login`                                       | `/store/#/cashier`                       |
| **账号示例** | `admin`                                                | `xiaowei` 或 手机号 `13209266626`        |
| **身份定位** | 平台运营方、系统管理员                                 | 门店经营者、收银员                       |
| **核心功能** | 管理门店、审核入驻、查看所有数据、系统配置             | 收银开单、商品管理、查看本店报表         |
| **数据范围** | **全局**（所有门店、所有商户、所有用户）               | **本地**（仅限当前登录的门店）           |
| **典型操作** | 新增一个门店账号、冻结某个违规店铺、查看全平台销售总额 | 新增一个商品、打一张收据、核销一张优惠券 |



# 打印机

![image-20260615192111203](C:\Users\yifan\AppData\Roaming\Typora\typora-user-images\image-20260615192111203.png)

**通俗解释**：

- **开台** = 客人来了，开张单子。
- **结账** = 客人走了，算账给票。
- **储值** = 客人充钱了，给张凭证。
- **预结** = 客人说要走了先算账，但还没走。
- **交班** = 换收银员了，总结一下刚才收了多少。
- **补货** = 吧台东西卖完了去仓库拿点，记个数。





![image-20260616153726411](C:\Users\yifan\AppData\Roaming\Typora\typora-user-images\image-20260616153726411.png)

各系统及项目运转流程图





## 小超商户后台核心业务流程



添加灯控 > 添加区域 > 添加台费 > 添加桌台 > 开关灯



86b4f57ee939450d9c08959923b47f8e

3c59267af4e846ecb64a23ba2e35f882

10086

2505

ZT00002026062311014739

ZT00002026062311014739





/fast/app-api/pay/order/submit

/store/desk/orders/createClockOpenV3





## 超级赛事相关业务说明



晋级名单图片只会出现在淘汰赛

生产环境小超后台关于新建赛事必须要严谨,赛事信息有规范要求, 私密按钮在生产环境必须关闭

单循环:  一轮结束   双循环: 两轮结束

双败: 从半决赛开始没有容错率,即使你在胜者组没输过也没有容错

赛事阶段说明: 新建赛事的赛事阶段: 比赛一旦开始,除了阶段名称可以修改,其他的赛制,操作,添加,一旦修改,本次赛事的所有签表,赛制,赛程,晋级图的数据全部清空

报名新建赛事分组: 开关按钮, 划分一个区域,比如男女,地区城市, 设置赛事赛场小组及组内名额

签表分组: 赛事创建设置了大分组的话,选手或者队伍在小程序报名时会自行选择去到哪个大分组,比如深圳,北京

俱乐部管理在后台设置签表时再将选手或者队伍分到大分组下的某个俱乐部中进行比赛

循环赛=积分赛, 不会出现晋级情况    淘汰赛进行完会出现晋级名单

赛制分为奇数局和偶数局, 奇数局必定分出胜负,决赛局可以使用点球大战, 偶数局如果进行完没有分出胜负,会自动开启决胜局点球大战

设置赛制的时候, 对阵规则对应签表, 赛制规则对应赛程

评级: 有几种评级关系: 赛事评级=手动录入   平台评级= 系统自动录入  综合赛事评级=系统自动录入

两名选手评级分相差最大的情况下让50分 

单杆排行:  选手在某场比赛中单杆最高分>=30分, 会列入排名, 单杆即为选手一杆内所得的分, 如果犯规或者切换轮次,单杆计分清0





-- 门店商品表
select * from store_product sp ;
-- 商品分类表
select * from store_product_category spc ;
-- 商品单位表
select * from store_product_unit spu ;



![image-20260701142159210](C:\Users\yifan\AppData\Roaming\Typora\typora-user-images\image-20260701142159210.png)

![image-20260701141358749](C:\Users\yifan\Pictures\image-20260701141358749.png)





**sj_test_点球显示_团体赛**

**sj_test_点球显示_团体赛**

​       

**sj_test_点球显示_团体赛**

**sj_test_点球显示_团体赛**



83  812  40  935



1002  2627  168  445  59.80    4301.8      90



0.03  0.82  16.67  

![image-20260706185724408](C:\Users\yifan\AppData\Roaming\Typora\typora-user-images\image-20260706185724408.png)



![image-20260706190258876](C:\Users\yifan\AppData\Roaming\Typora\typora-user-images\image-20260706190258876.png)



## jenkins环境定义:

前端WEB-UAT  前端store-商户后台

![image-20260710175251835](C:\Users\yifan\AppData\Roaming\Typora\typora-user-images\image-20260710175251835.png)

![image-20260713102942146](C:\Users\yifan\AppData\Roaming\Typora\typora-user-images\image-20260713102942146.png)



![image-20260713105329848](C:\Users\yifan\AppData\Roaming\Typora\typora-user-images\image-20260713105329848.png)

![image-20260713112042180](C:\Users\yifan\AppData\Roaming\Typora\typora-user-images\image-20260713112042180.png)



![image-20260713163013984](C:\Users\yifan\AppData\Roaming\Typora\typora-user-images\image-20260713163013984.png)



{
    "errcode": 0,
    "errmsg": "OK",
    "data": {
        "records": [
            {
                "id": 23253,
                "matchId": 1746,
                "teamName": "test 111",
                "leaderName": "test 111",
                "leaderPhone": "13538506002",
                "playerNum": 1,
                "benchNum": 0,
                "leaderNum": 0,
                "signupTime": "2026-07-15 14:56:59",
                "source": 2,
                "sourceStr": "小超开台小程序",
                "remark": "",
                "reason": "",
                "updateTime": "2026-07-15 14:57:46",
                "teamTime": "2026-07-15 14:56:59",
                "updateName": "谢仕杰",
                "updateUser": 313,
                "status": 2,
                "playerId": "40561"
            },
            {
                "id": 23236,
                "matchId": 1746,
                "teamName": "11",
                "leaderName": "11",
                "leaderPhone": "13432986016",
                "playerNum": 1,
                "benchNum": 0,
                "leaderNum": 0,
                "signupTime": "2026-07-15 11:13:04",
                "source": 2,
                "sourceStr": "小超开台小程序",
                "remark": "",
                "reason": "",
                "updateTime": "2026-07-15 11:13:04",
                "teamTime": "2026-05-27 15:36:39",
                "updateName": "谢仕杰",
                "updateUser": 275,
                "status": 2,
                "payStatus": "UNPAY",
                "payStatusDesc": "待支付",
                "playerId": "40544"
            },
            {
                "id": 23237,
                "matchId": 1746,
                "teamName": "222",
                "leaderName": "222",
                "leaderPhone": "18144682034",
                "playerNum": 1,
                "benchNum": 0,
                "leaderNum": 0,
                "signupTime": "2026-07-15 11:13:04",
                "source": 2,
                "sourceStr": "小超开台小程序",
                "remark": "",
                "reason": "",
                "updateTime": "2026-07-15 11:13:04",
                "teamTime": "2026-05-27 15:37:58",
                "updateName": "谢仕杰",
                "updateUser": 275,
                "status": 2,
                "payStatus": "UNPAY",
                "payStatusDesc": "待支付",
                "playerId": "40545"
            }
        ],
        "total": "3",
        "size": "10",
        "current": "1",
        "pages": "1"
    }
}

super_match_user

ten_user

menber_user



18575569579

{"data":{"certificates":[{"amount":{"brand_ticket_amount":0,"coupon_pay_amount":980,"list_market_amount":990,"original_amount":980,"pay_amount":666,"payment_discount_amount":1},"book_info":{"book_poi_id":"0"},"certificate_id":7503439441294753819,"encrypted_code":"CgYIASAHKAESLgosBE9RyJiP08TUQWScxdcdcJweeUyAvLq1CmQykLfQyIqQa9fHKDiMuhXMQhoaAA==","expire_time":1778169599,"sku":{"account_id":"7493426381548832804","groupon_type":1,"market_price":990,"sku_id":"1831443766966272","sold_start_time":1746601575,"third_sku_id":"","title":"中式台球一小时套餐"},"start_time":1747030643,"use_time_info":{"use_time_type":1}}],"order_id":"1085144989642909876","verify_token":"f5d53a37-7e77-4ef9-bd34-50f94881c182","error_code":0,"description":"success"},"extra":{"error_code":0,"description":"success","sub_error_code":0,"sub_description":"","logid":"2025051214194846A021F941039B1A6DDC","now":1747030789}}



2077664923950317569     

1. "ZT00002026071616121147-1"

77

![image-20260716173154600](C:\Users\yifan\AppData\Roaming\Typora\typora-user-images\image-20260716173154600.png)



## 计分系统管理后台业务逻辑

## 计算公式分析

### 一、关键参数

| 参数             | 值                      |
| ---------------- | ----------------------- |
| 合同时间         | 2026-04-17 ~ 2027-08-31 |
| **计费开始时间** | **2026-07-17**          |
| 账单日           | 每月1日                 |
| 期数             | 14期                    |

------

### 二、14期账单周期划分

从**计费开始时间 7/17**起，按**账单日（每月1号）**切分：

| 期数       | 计费周期      | 天数     | 类型        |
| ---------- | ------------- | -------- | ----------- |
| **第1期**  | 7/17 ~ 8/01   | **15天** | ️ 不满月     |
| 第2期      | 8/01 ~ 9/01   | 31天     | 完整月      |
| 第3期      | 9/01 ~ 10/01  | 30天     | 完整月      |
| 第4期      | 10/01 ~ 11/01 | 31天     | 完整月      |
| 第5期      | 11/01 ~ 12/01 | 30天     | 完整月      |
| 第6期      | 12/01 ~ 1/01  | 31天     | 完整月      |
| ...        | ...           | ...      | 完整月      |
| 第12期     | 6/01 ~ 7/01   | 30天     | 完整月      |
| 第13期     | 7/01 ~ 8/01   | 31天     | 完整月      |
| **第14期** | 8/01 ~ 8/31   | **31天** | ️ 合同截止日 |

------

### 三、计算公式



```
第一期天数 = 账单日 - 计费开始时间
           = 8/01 - 7/17 = 15天          ← [) 含头不含尾，天然正确

最后一期天数 = 合同结束时间 - 最后一个账单日 + 1
            = 8/31 - 8/01 + 1 = 31天     ← 合同结束日要计入，所以 +1
两个公式记住就行，中间期都是 本期账单日 - 上期账单日，不存在不满月的情况。
```

**第一期计算示例：**



```
7月有31天
计费天数 = 8月1日 - 7月17日 = 15天

第1期金额 = 月费 × (15 ÷ 31)
```

**最后一期计算示例：**



```
8月有31天
计费天数 = 8月31日 - 8月1日 = 30天 + 1天 = 31天

第14期金额 = 月费 × (31 ÷ 31)
```

------

### 四、你的问题回答

> **合同整个周期内是不是只有第一期和最后一期可能会出现不满月的情况？**

**是的。** 因为：

- 中间所有期都是 **1号到下一个1号**，是完整的自然月
- 只有**第一期**（从计费开始日 → 第一个账单日）可能不满月
- 只有**最后一期**（从最后一个账单日 → 合同结束日）可能不满月



```
正常情况：  [1号]────────────[1号]────────────[1号]  ← 完整月
第一期：    [计费开始日]──────[1号]              ← 可能不满月
最后一期：                    [1号]────[合同结束日] ← 可能不满月
```

------

### 五、实际天数的计算方式



```javascript
// 第一期天数
第1期天数 = 账单日 - 计费开始时间
         = 2026-08-01 - 2026-07-17
         = 15天

// 中间期天数（都是完整月，自动计算）
第N期天数 = 当月1号 - 上月1号
         = 当月天数（28/29/30/31天）

// 最后一期天数
最后期天数 = 合同结束时间 - 最后一个账单日
          = 2027-08-31 - 2027-08-01
          = 30天（不含首日）或 31天（含首日）
```

> **注意**：具体用 30 还是 31，取决于系统的天数计算规则（是否含首日/末日），需要看代码实现。通常用 `日期差` 直接相减即可。

------

### 六、合同总额验证



```
合同金额 = 第1期(折算) + 第2~13期(完整月) + 第14期(折算)

29396.67 = 第1期金额 + Σ(第2~13期月费) + 第14期金额
```

由于截图中第6~12期的价格被折叠了，无法完全验证，但计算逻辑就是：

| 期类型   | 公式                             |
| -------- | -------------------------------- |
| 完整月   | `月费`                           |
| 第一期   | `月费 × (计费天数 ÷ 当月总天数)` |
| 最后一期 | `月费 × (剩余天数 ÷ 当月总天数)` |



YZ202607171005











