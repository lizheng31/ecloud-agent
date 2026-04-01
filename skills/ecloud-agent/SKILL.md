---
name: ecloud-agent
description: 和云平台查询技能。CLI 优先（90% 场景），Python 脚本仅用于 CLI 无法实现的批量查询、告警汇总、CSV 导出。
metadata:
  cli_path: path/to/ecloud.exe  # 请替换为本地 CLI 路径
  cache_file: ./data/cph_instance_cache_all.json  # 实例缓存文件
  regions:
    - name: 华东 - 无锡
      id: CIDC-RP-12
    - name: 华南 - 广州
      id: CIDC-RP-2006
    - name: 西北 - 咸阳
      id: CIDC-RP-2011
    - name: 华北 - 廊坊
      id: CIDC-RP-2005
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
| `ListCloudPhoneServers` | 100 台 | `--offset=0/100/200...` | 数据丢失 |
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

---

## 🚀 快速开始

### 1. 配置 CLI 路径

在脚本中设置你的 ecloud CLI 路径：
```python
DEFAULT_ECLOUD = r"path\to\ecloud.exe"  # 替换为本地路径
```

### 2. 使用实例缓存

```python
import json

CACHE_FILE = r"./data/cph_instance_cache_all.json"
with open(CACHE_FILE, "r", encoding="utf-8") as f:
    cache = json.load(f)

# 查询单个实例（示例名称）
info = cache.get("your-instance-name")
# 输出：{"cph_id": "...", "server_id": "...", "region": "CIDC-RP-2006"}
```

### 3. CLI 查询监控数据（单实例）

```bash
ecloud CES ShowMetricData \
  --cli-region=CIDC-RP-2006 \
  --namespace=SYS.CPH \
  --metric_name=cph_net_rx \
  --dim.0=cph_id,<云机 ID> \
  --dim.1=instance_id,<服务器 ID> \
  --from=<毫秒时间戳> \
  --to=<毫秒时间戳> \
  --period=3600 \
  --filter=average \
  --cli-output=json
```

---

## 📁 目录结构

```
ecloud-agent/
├── SKILL.md                  # 本文档
├── scripts/
│   ├── ces/
│   │   ├── ces_export.py           # CES 数据导出
│   │   ├── ces_export_cph_bandwidth.py  # CPH 带宽导出
│   │   └── build_instance_cache.py # 构建实例缓存
│   └── cph/
│       └── cph_alarm_summary.py    # CPH 告警汇总
├── references/
│   ├── lts-api.md            # LTS API 参考
│   └── metrics.md            # 监控指标说明
└── data/
    └── cph_instance_cache_all.json  # 实例缓存（需自行生成）
```

---

## 📋 区域配置

| 区域名 | 区域 ID | CLI 参数 |
|--------|---------|----------|
| 华东 - 无锡 | CIDC-RP-12 | `--cli-region=CIDC-RP-12` |
| 华南 - 广州 | CIDC-RP-2006 | `--cli-region=CIDC-RP-2006` |
| 西北 - 咸阳 | CIDC-RP-2011 | `--cli-region=CIDC-RP-2011` |
| 华北 - 廊坊 | CIDC-RP-2005 | `--cli-region=CIDC-RP-2005` |

---

## 🔧 常用脚本

### CPH 告警汇总

```bash
# 按云机汇总
python scripts/cph/cph_alarm_summary.py --region CIDC-RP-12 --group-by phone --with-names

# 按服务器汇总
python scripts/cph/cph_alarm_summary.py --region CIDC-RP-12 --group-by server --with-names

# 全区域扫描
python scripts/cph/cph_alarm_summary.py --all-regions --group-by region
```

### CES 数据导出

```bash
# 导出 CPH 带宽数据
python scripts/ces/ces_export_cph_bandwidth.py
```

---

## ⚙️ 依赖安装

```bash
pip install requests
```

---

**最后更新**：2026-03-12  
**维护者**：ecloud-agent