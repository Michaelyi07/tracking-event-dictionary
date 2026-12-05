# Tracking Event Dictionary — 13 Core Events

schema_version: 1.0 | owner: data-steward-fict-01

All data fictional. Personal-information fields are forbidden; search keywords are allowed.

| Event | Description | Trigger | Page | Auto | Owner | Reviewer | Version | Status |
|---|---|---|---|---|---|---|---|---|
| app_launch | 小程序启动完成，首屏框架加载就绪时上报 | App.onLaunch 完成且首屏渲染就绪 | app | yes | trk-fict-owner-a | data-steward-fict-01 | 1 | active |
| page_view | 用户浏览一个页面时上报 | 页面 onShow 触发且页面可见 | mini-program:any | yes | trk-fict-owner-a | data-steward-fict-01 | 1 | active |
| auth_success | 用户授权登录成功时上报 | 授权回调成功并返回有效会话 | mini-program:auth | no | trk-fict-owner-b | data-steward-fict-01 | 1 | active |
| auth_apply | 用户提交加入会员申请时上报 | 申请表单校验通过并提交 | mini-program:apply | no | trk-fict-owner-b | data-steward-fict-01 | 1 | active |
| resource_view | 用户查看一条资源详情时上报 | 资源详情页 onShow 且 item_id 有效 | mini-program:resource-detail | no | trk-fict-owner-c | data-steward-fict-01 | 1 | active |
| resource_publish | 用户发布一条资源成功时上报 | 发布接口返回成功 | mini-program:resource-publish | no | trk-fict-owner-c | data-steward-fict-01 | 1 | active |
| connect_request | 用户发起资源对接请求时上报 | 对接请求提交成功 | mini-program:connect | no | trk-fict-owner-c | data-steward-fict-01 | 1 | active |
| event_view | 用户查看一条活动详情时上报 | 活动详情页 onShow 且 event_id 有效 | mini-program:event-detail | no | trk-fict-owner-d | data-steward-fict-01 | 1 | active |
| event_register | 用户报名活动时上报 | 报名提交成功 | mini-program:event-register | no | trk-fict-owner-d | data-steward-fict-01 | 1 | active |
| event_checkin | 用户活动现场签到时上报 | 签到校验通过 | mini-program:event-checkin | no | trk-fict-owner-d | data-steward-fict-01 | 1 | active |
| faq_ask | 用户向知识库提问时上报 | 提问提交且返回检索结果 | mini-program:faq | no | trk-fict-owner-e | data-steward-fict-01 | 1 | active |
| faq_feedback | 用户对答案标记是否有用时上报 | 用户点击有用/无用 | mini-program:faq | no | trk-fict-owner-e | data-steward-fict-01 | 1 | active |
| share | 用户分享内容时上报 | 分享面板调用成功 | mini-program:any | no | trk-fict-owner-a | data-steward-fict-01 | 1 | active |

## Property schemas

### app_launch

status: active | version: 1

| Field | Type | Required | Description |
|---|---|---|---|
| launch_source | string | no | 启动来源标识（虚构渠道码），不含个人信息 |

### page_view

status: active | version: 1

| Field | Type | Required | Description |
|---|---|---|---|
| page | string | yes | 页面路径，如 pages/home/index |
| from | string | no | 来源页面路径；允许 page 或 from 携带搜索关键词 |

### auth_success

status: active | version: 1

_No properties._

### auth_apply

status: active | version: 1

| Field | Type | Required | Description |
|---|---|---|---|
| apply_channel | string | no | 申请渠道标识（虚构码） |

### resource_view

status: active | version: 1

| Field | Type | Required | Description |
|---|---|---|---|
| item_id | string | yes | 资源条目 ID（虚构） |
| from | string | no | 进入来源（列表/搜索结果等） |

### resource_publish

status: active | version: 1

| Field | Type | Required | Description |
|---|---|---|---|
| item_id | string | yes | 新发布资源条目 ID（虚构） |
| kind | string | yes | 资源类型枚举：supply\|demand\|service |

### connect_request

status: active | version: 1

| Field | Type | Required | Description |
|---|---|---|---|
| item_id | string | yes | 目标资源条目 ID（虚构） |

### event_view

status: active | version: 1

| Field | Type | Required | Description |
|---|---|---|---|
| event_id | string | yes | 活动 ID（虚构） |

### event_register

status: active | version: 1

| Field | Type | Required | Description |
|---|---|---|---|
| event_id | string | yes | 活动 ID（虚构） |
| signup_state | string | yes | 报名状态枚举：applied\|waitlist\|cancelled |

### event_checkin

status: active | version: 1

| Field | Type | Required | Description |
|---|---|---|---|
| event_id | string | yes | 活动 ID（虚构） |
| method | string | yes | 签到方式枚举：qrcode\|code |

### faq_ask

status: active | version: 1

| Field | Type | Required | Description |
|---|---|---|---|
| question_len | integer | yes | 问题文本字符数（不记录问题原文） |
| hit_faq | boolean | yes | 是否命中知识库条目 |

### faq_feedback

status: active | version: 1

| Field | Type | Required | Description |
|---|---|---|---|
| answer_id | string | yes | 知识库答案 ID（虚构） |
| useful | boolean | yes | 是否有用 |

### share

status: active | version: 1

| Field | Type | Required | Description |
|---|---|---|---|
| page | string | yes | 分享发起页面路径 |
| target_type | string | yes | 分享目标类型枚举：resource\|event\|faq\|page |
| target_id | string | no | 分享目标 ID（虚构） |
