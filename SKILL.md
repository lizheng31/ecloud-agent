---
name: ecloud-agent
description: 和云平台查询技能。CLI 优先（90% 场景），Python 脚本仅用于 CLI 无法实现的批量查询、告警汇总、CSV 导出。
metadata:
  cli_path: D:\download\executables\ecloud-cli-windows-amd64\ecloud.exe
  cache_file: C:\Users\Lyzing\.openclaw\workspace\data\cph_instance_cache_all.json
  regions:
    - name: 华东 - 无锡
      id: CIDC-RP-12
    - name: 华南 - 广州
      id: CIDC-RP-2006
    - name: 西北 - 咸阳
      id: CIDC-RP-2011
    - name: 华北 - 廊坊
      id: CIDC-RP-2005
  credentials:
    ak_env: ECLOUD_AK
    sk_env: ECLOUD_SK
    project_name_env: ECLOUD_PROJECT_NAME
    project_id_env: ECLOUD_PROJECT_ID
    iam_host: iam.cidc-rp-12.joint.cmecloud.cn
    lts_host: lts.cidc-rp-12.joint.cmecloud.cn
---

# ⚠️ 安全守则

> **严禁执行任何修改操作！** 本技能**仅限查询**，禁止对和云服务、资源、配置进行任何增加、修改、删除操作。

### 🚫 禁止操作（违者追责）
| 类别 | 示例 |
|------|------|
| **资源操作** | 启动/停止/重启云服务器、云手机、集群 |
| **配置修改** | 修改实例规格、带宽、安全组、参数配置 |
| **资源管理** | 创建/删除/修改/退订实例、磁盘、快照 |
| **账号操作** | 订购/退订服务、修改账号设置 |
| **数据操作** | 删除日志、清理数据、格式化磁盘 |

### ✅ 仅允许操作
| 类型 | 示例 |
|------|------|
| **查询** | List/Show/Describe/Get 类 API |
| **监控数据** | CES 查询监控指标、告警历史 |
| **日志查询** | LTS 查询日志（仅查询） |
| **元数据查询** | 查集群信息、实例列表、配置参数 |

### 💡 触发检查清单
在执行任何 CLI 命令前，先确认：
- [ ] 命令是 `List`/`Show`/`Describe`/`Get` 开头
- [ ] 不包含 `Create`/`Delete`/`Modify`/`Update`/`Start`/`Stop`/`Restart`
- [ ] 不涉及 `--action` 参数中的修改操作

**发现违规命令立即拒绝执行！**

---

# 和云平台查询 Agent (ecloud-agent)

## 🔐 API 鉴权认证（直接调用 API 时使用）

> **CLI 用户无需关心**：使用 `ecloud` CLI 工具时，认证自动处理，跳过本节。
> 
> **Python 脚本用户必读**：直接调用 ecloud API 时需手动获取 Token。

### ecloud 认证方式（与华为云不同）

ecloud（移动云）使用特殊的 AK/SK 认证方式，**不需要签名**：

```python
import requests

AK = "你的 AK"
SK = "你的 SK"
PROJECT_NAME = "CIDC-RP-12"  # 项目名
IAM_HOST = "iam.cidc-rp-12.joint.cmecloud.cn"

# 1. 获取 Token（无需签名）
url = f"https://{IAM_HOST}/v3/auth/tokens"
body = {
    "auth": {
        "identity": {
            "hw_ak_sk": {
                "access": {"key": AK},
                "secret": {"key": SK}
            },
            "methods": ["hw_ak_sk"]
        },
        "scope": {"project": {"name": PROJECT_NAME}}
    }
}

response = requests.post(url, json=body, verify=False)
token = response.headers.get("x-subject-token")

# 2. 使用 Token 调用 API
headers = {"X-Auth-Token": token}
response = requests.get("https://lts.cidc-rp-12.joint.cmecloud.cn/v2/{project_id}/lts/log-groups", headers=headers)
```

### 关键配置

| 配置项 | 值 | 说明 |
|--------|-----|------|
| IAM Host | `iam.cidc-rp-12.joint.cmecloud.cn` | 认证服务地址 |
| LTS Host | `lts.cidc-rp-12.joint.cmecloud.cn` | LTS 服务地址 |
| CES Host | `ces.cidc-rp-12.joint.cmecloud.cn` | 监控服务地址 |
| 项目名 | `CIDC-RP-12` | 华东 - 无锡区域 |
| 认证方式 | `hw_ak_sk` | ecloud 特殊认证类型 |

### 环境变量配置（推荐）

将凭证配置到环境变量，脚本自动读取：

```bash
# Windows PowerShell
$env:ECLOUD_AK="你的 AK"
$env:ECLOUD_SK="你的 SK"
$env:ECLOUD_PROJECT_NAME="CIDC-RP-12"
$env:ECLOUD_PROJECT_ID="0c041f0a3582abcd2fd2c01cc6c3ad5c"

# Linux/macOS
export ECLOUD_AK="你的 AK"
export ECLOUD_SK="你的 SK"
export ECLOUD_PROJECT_NAME="CIDC-RP-12"
export ECLOUD_PROJECT_ID="0c041f0a3582abcd2fd2c01cc6c3ad5c"
```

### 凭证安全

⚠️ **重要安全守则**：
1. **不要硬编码** AK/SK 到代码中
2. **使用环境变量** 或加密配置文件
3. **不要提交到 Git**（添加到 `.gitignore`）
4. **定期轮换** AK/SK

---

## 🎯 核心原则

> **CLI 优先** — 90% 场景使用和云 CLI 工具，Python 脚本仅用于 CLI 无法实现的场景（批量查询、告警汇总、CSV 导出）。

| 场景 | 推荐方式 | 理由 |
|------|---------|------|
| 查询单个实例监控 | CLI | 直接、快速 |
| 查询告警历史 | CLI | 支持翻页 |
| 批量查询（>100 台） | Python 脚本 | 自动并发 + 重试 |
| 告警汇总统计 | Python 脚本 | CLI 无法去重统计 |
| CSV 导出 | Python 脚本 | CLI 不支持导出格式 |

---

## ⚠️ 关键注意事项：CLI 翻页处理

> **重要！** CLI 查询列表时单次最多返回 100 条，**必须手动翻页**，否则数据会严重缺失！

### 需要翻页的 API

| API | 单次上限 | 翻页参数 | 不翻页的后果 |
|-----|---------|---------|-------------|
| `ListCloudPhoneServers` | 100 台 | `--offset=0/100/200...` | 广州少 186 台服务器（79% 数据丢失）❌ |
| `ListCloudPhones` | 100 台 | `--offset=0/100/200...` | 实例数据不完整 |
| `ListAlarmHistories` | 100 条 | `--start=0/100/200...` | 告警记录缺失 |
| `ListLogs` | 100 条 | `--offset=0/100/200...` | 日志数据不完整 |

### 正确的翻页代码（Python）

```python
# ❌ 错误：不翻页，只查 100 台
servers = run_cli(["CPH", "ListCloudPhoneServers", "--cli-region=CIDC-RP-2006", "--limit=100"])
print(f"服务器数：{len(servers)}")  # 输出 50 台（实际 236 台）

# ✅ 正确：循环翻页，查询全部
server_list = []
offset = 0
while True:
    servers = run_cli(["CPH", "ListCloudPhoneServers", "--cli-region=CIDC-RP-2006", "--limit=100", f"--offset={offset}"])
    batch = servers.get("servers", [])
    server_list.extend(batch)
    if len(batch) < 100:  # 最后一页
        break
    offset += 100

print(f"服务器数：{len(server_list)}")  # 输出 236 台 ✅
```

### 实战案例：广州服务器翻页查询

**错误结果（不翻页）：**
```
[广州 CIDC-RP-2006]
服务器数：50 台  ❌
实例数：2,400 台  ❌
```

**正确结果（翻页后）：**
```
[广州 CIDC-RP-2006]
服务器数：236 台  ✅
实例数：14,550 台  ✅
```

**差异：** 不翻页会丢失 **79% 的服务器** 和 **84% 的实例**！

### 翻页模板（直接复制使用）

```python
def list_with_pagination(cli_args, limit=100):
    """通用翻页查询函数"""
    all_items = []
    offset = 0
    while True:
        result = run_cli(cli_args + [f"--offset={offset}", f"--limit={limit}"])
        batch = result.get("items", [])  # 根据实际字段名调整
        all_items.extend(batch)
        if len(batch) < limit:
            break
        offset += limit
    return all_items

# 使用示例
servers = list_with_pagination(["CPH", "ListCloudPhoneServers", "--cli-region=CIDC-RP-2006"])
```

---

## 🚀 快速开始

### 1. 使用实例缓存（0.1 秒获取实例信息）

```python
import json

CACHE_FILE = r"C:\Users\Lyzing\.openclaw\workspace\data\cph_instance_cache_all.json"
with open(CACHE_FILE, "r", encoding="utf-8") as f:
    cache = json.load(f)

# 查询单个实例
info = cache.get("gz-paas-ysj-0130-00082")
# 输出：{"cph_id": "...", "server_id": "...", "region": "CIDC-RP-2006"}

# 按区域筛选
gz_instances = {k: v for k, v in cache.items() if v["region"] == "CIDC-RP-2006"}
print(f"广州实例数：{len(gz_instances)}")  # 15,170 台
```

**缓存优势**：
| 操作 | 缓存查询 | CLI 查询 |
|------|---------|---------|
| 查实例 ID | 0.1 秒 | 10 秒 |
| 按区域筛选 | 0.1 秒 | 30 秒 |
| 模糊搜索 | 0.5 秒 | 30 秒 |

### 2. CLI 查询监控数据（单实例）

```bash
ecloud CES ShowMetricData \
  --cli-region=CIDC-RP-2006 \
  --namespace=SYS.CPH \
  --metric_name=cph_net_rx \
  --dim.0=cph_id,<云机 ID> \
  --dim.1=instance_id,<服务器 ID> \
  --from=1769961600000 \
  --to=1770134399000 \
  --period=3600 \
  --filter=average \
  --cli-output=json
```

### 3. Python 批量查询（多实例）

```bash
# 广州区域 2026 年 2 月全量查询（15,170 台）
python scripts/cph_gz_feb2026_bandwidth_summary.py

# 参数：并发 2-3、重试 5 次、超时 90s
# 成功率：98%+
# 耗时：~300 分钟
```

---

## 📋 场景化使用指南

### 场景 1：查询单实例带宽数据

**步骤**：
1. 从缓存获取实例 ID
2. 调用 CLI 查询监控数据
3. 解析返回的 datapoints

```bash
# 1. 查缓存（Python）
python -c "import json; c=json.load(open('data/cph_instance_cache_all.json')); print(c.get('gz-paas-ysj-0130-00082'))"

# 2. CLI 查询
ecloud CES ShowMetricData \
  --cli-region=CIDC-RP-2006 \
  --namespace=SYS.CPH \
  --metric_name=cph_net_rx \
  --dim.0=cph_id,39134113a77242c195fd2ad57511e709 \
  --dim.1=instance_id,6b3f64e450a94b6e866aa4422506a5cf \
  --from=1769961600000 \
  --to=1770134399000 \
  --period=3600 \
  --cli-output=json
```

**预期返回**：
```json
{
  "datapoints": [
    {"average": 150.18, "timestamp": 1769961600000, "unit": "Byte/s"}
  ],
  "metric_name": "cph_net_rx"
}
```

---

### 场景 2：批量查询区域全量实例

**使用脚本**：`scripts/cph_<region>_feb2026_bandwidth_summary.py`

**关键配置**（成功率 98%+）：
| 参数 | 推荐值 | 说明 |
|------|--------|------|
| 并发线程 | 2-3 | 太高会限流 |
| 重试次数 | 5 | 指数退避（2s × 次数） |
| 读超时 | 90s | CES 响应慢 |
| CLI 重试 | 2 | 网络波动 |

**执行流程**：
1. 从缓存筛选目标区域实例
2. 并发调用 CES API 查询带宽数据
3. 输出 CSV（含 avg/max/p95）
4. 重跑失败和无数据实例

**成功率优化**：
- 首轮：96.3%
- 重跑后：99.9%
- 无数据：0.7%（实例已删除）

---

### 场景 3：查询带宽告警

**CLI 方式**（适合少量查询）：
```bash
# 当前活动告警
ecloud CES ListAlarms \
  --cli-region=CIDC-RP-12 \
  --namespace=SYS.CPH \
  --alarm_status=alarm \
  --cli-output=json

# 告警历史（需翻页，单次最多 100 条）
ecloud CES ListAlarmHistories \
  --cli-region=CIDC-RP-12 \
  --namespace=SYS.CPH \
  --limit=100 \
  --start=0 \
  --cli-output=json
```

**Python 脚本**（适合批量汇总）：
```bash
# 按云机汇总
python scripts/cph/cph_alarm_summary.py \
  --region CIDC-RP-12 \
  --group-by phone \
  --with-names

# 按服务器汇总
python scripts/cph/cph_alarm_summary.py \
  --region CIDC-RP-12 \
  --group-by server \
  --with-names

# 全区域扫描
python scripts/cph/cph_alarm_summary.py \
  --all-regions \
  --group-by region
```

---

### 场景 4：导出 CSV 报告

**使用脚本**：`scripts/ces/ces_export_cph_bandwidth.py`

**输出格式**：
```csv
时间戳，时间，入网带宽 (Mbps),出网带宽 (Mbps)
1769961600000,2026-02-01 00:00:00,0.143,0.141
1769965200000,2026-02-01 01:00:00,0.120,0.136
```

**自动统计**：
- 平均值、峰值、P95
- 峰值时间
- 单位换算（Byte/s → Mbps）

---

### 场景 5：合并多区域数据到 Top500

**使用脚本**：`scripts/merge_gz_to_top500.py`

**执行流程**：
1. 读取现有 Top500（无锡/咸阳/廊坊）
2. 计算广州 Top500（按总带宽排序）
3. 合并后重新排序取 Top500
4. 查询峰值时间（前 20 个采样）

**输出示例**：
| 排名 | 实例名称 | 区域 | 总平均 (Mbps) | 入网峰值时间 | 出网峰值时间 |
|------|---------|------|--------------|-------------|-------------|
| 1 | gz-paas-ysj-0130-00082 | 广州 | 231.84 | 2026-02-17 04:00 | 2026-02-17 02:00 |
| 2 | wx-paas-ysj-0037-00026 | 无锡 | 170.70 | 2026-02-02 00:00 | 2026-02-02 00:00 |

---

## ⚠️ 坑点总结

### CES 查询
| 问题 | 原因 | 解决方案 |
|------|------|---------|
| 返回空数据 | 实例已删除 | 检查实例是否存在 |
| 返回空数据 | 时间范围过期 | 指定有效时间范围 |
| 返回空数据 | 维度错误 | 必须双维度 `cph_id` + `instance_id` |
| API 超时 | CES 响应慢 | 超时设为 90s + 重试 5 次 |
| 限流 | 并发太高 | 降到 2-3 线程 |

### 缓存使用
| 问题 | 解决方案 |
|------|---------|
| 缓存过期 | 每天增量更新 + 每周全量刷新 |
| 实例数 < 10,000 | 重新构建全量缓存 |
| 查询失败 | 检查缓存文件路径 |

### 峰值时间查询
- 需要调用 `ShowMetricData` 获取完整时序（672 个点/实例）
- 全查太慢（210 台 × 2 指标 ≈ 20 分钟）
- **建议**：只查 Top 20-50 个采样，其余标记 N/A

---

## 🔧 常用脚本速查

| 脚本 | 用途 | 耗时 |
|------|------|------|
| `cph_gz_feb2026_bandwidth_summary.py` | 全量查询 | ~300 分钟 |
| `retry_failed_instances.py` | 重跑失败 | ~15 分钟 |
| `merge_gz_to_top500.py` | 合并 Top500 | ~5 分钟 |
| `query_gz_peak_times.py` | 查峰值时间 | ~20 分钟 |
| `cph_alarm_summary.py` | 告警汇总 | ~10 分钟 |
| `ces_export_cph_bandwidth.py` | CSV 导出 | ~5 分钟 |
| `check_progress.py` | 检查进度 | <1 秒 |
| `lts/lts_alarm_query.py` | LTS 告警查询 | <10 秒 |
| `lts/lts_logstream_query.py` | LTS 日志流查询 | <10 秒 |
| `lts/alarm_logstream_mapping.py` | 告警 - 日志流映射 | <5 秒 |

---

## 📊 LTS 日志告警查询

### 使用场景

| 场景 | 推荐方式 |
|------|---------|
| 查询告警规则配置 | `lts_alarm_query.py --action=rules` |
| 查看已触发告警 | `lts_alarm_query.py --action=instances` |
| 查询日志内容 | `lts_alarm_query.py --action=logs --keywords="ERROR"` |
| 导出告警数据 | `lts_alarm_query.py --action=all --json` |

### 快速开始

```bash
# 1. 配置环境变量（首次使用）
$env:ECLOUD_AK="你的 AK"
$env:ECLOUD_SK="你的 SK"
$env:ECLOUD_PROJECT_NAME="CIDC-RP-12"
$env:ECLOUD_PROJECT_ID="0c041f0a3582abcd2fd2c01cc6c3ad5c"

# 2. 查询告警规则
python scripts/lts/lts_alarm_query.py --action=rules

# 3. 查询告警实例
python scripts/lts/lts_alarm_query.py --action=instances

# 4. 查询日志（最近 1 小时 ERROR 关键词）
python scripts/lts/lts_alarm_query.py --action=logs \
  --log-group-id=xxx \
  --log-stream-id=xxx \
  --keywords="ERROR" \
  --hours=1

# 5. 导出全部数据（JSON 格式）
python scripts/lts/lts_alarm_query.py --action=all --json > lts_export.json

---

## 📂 LTS 日志流查询

### 使用场景

| 场景 | 推荐方式 |
|------|---------||
| 浏览所有日志组 | `lts_logstream_query.py --action=groups` |
| 查询日志流列表 | `lts_logstream_query.py --action=streams --group-id=<ID>` |
| 查询日志内容 | `lts_logstream_query.py --action=query --group-id=<ID> --stream-id=<ID>` |
| 交互式查询 | `lts_logstream_query.py` (无参数) |
| 告警规则映射 | `alarm_logstream_mapping.py --action=mapping` |
| 根据告警查日志 | `alarm_logstream_mapping.py --action=query --rule-name=<规则名>` |

### 快速开始

```bash
# 1. 交互式查询（推荐新手）
python scripts/lts/lts_logstream_query.py

# 2. 查询所有日志组
python scripts/lts/lts_logstream_query.py --action=groups

# 3. 查询指定日志组的日志流
python scripts/lts/lts_logstream_query.py \
  --action=streams \
  --group-id=b6b9332b-091f-4b22-b810-264318d2d664

# 4. 查询日志内容（最近 6 小时 ERROR 日志）
python scripts/lts/lts_logstream_query.py \
  --action=query \
  --group-id=b6b9332b-091f-4b22-b810-264318d2d664 \
  --stream-id=a1b2c3d4-e5f6-7890-abcd-ef1234567890 \
  --keywords="ERROR" \
  --hours=6 \
  --limit=500

# 5. 导出日志到文件
python scripts/lts/lts_logstream_query.py \
  --action=query \
  --group-id=<日志组 ID> \
  --stream-id=<日志流 ID> \
  --keywords="EXCEPTION" \
  --hours=24 \
  --output=error_logs.json
```

### 告警规则 - 日志流映射

```bash
# 1. 生成映射表
python scripts/lts/alarm_logstream_mapping.py --action=mapping

# 2. 根据告警规则查询日志
python scripts/lts/alarm_logstream_mapping.py \
  --action=query \
  --rule-name=trade-error-alarm \
  --hours=6 \
  --limit=200
```

### 常见日志组

| 日志组 | 典型日志流 | 用途 |
|--------|-----------|------|
| `lts-trade` | trade-api, trade-order | 核心业务日志 |
| `lts-gateway` | gateway-access, gateway-error | 网关日志 |
| `lts-slow-logs` | mysql-slow, redis-slow | 慢查询日志 |
| `lts-cc-bilog` | cph-controller, cph-agent | 云手机控制日志 |
| `lts-vsbo` | vsbo-api, vsbo-monitor | 虚拟服务器日志 |
| `lts-osbo` | osbo-kernel, osbo-system | 操作系统日志 |

---

## 🐛 故障排查标准流程

```
1️⃣ 收到告警 → 2️⃣ 查询告警规则 → 3️⃣ 生成映射 → 4️⃣ 查询日志 → 5️⃣ 分析定位
```

详见：[LTS 日志流查询使用指南](references/lts-logstream-guide.md)

---

# 6. 交互式菜单
python scripts/lts/lts_alarm_query.py --interactive
```

### 输出示例

**告警规则统计**：
```
✅ 找到 168 条告警规则
状态：{'RUNNING': 138, 'STOPPING': 30}
级别：{'CRITICAL': 115, 'MAJOR': 32, 'MINOR': 21}
```

**告警规则详情**：
```
┌─ 规则 1: nginx-prod 测试错误日志告警
│  ID: 6a2445ca-a642-4b25-bdba-703e10fa19ba
│  状态：STOPPING  级别：MAJOR
│  条件 (1 个):
│    [1] 日志流：lts-topic-ysj-xnl-pro-nginx
│        关键词：pushgw-ysj
│        条件：> 10 条
└─
```

### API 端点

| 功能 | URI | 方法 |
|------|-----|------|
| 获取 Token | `/v3/auth/tokens` | POST |
| 查询告警规则 | `/v2/{project_id}/lts/alarms/keywords-alarm-rule` | GET |
| 查询告警实例 | `/v2/{project_id}/{domain_id}/lts/alarms/sql-alarm/query` | POST |
| 查询日志组 | `/v2/{project_id}/lts/log-groups` | GET |
| 查询日志流 | `/v2/{project_id}/lts/log-streams` | GET |
| 查询日志内容 | `/v2/{project_id}/lts/logs/query` | POST |

---

## 📁 目录结构

```
ecloud-agent/
├── SKILL.md                  # 本文档
├── scripts/
│   ├── ces/                  # CES 数据导出
│   │   ├── ces_export.py
│   │   ├── ces_export_cph_bandwidth.py
│   │   └── build_instance_cache.py
│   ├── cph/                  # CPH 告警汇总
│   │   └── cph_alarm_summary.py
│   └── lts/                  # LTS 日志告警查询
│       └── lts_alarm_query.py
├── references/
│   ├── lts-api.md            # LTS API 参考
│   └── metrics.md            # 监控指标说明
└── data/
    └── cph_instance_cache_all.json  # 实例缓存
```

---

## 📖 实战案例：广州 2026-02 全量查询

### 任务背景
查询广州区域 2026 年 2 月全量云手机带宽数据（15,170 台），并合并到全国 Top500。

### 执行结果
| 指标 | 数值 |
|------|------|
| 广州全量实例 | 15,170 台 |
| 有 2 月数据 | 15,059 台 (99.3%) |
| 无数据（已删除） | 111 台 (0.7%) |
| Top500 广州占比 | 210 台 (42.0%) |

### 输出文件
1. `reports/gz_cph_bandwidth_final_2026-02.csv` - 广州全量
2. `reports/bandwidth_top500_202602_with_peak_time_and_gz_full.csv` - 合并 Top500

---

## 📋 区域配置

| 区域名 | 区域 ID | CLI 参数 |
|--------|---------|----------|
| 华东 - 无锡 | CIDC-RP-12 | `--cli-region=CIDC-RP-12` |
| 华南 - 广州 | CIDC-RP-2006 | `--cli-region=CIDC-RP-2006` |
| 西北 - 咸阳 | CIDC-RP-2011 | `--cli-region=CIDC-RP-2011` |
| 华北 - 廊坊 | CIDC-RP-2005 | `--cli-region=CIDC-RP-2005` |

---

## 🔑 关键知识点

1. **监控维度**：云手机 = `cph_id` + `instance_id`（双维度）
2. **指标名称**：`cph_net_rx`（入网）/ `cph_net_tx`（出网）
3. **时间戳**：毫秒单位（`1769961600000`）
4. **CLI 路径**：`D:\download\executables\ecloud-cli-windows-amd64\ecloud.exe`
5. **单位换算**：`1 Mbps = 1000000 Byte/s`

---

**最后更新**：2026-04-01  
**维护者**：ecloud-agent  
**新增功能**：LTS 日志告警查询（API 直接调用认证方式）
