# 和云LTS API参考

## 查询帐号下所有日志组

### URI
```
GET /v2/{project_id}/groups
```

### 路径参数

| 参数 | 是否必选 | 类型 | 描述 |
|------|---------|------|------|
| project_id | 是 | String | 项目ID（32字符） |

### 请求Header

| 参数 | 是否必选 | 类型 | 描述 |
|------|---------|------|------|
| X-Auth-Token | 是 | String | IAM Token（1000-2000字符） |
| Content-Type | 是 | String | 必须为：application/json;charset=UTF-8 |

### 响应参数（200）

| 参数 | 类型 | 描述 |
|------|------|------|
| log_groups | Array of LogGroup | 日志组信息数组 |

#### LogGroup

| 参数 | 类型 | 描述 |
|------|------|------|
| log_group_id | String | 日志组ID（36字符UUID） |
| log_group_name | String | 日志组名称（1-64字符） |
| ttl_in_days | Integer | 日志存储时间（天，1-365） |
| creation_time | Long | 日志组创建时间（毫秒级时间戳） |
| tag | Map | 日志组标签 |

### 响应示例

```json
{
  "log_groups": [
    {
      "creation_time": 1630547141853,
      "log_group_name": "lts-group-01nh",
      "log_group_id": "b6b9332b-091f-4b22-b810-264318d2d664",
      "ttl_in_days": 7
    }
  ]
}
```

---

## 查询指定日志组下的所有日志流

### URI
```
GET /v2/{project_id}/groups/{log_group_id}/streams
```

### 路径参数

| 参数 | 是否必选 | 类型 | 描述 |
|------|---------|------|------|
| project_id | 是 | String | 项目ID（32字符） |
| log_group_id | 是 | String | 日志组ID（36字符UUID） |

### 请求Header

| 参数 | 是否必选 | 类型 | 描述 |
|------|---------|------|------|
| X-Auth-Token | 是 | String | IAM Token（1000-2000字符） |
| Content-Type | 是 | String | 必须为：application/json;charset=UTF-8 |

### 响应参数（200）

| 参数 | 类型 | 描述 |
|------|------|------|
| log_streams | Array of LogStreamResBody | 日志流信息数组 |

#### LogStreamResBody

| 参数 | 类型 | 描述 |
|------|------|------|
| log_stream_id | String | 日志流ID（36字符UUID） |
| log_stream_name | String | 日志流名称（1-64字符） |
| filter_count | Integer | 过滤器个数（0-5） |
| is_favorite | Boolean | 是否收藏日志流 |
| creation_time | Long | 创建时间（毫秒级时间戳） |
| tag | Map | 日志流所属标签 |

### 响应示例

```json
{
  "log_streams": [
    {
      "creation_time": 1630549842955,
      "log_stream_name": "lts-stream-02kh",
      "log_stream_id": "c54dbc58-0fd8-48ed-b007-6d54981427a7",
      "filter_count": 0
    }
  ]
}
```

---

## 查询日志接口

### URI
```
POST /v2/{project_id}/groups/{log_group_id}/streams/{log_stream_id}/content/query
```

### 路径参数

| 参数 | 是否必选 | 类型 | 描述 |
|------|---------|------|------|
| project_id | 是 | String | 项目ID（32字符） |
| log_group_id | 是 | String | 日志组ID（36字符UUID） |
| log_stream_id | 是 | String | 日志流ID（36字符UUID） |

### 请求Header

| 参数 | 是否必选 | 类型 | 描述 |
|------|---------|------|------|
| X-Auth-Token | 是 | String | IAM Token（1000-2000字符） |
| Content-Type | 是 | String | 必须为：application/json;charset=utf8 |

### 请求Body

| 参数 | 是否必选 | 类型 | 描述 |
|------|---------|------|------|
| start_time | 是 | String | 搜索起始时间（UTC时间，毫秒级） |
| end_time | 是 | String | 搜索结束时间（UTC时间，毫秒级） |
| labels | 否 | Map | 日志过滤条件集合 |
| keywords | 否 | String | 关键词精确搜索 |
| line_num | 否 | String | 日志单行序列号（分页用） |
| is_desc | 否 | Boolean | 顺序/倒序查询，默认false（顺序） |
| search_type | 否 | String | init/forwards/backwards，默认init |
| limit | 否 | Integer | 查询条数，默认5000，建议100，最大5000 |

### 响应参数（200）

| 参数 | 类型 | 描述 |
|------|------|------|
| logs | Array of LogContents | 日志信息数组 |

#### LogContents

| 参数 | 类型 | 描述 |
|------|------|------|
| content | String | 日志原数据（1-10000字符） |
| line_num | String | 日志单行序列号（19字符） |
| labels | Map | 该条日志包含的labels |

### 错误码

| 状态码 | 描述 |
|--------|------|
| 200 | 请求成功 |
| 400 | BadRequest - 非法请求 |
| 401 | AuthFailed - 鉴权失败 |
| 403 | Forbidden - 拒绝访问 |
| 500 | InternalServerError - 服务内部错误 |
| 503 | ServiceUnavailable - 服务不可用 |

### 请求示例

#### 首次查询
```json
{
  "start_time": 1595659200000,
  "end_time": 1595659500000,
  "labels": {
    "hostName": "ecs-kwxtest"
  },
  "keywords": "log",
  "limit": 10
}
```

#### 分页查询（向前）
```json
{
  "start_time": 1595659200000,
  "end_time": 1595659500000,
  "keywords": "log",
  "line_num": "1595659490239433658",
  "is_desc": false,
  "search_type": "forwards",
  "limit": 3
}
```

### 响应示例

```json
{
  "logs": [
    {
      "content": "2020-07-25/14:44:42 this log is Error NO 1\n",
      "labels": {
        "hostName": "ecs-kwxtest",
        "hostIP": "192.168.0.156",
        "appName": "default_appname"
      },
      "line_num": "1595659490239433654"
    }
  ]
}
```
