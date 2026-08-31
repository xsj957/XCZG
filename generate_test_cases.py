# -*- coding: utf-8 -*-
"""
生成监控中心测试用例 Excel 文件
包含两个 Sheet：所有用例 + 冒烟测试
"""

import openpyxl
from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
from openpyxl.utils import get_column_letter
from copy import copy

# ============================================================
# 样式常量
# ============================================================
TC_FONT = Font(name='微软雅黑', size=10)
TC_FILL = PatternFill(start_color='FFFCE4EC', end_color='FFFCE4EC', fill_type='solid')
THIN = Side(style='thin')
TC_BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
TC_ALIGN = Alignment(vertical='center', wrap_text=True)

SECTION_FONT = Font(name='微软雅黑', size=10, bold=True, color='FFFFFFFF')
SECTION_FILL = PatternFill(start_color='FF2F5496', end_color='FF2F5496', fill_type='solid')
SECTION_ALIGN = Alignment(vertical='center', wrap_text=True)

HEADER_FONT = Font(name='微软雅黑', size=10, bold=True)
HEADER_FILL = PatternFill(start_color='FFE8E0E0', end_color='FFE8E0E0', fill_type='solid')
HEADER_BORDER = TC_BORDER
HEADER_ALIGN = Alignment(horizontal='center', vertical='center', wrap_text=True)

PASS_FILL = PatternFill(start_color='FFD5E8D4', end_color='FFD5E8D4', fill_type='solid')
PASS_FONT = Font(name='微软雅黑', size=10, bold=True, color='FF4A7C3B')
FAIL_FILL = PatternFill(start_color='FFF8CECE', end_color='FFF8CECE', fill_type='solid')
FAIL_FONT = Font(name='微软雅黑', size=10, bold=True, color='FFC00000')

# 列宽设置
COL_WIDTHS = {
    'A': 10,   # 用例编号
    'B': 12,   # 场景
    'C': 14,   # 所属模块
    'D': 40,   # 用例标题
    'E': 25,   # 前置条件
    'F': 50,   # 操作步骤
    'G': 50,   # 预期结果
    'H': 8,    # 优先级
    'I': 12,   # 执行结果
    'J': 20,   # 备注
}

# ============================================================
# 测试用例数据
# ============================================================

ALL_CASES = [
    # ========== ① 通道设置 ==========
    {
        'id': 'TC-001',
        'scene': '通道列表',
        'module': '通道设置',
        'title': '通道列表页正常显示通道名称、在线状态、实时预览开关和操作按钮',
        'pre': '已登录商户后台，拥有监控中心-通道设置权限，已创建测试通道',
        'steps': '1. 进入监控中心\n2. 点击「通道设置」导航',
        'expects': '1. 页面顶部显示「+ 新增通道」「启用」「停用」「删除」按钮\n2. 列表显示通道名称、在线状态（绿点在线/红点离线）、实时预览开关、操作列（查看详情/编辑/删除）',
        'priority': 'P0',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-002',
        'scene': '通道列表',
        'module': '通道设置',
        'title': '通道在线状态正确显示在线和离线标识',
        'pre': '已创建多个通道，部分在线部分离线',
        'steps': '1. 进入通道设置页面\n2. 查看列表中各通道的在线状态列',
        'expects': '1. 在线通道显示绿色圆点 + 「在线」文字\n2. 离线通道显示红色圆点 + 「离线」文字',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-003',
        'scene': '新增通道',
        'module': '通道设置',
        'title': '新增通道填写完整必填信息后保存成功并显示在列表中',
        'pre': '已进入通道设置页面，点击「+ 新增通道」',
        'steps': '1. 点击「+ 新增通道」按钮\n2. 输入通道名称「测试通道」\n3. 输入主码流地址（rtsp://...subtype=0）\n4. 输入子码流地址（rtsp://...subtype=1）\n5. 实时预览开关保持默认开启\n6. 点击保存',
        'expects': '1. 弹出新增通道弹窗，包含通道名称、主码流地址、子码流地址、比分条同步、实时预览、比分条样式字段\n2. 通道名称输入框为空，标注必填\n3. 主码流地址输入框为空，标注必填\n4. 子码流地址输入框为空，标注必填\n5. 实时预览开关默认开启\n6. 保存成功，弹窗关闭，列表中新增「测试通道」行',
        'priority': 'P0',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-004',
        'scene': '新增通道',
        'module': '通道设置',
        'title': '新增通道不填写通道名称时保存失败并提示必填',
        'pre': '已打开新增通道弹窗',
        'steps': '1. 通道名称留空\n2. 输入有效的主码流地址\n3. 输入有效的子码流地址\n4. 点击保存',
        'expects': '1. 通道名称输入框下方显示必填校验提示\n2. 保存失败，弹窗不关闭',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-005',
        'scene': '新增通道',
        'module': '通道设置',
        'title': '新增通道不填写主码流地址时保存失败并提示必填',
        'pre': '已打开新增通道弹窗',
        'steps': '1. 输入通道名称\n2. 主码流地址留空\n3. 输入子码流地址\n4. 点击保存',
        'expects': '1. 主码流地址输入框下方显示必填校验提示\n2. 保存失败，弹窗不关闭',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-006',
        'scene': '新增通道',
        'module': '通道设置',
        'title': '新增通道不填写子码流地址时保存失败并提示必填',
        'pre': '已打开新增通道弹窗',
        'steps': '1. 输入通道名称\n2. 输入主码流地址\n3. 子码流地址留空\n4. 点击保存',
        'expects': '1. 子码流地址输入框下方显示必填校验提示\n2. 保存失败，弹窗不关闭',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-007',
        'scene': '新增通道',
        'module': '通道设置',
        'title': '新增通道三个必填字段均未填写时保存失败并提示必填',
        'pre': '已打开新增通道弹窗',
        'steps': '1. 所有字段留空\n2. 点击保存',
        'expects': '1. 通道名称、主码流地址、子码流地址均显示必填校验提示\n2. 保存失败，弹窗不关闭',
        'priority': 'P2',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-008',
        'scene': '新增通道',
        'module': '通道设置',
        'title': '新增通道选择已关联计分系统的桌台后比分条同步显示正确',
        'pre': '已打开新增通道弹窗，存在已关联计分系统的桌台',
        'steps': '1. 点击「比分条同步」下拉选择框\n2. 选择一个已关联计分系统的桌台',
        'expects': '1. 下拉列表展示所有桌台选项\n2. 选中后显示「当前比分同步：桌台名称（SN）」',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-009',
        'scene': '新增通道',
        'module': '通道设置',
        'title': '新增通道选择未关联计分系统的桌台后显示引导提示',
        'pre': '已打开新增通道弹窗，存在未关联计分系统的桌台',
        'steps': '1. 点击「比分条同步」下拉选择框\n2. 选择一个未关联计分系统的桌台',
        'expects': '1. 下拉列表展示桌台选项\n2. 选中后显示「当前桌台未绑定计分系统，请前往绑定」',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-010',
        'scene': '新增通道',
        'module': '通道设置',
        'title': '新增通道选择比分条样式1或样式2后保存生效',
        'pre': '已打开新增通道弹窗',
        'steps': '1. 点击「比分条样式」选择框\n2. 选择样式1\n3. 填写其他必填字段\n4. 点击保存',
        'expects': '1. 下拉显示样式1、样式2选项\n2. 选中样式1\n3. 保存成功后通道详情中比分条样式为样式1',
        'priority': 'P2',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-011',
        'scene': '新增通道',
        'module': '通道设置',
        'title': '新增通道实时预览开关默认开启状态',
        'pre': '已打开新增通道弹窗',
        'steps': '1. 打开新增通道弹窗\n2. 查看实时预览开关默认状态',
        'expects': '1. 实时预览开关默认为开启状态',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-012',
        'scene': '编辑通道',
        'module': '通道设置',
        'title': '编辑通道修改通道名称后保存成功',
        'pre': '已创建通道「摄像头1」',
        'steps': '1. 在通道列表中找到「摄像头1」\n2. 点击操作列「编辑」\n3. 修改通道名称为「吧台摄像头」\n4. 点击保存',
        'expects': '1. 打开编辑通道弹窗，各字段预填当前通道数据\n2. 修改名称后保存成功\n3. 列表中通道名称更新为「吧台摄像头」',
        'priority': 'P0',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-013',
        'scene': '编辑通道',
        'module': '通道设置',
        'title': '编辑通道修改主/子码流地址后保存成功',
        'pre': '已创建通道，弹窗中码流地址可编辑',
        'steps': '1. 打开编辑通道弹窗\n2. 修改主码流地址\n3. 修改子码流地址\n4. 点击保存',
        'expects': '1. 主码流地址和子码流地址均可编辑\n2. 保存成功，通道详情中显示更新后的地址',
        'priority': 'P0',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-014',
        'scene': '编辑通道',
        'module': '通道设置',
        'title': '编辑通道切换比分条同步桌台后保存生效',
        'pre': '已创建通道并绑定了桌台A',
        'steps': '1. 打开编辑通道弹窗\n2. 将比分条同步从桌台A切换为桌台B\n3. 点击保存',
        'expects': '1. 桌台B已关联计分系统时显示「当前比分同步：桌台B（SN）」\n2. 桌台B未关联时显示「当前桌台未绑定计分系统，请前往绑定」\n3. 保存成功',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-015',
        'scene': '编辑通道',
        'module': '通道设置',
        'title': '编辑通道关闭实时预览开关后保存生效',
        'pre': '已创建通道，实时预览默认为开启',
        'steps': '1. 打开编辑通道弹窗\n2. 关闭实时预览开关\n3. 点击保存',
        'expects': '1. 开关变为关闭状态\n2. 保存成功，列表实时预览列显示关闭\n3. 该通道不在实时预览页面显示',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-016',
        'scene': '编辑通道',
        'module': '通道设置',
        'title': '编辑通道弹窗预填当前通道所有数据',
        'pre': '已创建通道包含完整信息',
        'steps': '1. 点击某通道的「编辑」按钮\n2. 查看弹窗各字段',
        'expects': '1. 通道名称预填当前名称\n2. 主码流地址预填当前地址\n3. 子码流地址预填当前地址\n4. 比分条同步预填当前绑定桌台\n5. 实时预览开关预填当前状态\n6. 比分条样式预填当前选择',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-017',
        'scene': '详情查看',
        'module': '通道设置',
        'title': '通道详情弹窗所有字段以只读方式展示',
        'pre': '已创建通道',
        'steps': '1. 在通道列表点击某通道的「查看详情」\n2. 查看弹窗内容',
        'expects': '1. 弹窗显示通道名称（只读）\n2. 主码流地址（只读）\n3. 子码流地址（只读）\n4. 比分条同步（只读）\n5. 当前比分同步显示桌台名（SN）（只读）\n6. 实时预览状态（只读）\n7. 所有字段不可编辑',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-018',
        'scene': '删除通道',
        'module': '通道设置',
        'title': '删除通道确认后通道从列表中移除',
        'pre': '已创建通道「测试通道」',
        'steps': '1. 在通道列表点击「测试通道」行的「删除」\n2. 查看确认弹窗\n3. 点击确认删除',
        'expects': '1. 弹出确认弹窗，文案为「确认删除「测试通道」？」\n2. 确认后弹窗关闭\n3. 通道从列表中移除',
        'priority': 'P0',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-019',
        'scene': '删除通道',
        'module': '通道设置',
        'title': '删除通道点击取消后通道保留',
        'pre': '已创建通道',
        'steps': '1. 点击某通道的「删除」\n2. 在确认弹窗中点击取消',
        'expects': '1. 弹窗关闭\n2. 通道仍然存在于列表中',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-020',
        'scene': '启用/停用',
        'module': '通道设置',
        'title': '勾选通道后点击启用按钮通道状态变为启用',
        'pre': '已创建通道且当前为停用状态',
        'steps': '1. 勾选目标通道的复选框\n2. 点击顶部「启用」按钮',
        'expects': '1. 复选框被选中\n2. 通道状态变为启用',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-021',
        'scene': '启用/停用',
        'module': '通道设置',
        'title': '勾选通道后点击停用按钮通道状态变为停用',
        'pre': '已创建通道且当前为启用状态',
        'steps': '1. 勾选目标通道的复选框\n2. 点击顶部「停用」按钮',
        'expects': '1. 复选框被选中\n2. 通道状态变为停用',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-022',
        'scene': '批量操作',
        'module': '通道设置',
        'title': '批量选择多个通道后批量启用成功',
        'pre': '存在多个停用状态的通道',
        'steps': '1. 勾选多个停用通道的复选框\n2. 点击顶部「启用」按钮',
        'expects': '1. 所有勾选的通道状态变为启用',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-023',
        'scene': '批量操作',
        'module': '通道设置',
        'title': '批量选择多个通道后批量停用成功',
        'pre': '存在多个启用状态的通道',
        'steps': '1. 勾选多个启用通道的复选框\n2. 点击顶部「停用」按钮',
        'expects': '1. 所有勾选的通道状态变为停用',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-024',
        'scene': '批量操作',
        'module': '通道设置',
        'title': '批量选择多个通道后批量删除成功',
        'pre': '存在多个通道',
        'steps': '1. 勾选多个通道的复选框\n2. 点击顶部「删除」按钮\n3. 确认删除',
        'expects': '1. 弹出确认弹窗\n2. 确认后所有勾选通道从列表中移除',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-025',
        'scene': '实时预览开关',
        'module': '通道设置',
        'title': '通道实时预览开关开启后该通道在实时预览页面可见',
        'pre': '通道实时预览开关已开启',
        'steps': '1. 进入实时预览页面\n2. 查看通道选择列表',
        'expects': '1. 该通道出现在通道选择列表中\n2. 可选择该通道进行预览',
        'priority': 'P0',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-026',
        'scene': '实时预览开关',
        'module': '通道设置',
        'title': '通道实时预览开关关闭后该通道在实时预览页面不可见',
        'pre': '通道实时预览开关已关闭',
        'steps': '1. 进入实时预览页面\n2. 查看通道选择列表',
        'expects': '1. 该通道不出现在通道选择列表中\n2. 无法选择该通道进行预览',
        'priority': 'P0',
        'result': '',
        'remark': ''
    },

    # ========== ② 实时预览 ==========
    {
        'id': 'TC-027',
        'scene': '分屏切换',
        'module': '实时预览',
        'title': '分屏样式切换为1分屏时显示单通道全屏画面',
        'pre': '已进入实时预览页面，至少有一个通道',
        'steps': '1. 在分屏样式下拉中选择「1分屏」\n2. 选择一个通道',
        'expects': '1. 画面预览区显示单个通道全屏画面\n2. 该通道使用主码流拉流',
        'priority': 'P0',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-028',
        'scene': '分屏切换',
        'module': '实时预览',
        'title': '分屏样式切换为4分屏时同时显示4个通道画面',
        'pre': '已进入实时预览页面，至少有4个通道',
        'steps': '1. 在分屏样式下拉中选择「4分屏」\n2. 选择4个通道',
        'expects': '1. 画面预览区显示4个通道画面\n2. 每个通道使用子码流拉流',
        'priority': 'P0',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-029',
        'scene': '分屏切换',
        'module': '实时预览',
        'title': '分屏样式切换为6分屏时同时显示6个通道画面',
        'pre': '已进入实时预览页面，至少有6个通道',
        'steps': '1. 在分屏样式下拉中选择「6分屏」\n2. 选择6个通道',
        'expects': '1. 画面预览区显示6个通道画面\n2. 每个通道使用子码流拉流',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-030',
        'scene': '分屏切换',
        'module': '实时预览',
        'title': '分屏样式切换为16分屏时同时显示16个通道画面',
        'pre': '已进入实时预览页面，至少有16个通道',
        'steps': '1. 在分屏样式下拉中选择「16分屏」\n2. 选择16个通道',
        'expects': '1. 画面预览区显示16个通道画面\n2. 每个通道使用子码流拉流',
        'priority': 'P2',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-031',
        'scene': '分屏切换',
        'module': '实时预览',
        'title': '分屏样式切换时画面实时切换显示',
        'pre': '已选择4分屏并显示4个通道画面',
        'steps': '1. 将分屏样式从4分屏切换为1分屏',
        'expects': '1. 画面立即切换为单通道全屏显示\n2. 码流从子码流切换为主码流',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-032',
        'scene': '通道选择',
        'module': '实时预览',
        'title': '通道选择列表支持多选通道填入分屏窗口',
        'pre': '已进入实时预览页面',
        'steps': '1. 在通道选择列表中勾选多个通道复选框',
        'expects': '1. 可以同时勾选多个通道\n2. 勾选的通道按选择顺序依次填充预览窗口',
        'priority': 'P0',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-033',
        'scene': '通道选择',
        'module': '实时预览',
        'title': '选择通道数量超过分屏数量时按选择顺序依次填充',
        'pre': '分屏样式为4分屏',
        'steps': '1. 勾选6个通道',
        'expects': '1. 前4个被选中的通道填充到4个预览窗口\n2. 第5、6个通道不显示\n3. 按勾选顺序依次填充',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-034',
        'scene': '通道选择',
        'module': '实时预览',
        'title': '取消已选通道后对应预览窗口恢复为占位图',
        'pre': '4分屏模式下已选择4个通道',
        'steps': '1. 取消勾选其中一个通道',
        'expects': '1. 对应预览窗口恢复为默认占位图\n2. 其余通道画面不受影响',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-035',
        'scene': '码流策略',
        'module': '实时预览',
        'title': '多屏预览时各通道使用子码流降低性能消耗',
        'pre': '4分屏模式已选择4个通道',
        'steps': '1. 查看各通道的拉流地址\n2. 确认subtype参数',
        'expects': '1. 所有通道的拉流地址subtype=1（子码流）\n2. 分辨率为1280×720',
        'priority': 'P0',
        'result': '',
        'remark': '需通过接口或日志验证'
    },
    {
        'id': 'TC-036',
        'scene': '码流策略',
        'module': '实时预览',
        'title': '1分屏全屏显示时通道使用主码流保证画质',
        'pre': '1分屏模式已选择一个通道',
        'steps': '1. 查看通道的拉流地址\n2. 确认subtype参数',
        'expects': '1. 拉流地址subtype=0（主码流）\n2. 分辨率为1920×1080',
        'priority': 'P0',
        'result': '',
        'remark': '需通过接口或日志验证'
    },
    {
        'id': 'TC-037',
        'scene': '加载状态',
        'module': '实时预览',
        'title': '获取画面延迟时窗口显示loading图标和loading文字',
        'pre': '已选择通道正在加载画面',
        'steps': '1. 选择通道后观察画面加载过程',
        'expects': '1. 窗口中显示loading图标\n2. 显示「loading……」文字\n3. 同时显示小超logo',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-038',
        'scene': '异常状态',
        'module': '实时预览',
        'title': '通道连接异常时窗口显示错误提示信息',
        'pre': '通道RTSP地址不可达或网络异常',
        'steps': '1. 选择一个RTSP地址无效的通道\n2. 观察预览窗口',
        'expects': '1. 窗口显示报错提示\n2. 提示文案为「当前通道连接异常，请检查网络/RTSP地址」',
        'priority': 'P0',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-039',
        'scene': '音频策略',
        'module': '实时预览',
        'title': '实时预览播放器默认音频输出为静音',
        'pre': '已进入实时预览页面，通道画面正常显示',
        'steps': '1. 观察画面播放时的音频状态\n2. 检查播放器音量设置',
        'expects': '1. 播放器默认处于静音状态\n2. 无音频输出',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-040',
        'scene': '局域网提示',
        'module': '实时预览',
        'title': '非同一局域网下显示局域网连接提示',
        'pre': '收银电脑与监控设备不在同一局域网',
        'steps': '1. 进入实时预览页面',
        'expects': '1. 页面显示提示：「如需使用监控中心功能需保持当前电脑与监控处于同一局域网内。」',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },

    # ========== ③ 导播台 ==========
    {
        'id': 'TC-041',
        'scene': '通道选择',
        'module': '导播台',
        'title': '导播台通道选择仅支持单选通道',
        'pre': '已进入导播台页面',
        'steps': '1. 在通道列表尝试勾选多个通道',
        'expects': '1. 只能选择一个通道\n2. 选择新通道时自动取消之前的选择',
        'priority': 'P0',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-042',
        'scene': '通道选择',
        'module': '导播台',
        'title': '选择通道后画面预览区显示该通道画面',
        'pre': '已进入导播台页面',
        'steps': '1. 在通道列表选择一个通道',
        'expects': '1. 画面预览区（1536×856）显示该通道的监控画面',
        'priority': 'P0',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-043',
        'scene': '虚拟输出',
        'module': '导播台',
        'title': '点击虚拟输出按钮后系统生成虚拟摄像头设备',
        'pre': '已选择通道并显示画面',
        'steps': '1. 点击「虚拟输出」按钮\n2. 查看系统设备列表',
        'expects': '1. 系统生成虚拟摄像头设备\n2. 虚拟摄像头输出包含摄像头画面',
        'priority': 'P0',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-044',
        'scene': '虚拟输出',
        'module': '导播台',
        'title': '开启虚拟输出后切换通道无需在第三方工具中重新添加信号源',
        'pre': '已开启虚拟输出，OBS已添加虚拟摄像头作为输入源',
        'steps': '1. 在导播台通道列表切换到另一个通道\n2. 查看OBS中的画面',
        'expects': '1. OBS中虚拟摄像头输入源显示切换到新通道的画面\n2. 无需在OBS中重新添加或配置信号输入源',
        'priority': 'P0',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-045',
        'scene': '虚拟输出',
        'module': '导播台',
        'title': '虚拟输出画面包含摄像头画面和比分条',
        'pre': '已开启虚拟输出，通道已绑定比分同步桌台',
        'steps': '1. 查看虚拟摄像头输出画面',
        'expects': '1. 画面包含摄像头原始画面\n2. 画面叠加比分条信息',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-046',
        'scene': '划线工具',
        'module': '导播台',
        'title': '划线工具支持在画面上绘制直线',
        'pre': '已进入导播台，画面预览区显示通道画面',
        'steps': '1. 点击「划线工具」\n2. 选择直线绘制\n3. 在画面上拖动绘制直线',
        'expects': '1. 划线工具面板展开\n2. 可选择直线绘制模式\n3. 画面上显示绘制的直线',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-047',
        'scene': '划线工具',
        'module': '导播台',
        'title': '划线工具支持在画面上绘制矩形',
        'pre': '已进入导播台，画面预览区显示通道画面',
        'steps': '1. 点击「划线工具」\n2. 选择矩形绘制\n3. 在画面上拖动绘制矩形',
        'expects': '1. 可选择矩形绘制模式\n2. 画面上显示绘制的矩形',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-048',
        'scene': '划线工具',
        'module': '导播台',
        'title': '划线工具支持在画面上绘制圆形',
        'pre': '已进入导播台，画面预览区显示通道画面',
        'steps': '1. 点击「划线工具」\n2. 选择圆形绘制\n3. 在画面上拖动绘制圆形',
        'expects': '1. 可选择圆形绘制模式\n2. 画面上显示绘制的圆形',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-049',
        'scene': '划线工具',
        'module': '导播台',
        'title': '按Esc键一键清除所有划线',
        'pre': '已在画面上绘制了多条直线、矩形、圆形',
        'steps': '1. 按下Esc键',
        'expects': '1. 画面上所有划线被清除\n2. 恢复为干净的通道画面',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-050',
        'scene': '划线工具',
        'module': '导播台',
        'title': '按Ctrl+Z撤销上一步划线操作',
        'pre': '已在画面上依次绘制了直线、矩形、圆形',
        'steps': '1. 按下Ctrl+Z',
        'expects': '1. 最后绘制的圆形被撤销\n2. 直线和矩形保留',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-051',
        'scene': '多路推流',
        'module': '导播台',
        'title': '新增推流配置后显示推流信息',
        'pre': '已进入导播台页面',
        'steps': '1. 在多路推流区域点击「+ 新增推流」\n2. 画面选择下拉选择通道\n3. 输入RTMP推流地址\n4. 查看推流配置列表',
        'expects': '1. 新增推流配置行\n2. 画面选择下拉显示已选通道\n3. 推流地址显示输入的RTMP地址\n4. 流通道状态显示「未推流」',
        'priority': 'P0',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-052',
        'scene': '多路推流',
        'module': '导播台',
        'title': '推流配置画面选择下拉显示可选通道',
        'pre': '已新增推流配置',
        'steps': '1. 点击推流配置的「画面选择」下拉框',
        'expects': '1. 下拉列表显示所有可用通道\n2. 可选择任意通道作为推流画面源',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-053',
        'scene': '多路推流',
        'module': '导播台',
        'title': '输入RTMP推流地址后格式校验通过',
        'pre': '已新增推流配置',
        'steps': '1. 在推流地址输入框输入「rtmp://tx.direct.huya.com/huyalive/xxx」\n2. 查看地址是否被接受',
        'expects': '1. RTMP协议地址被正确接受\n2. 地址格式校验通过',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-054',
        'scene': '多路推流',
        'module': '导播台',
        'title': '推流状态从「未推流」切换为「推流中」',
        'pre': '已配置推流地址',
        'steps': '1. 点击开始推流',
        'expects': '1. 流通道状态从「未推流」变为「推流中」\n2. 推流正常进行',
        'priority': 'P0',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-055',
        'scene': '多路推流',
        'module': '导播台',
        'title': '删除推流配置后该配置从列表中移除',
        'pre': '已有推流配置',
        'steps': '1. 点击推流配置的「删除」按钮',
        'expects': '1. 该推流配置从多路推流列表中移除',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },

    # ========== ④ 缺省显示 ==========
    {
        'id': 'TC-056',
        'scene': '画面占位',
        'module': '缺省显示',
        'title': '分屏窗口未使用时显示默认占位图编号',
        'pre': '4分屏模式只选择了1个通道',
        'steps': '1. 进入实时预览页面\n2. 选择4分屏\n3. 只选择1个通道',
        'expects': '1. 1个窗口显示通道画面\n2. 其余3个窗口显示默认占位图，分别标注编号2、3、4',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-057',
        'scene': '画面占位',
        'module': '缺省显示',
        'title': '分屏窗口全部未使用时显示编号1~N的占位图',
        'pre': '进入实时预览页面未选择任何通道',
        'steps': '1. 进入实时预览页面\n2. 选择4分屏\n3. 不选择任何通道',
        'expects': '1. 所有窗口显示默认占位图\n2. 占位图标注编号1、2、3、4',
        'priority': 'P2',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-058',
        'scene': '加载状态',
        'module': '缺省显示',
        'title': '获取画面延迟时窗口显示loading图标和小超logo',
        'pre': '选择通道后画面正在加载',
        'steps': '1. 选择通道后观察画面加载过程',
        'expects': '1. 窗口显示loading图标\n2. 显示「loading……」文字\n3. 同时显示小超logo',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-059',
        'scene': '异常状态',
        'module': '缺省显示',
        'title': '无法获取画面时窗口显示连接异常报错提示',
        'pre': '通道RTSP地址无效或网络不通',
        'steps': '1. 选择无效RTSP地址的通道\n2. 观察预览窗口显示',
        'expects': '1. 窗口显示报错提示\n2. 文案为「当前通道连接异常，请检查网络/RTSP地址」',
        'priority': 'P0',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-060',
        'scene': '默认音频',
        'module': '缺省显示',
        'title': '实时预览播放器默认音频输出为静音避免影响球房音响',
        'pre': '通道画面正常播放',
        'steps': '1. 观察实时预览页面的音频输出状态',
        'expects': '1. 播放器默认静音\n2. 球房音响无声音输出',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-061',
        'scene': '局域网提示',
        'module': '缺省显示',
        'title': '非同一局域网下显示局域网连接提示文字',
        'pre': '收银电脑与监控设备不在同一局域网',
        'steps': '1. 进入监控中心任意页面',
        'expects': '1. 页面显示提示：「如需使用监控中心功能需保持当前电脑与监控处于同一局域网内。」',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },

    # ========== ⑤ 权限管理 ==========
    {
        'id': 'TC-062',
        'scene': '一级权限',
        'module': '权限管理',
        'title': '拥有监控中心一级权限可进入监控中心模块',
        'pre': '账号岗位权限中已勾选「监控中心」',
        'steps': '1. 使用该账号登录商户后台\n2. 查看导航栏',
        'expects': '1. 导航栏显示「监控中心」入口\n2. 可点击进入监控中心',
        'priority': 'P0',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-063',
        'scene': '一级权限',
        'module': '权限管理',
        'title': '未拥有监控中心一级权限不可进入监控中心模块',
        'pre': '账号岗位权限中未勾选「监控中心」',
        'steps': '1. 使用该账号登录商户后台\n2. 查看导航栏',
        'expects': '1. 导航栏不显示「监控中心」入口\n2. 无法访问监控中心任何页面',
        'priority': 'P0',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-064',
        'scene': '二级权限',
        'module': '权限管理',
        'title': '实时预览页面无需二级权限拥有监控中心一级权限即可访问',
        'pre': '账号岗位权限勾选了「监控中心」但未勾选「实时预览」',
        'steps': '1. 登录商户后台\n2. 尝试进入实时预览页面',
        'expects': '1. 可以正常访问实时预览页面\n2. 页面功能正常使用',
        'priority': 'P0',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-065',
        'scene': '二级权限',
        'module': '权限管理',
        'title': '导播台页面无需二级权限拥有监控中心一级权限即可访问',
        'pre': '账号岗位权限勾选了「监控中心」但未勾选「导播台」',
        'steps': '1. 登录商户后台\n2. 尝试进入导播台页面',
        'expects': '1. 可以正常访问导播台页面\n2. 页面功能正常使用',
        'priority': 'P0',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-066',
        'scene': '二级权限',
        'module': '权限管理',
        'title': '通道设置页面需要二级权限控制',
        'pre': '账号岗位权限勾选了「监控中心」但未勾选「通道设置」',
        'steps': '1. 登录商户后台\n2. 尝试进入通道设置页面',
        'expects': '1. 无法访问通道设置页面\n2. 显示无权限提示或隐藏入口',
        'priority': 'P0',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-067',
        'scene': '三级权限',
        'module': '权限管理',
        'title': '三级权限-新增通道按钮需对应权限才可操作',
        'pre': '账号岗位权限未勾选「新增通道」三级权限',
        'steps': '1. 进入通道设置页面\n2. 查看「+ 新增通道」按钮',
        'expects': '1. 按钮不可点击或不可见\n2. 无法打开新增通道弹窗',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-068',
        'scene': '三级权限',
        'module': '权限管理',
        'title': '三级权限-启用/停用/删除按钮需对应权限才可操作',
        'pre': '账号岗位权限未勾选对应三级权限',
        'steps': '1. 进入通道设置页面\n2. 勾选通道后点击启用/停用/删除按钮',
        'expects': '1. 无权限的按钮不可点击或不可见\n2. 有权限的按钮正常可用',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-069',
        'scene': '三级权限',
        'module': '权限管理',
        'title': '三级权限-预览状态/查看详情/编辑需对应权限才可操作',
        'pre': '账号岗位权限未勾选对应三级权限',
        'steps': '1. 进入通道设置页面\n2. 查看操作列的预览状态/查看详情/编辑按钮',
        'expects': '1. 无权限的操作按钮不可见或不可点击\n2. 有权限的操作正常可用',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
    {
        'id': 'TC-070',
        'scene': '账号隔离',
        'module': '权限管理',
        'title': '不同账号同时使用监控中心互不影响',
        'pre': '账号A和账号B均拥有监控中心权限',
        'steps': '1. 账号A进入实时预览选择通道1\n2. 账号B同时进入实时预览选择通道2\n3. 账号A修改通道设置',
        'expects': '1. 账号A和B各自的选择和操作独立生效\n2. 互不干扰对方的使用',
        'priority': 'P1',
        'result': '',
        'remark': ''
    },
]

# ============================================================
# 冒烟测试用例
# ============================================================

SMOKE_CASES = [
    {
        'id': 'SM-001',
        'scene': '通道管理端到端',
        'module': '通道设置',
        'title': '完整通道管理流程：新增→编辑→查看详情→删除',
        'pre': '已登录商户后台，拥有监控中心全部权限',
        'steps': '1. 进入监控中心-通道设置\n2. 点击「+ 新增通道」\n3. 输入通道名称「测试摄像头」\n4. 输入主码流地址（subtype=0）\n5. 输入子码流地址（subtype=1）\n6. 选择已关联计分系统的桌台\n7. 实时预览开关保持开启\n8. 点击保存\n9. 在列表中点击「编辑」修改通道名称\n10. 保存后点击「查看详情」验证信息\n11. 点击「删除」确认删除',
        'expects': '1. 进入通道设置页面，列表为空或显示已有通道\n2. 弹出新增通道弹窗\n3. 通道名称输入框显示\n4. 主码流地址输入框显示\n5. 子码流地址输入框显示\n6. 显示「当前比分同步：桌台名称（SN）」\n7. 实时预览开关为开启状态\n8. 保存成功，列表中新增「测试摄像头」行\n9. 编辑弹窗预填当前数据\n10. 详情弹窗只读显示所有字段信息\n11. 确认后通道从列表中移除',
        'priority': 'P0',
        'result': '',
        'remark': ''
    },
    {
        'id': 'SM-002',
        'scene': '实时预览端到端',
        'module': '实时预览',
        'title': '完整实时预览流程：选择分屏→选择通道→验证码流→验证缺省态',
        'pre': '已创建多个通道且在线',
        'steps': '1. 进入监控中心-实时预览\n2. 分屏样式选择「4分屏」\n3. 在通道列表勾选4个通道\n4. 验证各通道画面正常显示\n5. 验证码流使用子码流（subtype=1）\n6. 分屏样式切换为「1分屏」\n7. 验证单通道使用主码流（subtype=0）\n8. 选择一个无效RTSP地址的通道\n9. 验证异常状态显示错误提示',
        'expects': '1. 进入实时预览页面\n2. 分屏样式下拉显示4分屏\n3. 4个通道按勾选顺序填充4个预览窗口\n4. 各窗口显示对应通道的监控画面\n5. 拉流地址subtype=1\n6. 画面切换为单通道全屏显示\n7. 拉流地址subtype=0\n8. 选择无效通道\n9. 窗口显示「当前通道连接异常，请检查网络/RTSP地址」',
        'priority': 'P0',
        'result': '',
        'remark': ''
    },
    {
        'id': 'SM-003',
        'scene': '导播台端到端',
        'module': '导播台',
        'title': '完整导播台流程：选择通道→虚拟输出→划线→多路推流',
        'pre': '已创建通道且在线，拥有导播台权限',
        'steps': '1. 进入监控中心-导播台\n2. 在通道列表选择单个通道\n3. 验证画面预览区显示通道画面\n4. 点击「虚拟输出」按钮\n5. 验证虚拟摄像头设备生成\n6. 切换到另一通道\n7. 验证虚拟摄像头输出画面同步切换\n8. 点击「划线工具」绘制直线\n9. 按Ctrl+Z撤销\n10. 按Esc清除所有划线\n11. 在多路推流区新增推流配置\n12. 选择画面、输入RTMP地址\n13. 验证推流状态\n14. 删除推流配置',
        'expects': '1. 进入导播台页面\n2. 仅可选择单个通道\n3. 画面预览区（1536×856）显示通道画面\n4. 弹出虚拟输出选项\n5. 系统生成虚拟摄像头设备\n6. 切换到新通道画面\n7. 虚拟摄像头输出自动切换为新通道画面\n8. 画面上绘制直线\n9. 直线被撤销\n10. 所有划线被清除\n11. 新增推流配置行\n12. 画面选择已选通道，推流地址已填写\n13. 流通道状态显示「未推流」\n14. 推流配置从列表中移除',
        'priority': 'P0',
        'result': '',
        'remark': ''
    },
    {
        'id': 'SM-004',
        'scene': '权限验证端到端',
        'module': '权限管理',
        'title': '完整权限验证流程：一级权限→二级权限→三级权限→账号隔离',
        'pre': '已创建两个测试账号A和B',
        'steps': '1. 账号A岗位权限勾选监控中心（含所有子权限）\n2. 账号A登录验证可进入所有子页面\n3. 创建账号C仅勾选监控中心一级权限\n4. 账号C登录验证实时预览/导播台可访问\n5. 账号C验证通道设置不可访问\n6. 账号A和C同时操作监控中心\n7. 验证互不影响',
        'expects': '1. 账号A权限配置成功\n2. 账号A可进入实时预览、导播台、通道设置\n3. 账号C仅有一级权限\n4. 账号C可正常访问实时预览和导播台\n5. 账号C无法访问通道设置\n6. 两个账号同时使用\n7. 各自操作独立生效，互不干扰',
        'priority': 'P0',
        'result': '',
        'remark': ''
    },
    {
        'id': 'SM-005',
        'scene': '缺省态端到端',
        'module': '缺省显示',
        'title': '完整缺省态验证：占位图→loading→异常→静音→局域网提示',
        'pre': '进入实时预览页面',
        'steps': '1. 选择4分屏不选任何通道\n2. 验证占位图显示\n3. 选择在线通道\n4. 验证loading状态\n5. 选择无效RTSP地址通道\n6. 验证异常状态显示\n7. 验证播放器默认静音\n8. 模拟非局域网环境\n9. 验证局域网提示显示',
        'expects': '1. 进入4分屏模式\n2. 所有窗口显示编号1~4占位图\n3. 选择通道开始加载\n4. 窗口显示loading图标和「loading……」文字\n5. 选择无效通道\n6. 窗口显示「当前通道连接异常，请检查网络/RTSP地址」\n7. 播放器无音频输出\n8. 模拟非局域网\n9. 页面显示「如需使用监控中心功能需保持当前电脑与监控处于同一局域网内。」',
        'priority': 'P0',
        'result': '',
        'remark': ''
    },
]

# ============================================================
# Excel 生成
# ============================================================

SECTIONS_ALL = [
    ('【① 通道设置】', 1),
    ('【② 实时预览】', 27),
    ('【 导播台】', 41),
    ('【④ 缺省显示】', 56),
    ('【⑤ 权限管理】', 62),
]

SECTIONS_SMOKE = [
    ('【⑥ 冒烟测试】', 1),
]

def apply_cell_style(cell, font=None, fill=None, border=None, alignment=None):
    """应用单元格样式"""
    if font:
        cell.font = font
    if fill:
        cell.fill = fill
    if border:
        cell.border = border
    if alignment:
        cell.alignment = alignment

def write_tc_rows(ws, cases, start_row, sections):
    """写入用例行数据"""
    row = start_row

    for section_name, section_start_idx in sections:
        # 写入 Section Header
        ws.cell(row, 1, section_name)
        ws.merge_cells(f'A{row}:J{row}')
        apply_cell_style(ws.cell(row, 1), font=SECTION_FONT, fill=SECTION_FILL, alignment=SECTION_ALIGN)
        row += 1

        # 写入该 Section 的用例
        for case in cases:
            # 判断是否属于当前 section
            case_idx = int(case['id'].split('-')[1])
            if section_start_idx <= case_idx < section_start_idx + 15:  # 近似判断
                pass  # 由外层控制

    return row

def build_all_cases_sheet(ws):
    """构建所有用例 Sheet"""
    # 表头
    headers = ['用例编号', '场景', '所属模块', '用例标题', '前置条件', '操作步骤', '预期结果', '优先级', '执行结果', '备注']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(1, col, header)
        apply_cell_style(cell, font=HEADER_FONT, fill=HEADER_FILL, border=HEADER_BORDER, alignment=HEADER_ALIGN)

    # 列宽
    for col_letter, width in COL_WIDTHS.items():
        ws.column_dimensions[col_letter].width = width

    row = 2

    # 按 Section 分组写入
    section_map = {
        '【① 通道设置】': [c for c in ALL_CASES if c['module'] == '通道设置'],
        '【② 实时预览】': [c for c in ALL_CASES if c['module'] == '实时预览'],
        '【③ 导播台】': [c for c in ALL_CASES if c['module'] == '导播台'],
        '【④ 缺省显示】': [c for c in ALL_CASES if c['module'] == '缺省显示'],
        '【⑤ 权限管理】': [c for c in ALL_CASES if c['module'] == '权限管理'],
    }

    for section_name, cases in section_map.items():
        # Section Header
        ws.cell(row, 1, section_name)
        ws.merge_cells(f'A{row}:J{row}')
        apply_cell_style(ws.cell(row, 1), font=SECTION_FONT, fill=SECTION_FILL, alignment=SECTION_ALIGN)
        row += 1

        # 用例行
        for case in cases:
            values = [
                case['id'],
                case['scene'],
                case['module'],
                case['title'],
                case['pre'],
                case['steps'],
                case['expects'],
                case['priority'],
                case['result'],
                case['remark'],
            ]
            for col, val in enumerate(values, 1):
                cell = ws.cell(row, col, val)
                apply_cell_style(cell, font=TC_FONT, fill=TC_FILL, border=TC_BORDER, alignment=TC_ALIGN)

            # 执行结果列添加数据验证（下拉）
            from openpyxl.worksheet.datavalidation import DataValidation
            dv = DataValidation(type="list", formula1='"通过,失败"', allow_blank=True)
            dv.error = '请选择通过或失败'
            dv.errorTitle = '输入错误'
            dv.prompt = '请选择执行结果'
            dv.promptTitle = '执行结果'
            ws.add_data_validation(dv)
            dv.add(ws.cell(row, 9))

            # 条件格式
            pass_fill_rule = openpyxl.formatting.rule.CellIsRule(
                operator='equal', formula=['"通过"'], fill=PASS_FILL, font=PASS_FONT
            )
            fail_fill_rule = openpyxl.formatting.rule.CellIsRule(
                operator='equal', formula=['"失败"'], fill=FAIL_FILL, font=FAIL_FONT
            )
            ws.conditional_formatting.add(f'I{row}', pass_fill_rule)
            ws.conditional_formatting.add(f'I{row}', fail_fill_rule)

            # 设置行高
            max_lines = max(
                len(case['steps'].split('\n')),
                len(case['expects'].split('\n')),
                2
            )
            row_height = max(25, max_lines * 18)
            ws.row_dimensions[row].height = row_height

            row += 1

def build_smoke_sheet(ws):
    """构建冒烟测试 Sheet"""
    headers = ['用例编号', '场景', '所属模块', '用例标题', '前置条件', '操作步骤', '预期结果', '优先级', '执行结果', '备注']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(1, col, header)
        apply_cell_style(cell, font=HEADER_FONT, fill=HEADER_FILL, border=HEADER_BORDER, alignment=HEADER_ALIGN)

    for col_letter, width in COL_WIDTHS.items():
        ws.column_dimensions[col_letter].width = width

    row = 2

    # Section Header
    ws.cell(row, 1, '【⑥ 冒烟测试】')
    ws.merge_cells(f'A{row}:J{row}')
    apply_cell_style(ws.cell(row, 1), font=SECTION_FONT, fill=SECTION_FILL, alignment=SECTION_ALIGN)
    row += 1

    for case in SMOKE_CASES:
        values = [
            case['id'],
            case['scene'],
            case['module'],
            case['title'],
            case['pre'],
            case['steps'],
            case['expects'],
            case['priority'],
            case['result'],
            case['remark'],
        ]
        for col, val in enumerate(values, 1):
            cell = ws.cell(row, col, val)
            apply_cell_style(cell, font=TC_FONT, fill=TC_FILL, border=TC_BORDER, alignment=TC_ALIGN)

        # 数据验证
        from openpyxl.worksheet.datavalidation import DataValidation
        dv = DataValidation(type="list", formula1='"通过,失败"', allow_blank=True)
        ws.add_data_validation(dv)
        dv.add(ws.cell(row, 9))

        # 条件格式
        pass_fill_rule = openpyxl.formatting.rule.CellIsRule(
            operator='equal', formula=['"通过"'], fill=PASS_FILL, font=PASS_FONT
        )
        fail_fill_rule = openpyxl.formatting.rule.CellIsRule(
            operator='equal', formula=['"失败"'], fill=FAIL_FILL, font=FAIL_FONT
        )
        ws.conditional_formatting.add(f'I{row}', pass_fill_rule)
        ws.conditional_formatting.add(f'I{row}', fail_fill_rule)

        max_lines = max(
            len(case['steps'].split('\n')),
            len(case['expects'].split('\n')),
            2
        )
        row_height = max(25, max_lines * 18)
        ws.row_dimensions[row].height = row_height

        row += 1

def main():
    wb = openpyxl.Workbook()

    # Sheet 1: 所有用例
    ws1 = wb.active
    ws1.title = '所有用例'
    build_all_cases_sheet(ws1)

    # Sheet 2: 冒烟测试
    ws2 = wb.create_sheet(title='冒烟测试')
    build_smoke_sheet(ws2)

    output_path = r'H:\work\XC_V2.X.0\监控中心-测试用例.xlsx'
    try:
        wb.save(output_path)
        print(f'成功保存: {output_path}')
        print(f'所有用例 Sheet: {len(ALL_CASES)} 条用例')
        print(f'冒烟测试 Sheet: {len(SMOKE_CASES)} 条用例')
    except PermissionError:
        output_path_temp = r'H:\work\XC_V2.X.0\监控中心-测试用例_temp.xlsx'
        wb.save(output_path_temp)
        print(f'原文件被 WPS 占用，已保存为: {output_path_temp}')

if __name__ == '__main__':
    main()
