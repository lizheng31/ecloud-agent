# LTS 日志流查询 - 快速开始

## 🎯 核心功能

基于 LTS 告警规则，快速查询关联日志流，实现故障定位。

---

## ⚡ 3 分钟上手

### 步骤 1：配置环境变量（1 分钟）

```powershell
# PowerShell
$env:ECLOUD_AK="你的 AK"
$env:ECLOUD_SK="你的 SK"
$env:ECLOUD_PROJECT_NAME="CIDC-RP-12"
$env:ECLOUD_PROJECT_ID="0c041f0a3582abcd2fd2c01cc6c3ad5c"
```

### 步骤 2：查看告警规则（30 秒）

```bash
cd scripts/lts
python lts_alarm_query.py --action=rules
```

### 步骤 3：生成告警 - 日志流映射（30 秒）

```bash
python alarm_logstream_mapping.py --action=mapping
```

输出示例：
```
📊 告警规则 - 日志流映射表 (共 15 条)

告警规则                  日志组                日志流                级别        状态
------------------------------------------------------------------------------------
trade-error-alarm        lts-trade            trade-api            CRITICAL    RUNNING
gateway-5xx-alarm        lts-gateway          gateway-error        MAJOR       RUNNING
slow-query-alarm         lts-slow-logs        mysql-slow           MINOR       RUNNING
```

### 步骤 4：根据告警查询日志（1 分钟）

```bash
# 方式 A：根据告警规则名称查询（推荐）
python alarm_logstream_mapping.py --action=query --rule-name=trade-error-alarm --hours=6

# 方式 B：手动查询指定日志流
python lts_logstream_query.py --action=query \
  --group-id=b6b9332b-091f-4b22-b810-264318d2d664 \
  --stream-id=a1b2c3d4-e5f6-7890-abcd-ef1234567890 \
  --keywords="ERROR" \
  --hours=6 \
  --limit=500
```

---

## 📋 常用命令速查

### 查询日志组

```bash
# 列出所有日志组
python lts_logstream_query.py --action=groups

# 导出到 JSON
python lts_logstream_query.py --action=groups --output=log_groups.json
```

### 查询日志流

```bash
# 查询指定日志组下的所有日志流
python lts_logstream_query.py --action=streams --group-id=<日志组 ID>
```

### 查询日志内容

```bash
# 查询最近 1 小时的日志
python lts_logstream_query.py --action=query \
  --group-id=<日志组 ID> \
  --stream-id=<日志流 ID>

# 查询最近 6 小时的 ERROR 日志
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
  --keywords="EXCEPTION" \
  --hours=24 \
  --output=error_logs.json
```

### 告警规则映射

```bash
# 生成映射表
python alarm_logstream_mapping.py --action=mapping

# 根据告警规则查询日志
python alarm_logstream_mapping.py --action=query \
  --rule-name=<告警规则名称> \
  --hours=6 \
  --limit=200
```

### 交互式查询（新手推荐）

```bash
# 无参数启动交互式模式
python lts_logstream_query.py
```

---

## 🔍 故障排查流程

### 标准流程

```
1. 收到告警通知
   ↓
2. 查询告警规则
   python alarm_logstream_mapping.py --action=mapping
   ↓
3. 根据规则查询日志
   python alarm_logstream_mapping.py --action=query --rule-name=<规则名>
   ↓
4. 分析日志内容
   - 查看错误堆栈
   - 定位故障时间
   - 识别影响范围
   ↓
5. 关联查询
   - 查询同时间段其他日志流
   - 查询上游/下游服务
   - 查询 CES 监控指标
```

### 实战案例

#### 案例：交易服务 ERROR 告警

```bash
# 1. 查看告警规则
python lts_alarm_query.py --action=rules | Select-String "trade-error"

# 2. 生成映射表
python alarm_logstream_mapping.py --action=mapping

# 3. 查询日志（自动提取日志流信息）
python alarm_logstream_mapping.py \
  --action=query \
  --rule-name=trade-error-alarm \
  --hours=6 \
  --limit=500

# 4. 导出详细日志
python lts_logstream_query.py \
  --action=query \
  --group-id=<从上一步获取> \
  --stream-id=<从上一步获取> \
  --keywords="ERROR|EXCEPTION" \
  --hours=6 \
  --output=trade_errors.json

# 5. 分析错误类型
python -c "
import json
from collections import Counter
logs = json.load(open('trade_errors.json'))
errors = Counter(l['content'].split('ERROR')[1][:50] for l in logs if 'ERROR' in l['content'])
for e, c in errors.most_common(10):
    print(f'{c}: {e}')
"
```

---

## 📊 常见日志组与关键词

| 日志组 | 典型日志流 | 常见关键词 | 用途 |
|--------|-----------|-----------|------|
| `lts-trade` | trade-api, trade-order | ERROR, EXCEPTION, timeout | 核心业务日志 |
| `lts-gateway` | gateway-access, gateway-error | 5[0-9]{2}, 4[0-9]{2}, refused | 网关日志 |
| `lts-slow-logs` | mysql-slow, redis-slow | Query_time, slow | 慢查询日志 |
| `lts-cc-bilog` | cph-controller, cph-agent | heartbeat, timeout, disconnect | 云手机控制 |
| `lts-vsbo` | vsbo-api, vsbo-monitor | ERROR, failed, exception | 虚拟服务器 |
| `lts-osbo` | osbo-kernel, osbo-system | kernel, disk, memory, warning | 操作系统 |

---

## ⚠️ 注意事项

### 1. 时间范围

- 日志存储时间由日志组 TTL 决定（通常 7-30 天）
- 建议查询范围：最近 1-24 小时（性能最佳）
- 超过存储时间的日志无法查询

### 2. 查询性能

- 单次查询最多返回 5000 条日志
- 建议 limit 设置为 100-500
- 使用精确关键词，避免模糊匹配

### 3. 认证 Token

- Token 有效期 24 小时
- 脚本自动获取新 Token
- 确保 AK/SK 正确配置

### 4. 限流处理

- 避免高频并发查询
- 如遇 429 错误，等待 30 秒后重试
- 建议添加重试逻辑

---

## 📖 详细文档

- [LTS 日志流查询完整指南](references/lts-logstream-guide.md)
- [LTS 告警规则查询](references/lts-api.md)
- [SKILL.md](SKILL.md) - 完整技能说明

---

## 🆘 故障排除

### 问题 1：401 认证失败

```bash
# 检查环境变量
echo $env:ECLOUD_AK
echo $env:ECLOUD_SK

# 确认 AK/SK 正确
# 联系管理员获取正确的 AK/SK
```

### 问题 2：404 资源不存在

```bash
# 确认日志组/日志流 ID 正确
python lts_logstream_query.py --action=groups
python lts_logstream_query.py --action=streams --group-id=<ID>
```

### 问题 3：查询返回空数据

可能原因：
- 时间范围内无日志 → 扩大时间范围
- 关键词不匹配 → 简化关键词
- 日志已过期 → 检查日志组 TTL
- 日志流无数据 → 确认服务是否运行

---

**最后更新**: 2026-04-01  
**维护者**: ecloud-agent
