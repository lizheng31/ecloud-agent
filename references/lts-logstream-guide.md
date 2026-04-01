# LTS 日志流查询使用指南

## 📚 目录

1. [快速开始](#快速开始)
2. [查询日志组](#查询日志组)
3. [查询日志流](#查询日志流)
4. [查询日志内容](#查询日志内容)
5. [告警规则与日志流映射](#告警规则与日志流映射)
6. [故障排查流程](#故障排查流程)

---

## 🚀 快速开始

### 1. 配置环境变量

```powershell
# PowerShell
$env:ECLOUD_AK="你的 AK"
$env:ECLOUD_SK="你的 SK"
$env:ECLOUD_PROJECT_NAME="CIDC-RP-12"
$env:ECLOUD_PROJECT_ID="0c041f0a3582abcd2fd2c01cc6c3ad5c"
```

### 2. 运行交互式查询

```bash
cd scripts/lts
python lts_logstream_query.py
```

---

## 📂 查询日志组

### 命令模式

```bash
# 查询所有日志组
python lts_logstream_query.py --action=groups

# 导出到 JSON
python lts_logstream_query.py --action=groups --output=log_groups.json
```

### 输出示例

```
📊 找到 5 个日志组

ID                                       名称                           TTL    创建时间
----------------------------------------------------------------------------------------------------
b6b9332b-091f-4b22-b810-264318d2d664     lts-trade                      7      2026-03-15 10:30
c54dbc58-0fd8-48ed-b007-6d54981427a7     lts-gateway                    7      2026-03-14 09:15
...
```

### 常见日志组

| 日志组名称 | 用途 | 典型日志流 |
|-----------|------|-----------|
| `lts-trade` | 核心业务日志 | trade-api, trade-order, trade-payment |
| `lts-gateway` | 网关日志 | gateway-access, gateway-error |
| `lts-slow-logs` | 慢查询日志 | mysql-slow, redis-slow |
| `lts-cc-bilog` | 云手机控制日志 | cph-controller, cph-agent |
| `lts-vsbo` | 虚拟服务器日志 | vsbo-api, vsbo-monitor |
| `lts-osbo` | 操作系统日志 | osbo-kernel, osbo-system |

---

## 📋 查询日志流

### 命令模式

```bash
# 查询指定日志组下的所有日志流
python lts_logstream_query.py --action=streams --group-id=<日志组 ID>

# 导出到 JSON
python lts_logstream_query.py --action=streams --group-id=<日志组 ID> --output=log_streams.json
```

### 输出示例

```
📊 [lts-trade] 找到 12 个日志流

ID                                       名称                              过滤器  创建时间
--------------------------------------------------------------------------------------------------------------
a1b2c3d4-...                             trade-api                         2       2026-03-15 10:35
e5f6g7h8-...                             trade-order                       1       2026-03-15 10:36
...
```

---

## 🔍 查询日志内容

### 命令模式

```bash
# 查询最近 1 小时的日志（默认 100 条）
python lts_logstream_query.py --action=query \
  --group-id=<日志组 ID> \
  --stream-id=<日志流 ID>

# 查询最近 6 小时，包含关键词 "ERROR"
python lts_logstream_query.py --action=query \
  --group-id=<日志组 ID> \
  --stream-id=<日志流 ID> \
  --keywords="ERROR" \
  --hours=6 \
  --limit=500

# 导出到文件
python lts_logstream_query.py --action=query \
  --group-id=<日志组 ID> \
  --stream-id=<日志流 ID> \
  --keywords="ERROR|EXCEPTION" \
  --hours=24 \
  --output=error_logs.json
```

### 参数说明

| 参数 | 说明 | 默认值 | 最大值 |
|------|------|--------|--------|
| `--group-id` | 日志组 ID（必填） | - | - |
| `--stream-id` | 日志流 ID（必填） | - | - |
| `--keywords` | 搜索关键词（支持正则） | 空 | - |
| `--hours` | 查询最近 N 小时 | 1 | - |
| `--limit` | 返回条数 | 100 | 5000 |
| `--output` | 导出文件路径 | - | - |

### 关键词示例

```bash
# 错误日志
--keywords="ERROR"

# 异常堆栈
--keywords="EXCEPTION|Traceback"

# 特定业务
--keywords="order_id=12345"

# 多关键词（或）
--keywords="ERROR|FATAL|CRITICAL"

# 排除关键词（需要后端支持）
--keywords="ERROR -health_check"
```

---

## 🔗 告警规则与日志流映射

### 从告警规则找到日志流

1. **查询告警规则**

```bash
python lts_alarm_query.py --action=rules --json > alarm_rules.json
```

2. **解析告警规则中的日志流信息**

告警规则包含以下关键字段：
- `log_stream_id` - 日志流 ID
- `log_stream_name` - 日志流名称
- `log_group_id` - 日志组 ID
- `keywords` - 触发告警的关键词
- `severity` - 告警级别（CRITICAL/MAJOR/MINOR）

3. **映射示例**

```python
# 从告警规则提取日志流信息
import json

with open('alarm_rules.json', 'r', encoding='utf-8') as f:
    rules = json.load(f)

for rule in rules:
    print(f"告警规则：{rule['rule_name']}")
    print(f"  日志组：{rule['log_group_name']} ({rule['log_group_id']})")
    print(f"  日志流：{rule['log_stream_name']} ({rule['log_stream_id']})")
    print(f"  关键词：{rule['keywords']}")
    print(f"  级别：{rule['severity']}")
    print()
```

### 常见告警规则与日志流对应关系

| 告警规则名称 | 日志组 | 日志流 | 关键词 | 级别 |
|-------------|--------|--------|--------|------|
| `trade-error-alarm` | lts-trade | trade-api | ERROR, EXCEPTION | CRITICAL |
| `gateway-5xx-alarm` | lts-gateway | gateway-error | 5[0-9]{2} | MAJOR |
| `slow-query-alarm` | lts-slow-logs | mysql-slow | Query_time > 5 | MINOR |
| `cph-heartbeat-fail` | lts-cc-bilog | cph-agent | heartbeat.*timeout | CRITICAL |
| `disk-space-warning` | lts-osbo | osbo-system | disk.*space.*warning | MAJOR |

---

## 🐛 故障排查流程

### 标准流程

```
1. 收到告警
   ↓
2. 查询告警规则详情
   python lts_alarm_query.py --action=rules --json | jq '.[] | select(.rule_name=="告警名称")'
   ↓
3. 获取日志组/日志流 ID
   从告警规则中提取 log_group_id 和 log_stream_id
   ↓
4. 查询告警时间范围内的日志
   python lts_logstream_query.py --action=query \
     --group-id=<log_group_id> \
     --stream-id=<log_stream_id> \
     --keywords="<告警关键词>" \
     --hours=6 \
     --limit=1000
   ↓
5. 分析日志内容
   - 查看错误堆栈
   - 定位故障时间点
   - 识别影响范围
   ↓
6. 关联查询
   - 查询同一时间段的其他日志流
   - 查询上游/下游服务日志
   - 查询 CES 监控指标
   ↓
7. 输出故障报告
```

### 实战案例

#### 案例 1：交易服务 ERROR 告警

```bash
# 1. 查询告警规则
python lts_alarm_query.py --action=rules | Select-String "trade-error"

# 2. 获取日志流信息
# 假设得到：log_group_id=b6b9332b-..., log_stream_id=a1b2c3d4-...

# 3. 查询错误日志（最近 6 小时）
python lts_logstream_query.py --action=query \
  --group-id="b6b9332b-091f-4b22-b810-264318d2d664" \
  --stream-id="a1b2c3d4-e5f6-7890-abcd-ef1234567890" \
  --keywords="ERROR" \
  --hours=6 \
  --limit=500 \
  --output=trade_errors.json

# 4. 分析日志
# 查看 trade_errors.json，定位错误原因
```

#### 案例 2：网关 502 告警

```bash
# 1. 查询网关日志流
python lts_logstream_query.py --action=groups | Select-String "gateway"

# 2. 查询网关错误日志
python lts_logstream_query.py --action=query \
  --group-id="<gateway-group-id>" \
  --stream-id="<gateway-error-stream-id>" \
  --keywords="502|503|504" \
  --hours=1 \
  --limit=200

# 3. 关联查询上游服务
# 根据日志中的 trace_id 或 request_id 追踪完整链路
```

---

## 📊 高级用法

### 1. 批量查询多个日志流

```python
# batch_query.py
import subprocess
import json

log_streams = [
    {"group": "b6b9332b-...", "stream": "a1b2c3d4-...", "name": "trade-api"},
    {"group": "b6b9332b-...", "stream": "e5f6g7h8-...", "name": "trade-order"},
]

for s in log_streams:
    cmd = f"""
    python lts_logstream_query.py --action=query 
      --group-id={s['group']} 
      --stream-id={s['stream']} 
      --keywords="ERROR" 
      --hours=24 
      --limit=100
    """
    subprocess.run(cmd, shell=True)
```

### 2. 定时监控脚本

```python
# monitor_errors.py
import schedule
import time

def check_errors():
    # 每小时检查一次错误日志
    cmd = "python lts_logstream_query.py --action=query --group-id=... --stream-id=... --keywords=ERROR --hours=1"
    result = subprocess.run(cmd, capture_output=True, text=True, shell=True)
    
    if "ERROR" in result.stdout:
        # 发送告警
        send_alert(result.stdout)

schedule.every().hour.do(check_errors)

while True:
    schedule.run_pending()
    time.sleep(60)
```

### 3. 日志分析统计

```python
# analyze_logs.py
import json
from collections import Counter

with open('error_logs.json', 'r', encoding='utf-8') as f:
    logs = json.load(f)

# 统计错误类型
error_types = Counter()
for log in logs:
    content = log.get('content', '')
    if 'NullPointerException' in content:
        error_types['NPE'] += 1
    elif 'TimeoutException' in content:
        error_types['Timeout'] += 1
    elif 'ConnectionError' in content:
        error_types['Connection'] += 1

print("错误类型统计：")
for error_type, count in error_types.most_common():
    print(f"  {error_type}: {count}")
```

---

## ⚠️ 注意事项

### 1. 时间范围限制

- LTS 日志存储时间由日志组的 `ttl_in_days` 决定（通常 7-30 天）
- 查询时间范围不能超过日志存储时间
- 建议查询范围：最近 1-24 小时（性能最佳）

### 2. 查询性能优化

- 使用精确关键词，避免模糊匹配
- 限制返回条数（limit ≤ 500）
- 优先使用日志流 ID 而非名称
- 避免并发查询（可能触发限流）

### 3. 分页查询

单次查询最多返回 5000 条日志，如需更多：

```python
# 使用 line_num 分页
first_page = query_logs(..., limit=1000)
if len(first_page) == 1000:
    last_line_num = first_page[-1]['line_num']
    second_page = query_logs(..., line_num=last_line_num, search_type="forwards")
```

### 4. 认证 Token 有效期

- Token 有效期通常为 24 小时
- 脚本会自动获取新 Token
- 长时间运行的任务需要定期刷新 Token

---

## 🔧 故障排除

### 问题 1：401 认证失败

```
原因：AK/SK 错误或 Token 过期
解决：
1. 检查环境变量 ECLOUD_AK 和 ECLOUD_SK
2. 确认 AK/SK 与区域匹配
3. 重新获取 Token
```

### 问题 2：404 资源不存在

```
原因：日志组/日志流 ID 错误
解决：
1. 使用 --action=groups 确认日志组存在
2. 使用 --action=streams 确认日志流存在
3. 检查 Project ID 是否正确
```

### 问题 3：查询返回空数据

```
可能原因：
1. 时间范围内无日志 → 扩大时间范围
2. 关键词不匹配 → 简化关键词
3. 日志已过期 → 检查日志组 TTL
4. 日志流无数据 → 确认服务是否运行
```

### 问题 4：限流错误

```
错误码：429 Too Many Requests
解决：
1. 降低查询频率
2. 减少并发数
3. 添加重试逻辑（指数退避）
```

---

## 📖 相关文档

- [LTS 告警规则查询](./lts-alarm-query.md)
- [CES 监控查询](../ces/ces-export.md)
- [和云 API 文档](https://ecloud.10086.cn/help/doc-detail?productId=123)

---

**最后更新**: 2026-04-01  
**维护者**: ecloud-agent
