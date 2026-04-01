# 云手机实例缓存维护指南

## 📊 缓存概述

| 项目 | 数值 |
|------|------|
| **缓存文件** | `data/cph_instance_cache_all.json` |
| **覆盖区域** | 4 个（无锡/广州/咸阳/廊坊） |
| **实例总数** | ~11,670 台 |
| **服务器数** | ~184 台 |
| **文件大小** | ~2.4 MB |
| **查询速度** | <0.1 秒 |

---

## 🔄 更新策略

### 混合模式（推荐）

| 更新类型 | 触发条件 | 耗时 | 说明 |
|---------|---------|------|------|
| **增量更新** | 每天 03:00 | ~5-10 秒 | 检查服务器变化 |
| **全量刷新** | 每周日 04:00 | ~2-3 分钟 | 确保数据一致性 |
| **按需刷新** | 查询时缓存不存在 | ~30 秒/区域 | 自动刷新缺失区域 |

---

## 🛠️ 维护命令

### 1. 增量更新（日常使用）

```bash
python skills/ecloud-agent/scripts/ces/incremental_cache_update.py
```

**适用场景**：
- ✅ 每天自动执行
- ✅ 新增/删除服务器时
- ✅ 快速同步变化

**预计耗时**：
- 无变化：~5 秒
- 新增 1 台服务器：~5.5 秒
- 新增 10 台服务器：~10 秒

---

### 2. 全量刷新（定期维护）

```bash
python skills/ecloud-agent/scripts/ces/build_instance_cache.py
```

**适用场景**：
- ✅ 每周执行一次
- ✅ 缓存文件损坏时
- ✅ 数据不一致时

**预计耗时**：~2-3 分钟

---

### 3. 单区域刷新（按需）

```bash
python skills/ecloud-agent/scripts/ces/build_instance_cache.py --region CIDC-RP-12
```

**适用场景**：
- ✅ 单个区域数据异常
- ✅ 查询时发现缓存缺失

**预计耗时**：~30 秒/区域

---

## ⏰ 自动调度配置

### Windows 任务计划程序

**1. 创建基本任务**：
1. 打开"任务计划程序"
2. 点击"创建基本任务"
3. 名称：`OpenClaw 缓存增量更新`
4. 触发器：每天 03:00
5. 操作：启动程序
   - 程序：`python.exe`
   - 参数：`C:\Users\Lyzing\.openclaw\workspace\scripts\ces\incremental_cache_update.py`
   - 起始于：`C:\Users\Lyzing\.openclaw\workspace`

**2. 创建全量刷新任务**：
- 名称：`OpenClaw 缓存全量刷新`
- 触发器：每周日 04:00
- 操作：启动程序
  - 程序：`python.exe`
  - 参数：`C:\Users\Lyzing\.openclaw\workspace\scripts\ces\build_instance_cache.py`

---

### Linux Cron

```bash
# 编辑 crontab
crontab -e

# 添加任务
# 每天 03:00 增量更新
0 3 * * * /usr/bin/python3 /path/to/incremental_cache_update.py >> /var/log/openclaw_cache.log 2>&1

# 每周日 04:00 全量刷新
0 4 * * 0 /usr/bin/python3 /path/to/build_instance_cache.py >> /var/log/openclaw_cache.log 2>&1
```

---

## 🔍 缓存健康检查

### 检查缓存状态

```python
import json
from datetime import datetime, timedelta

CACHE_FILE = r"C:\Users\Lyzing\.openclaw\workspace\data\cph_instance_cache_all.json"

# 1. 检查文件是否存在
import os
if not os.path.exists(CACHE_FILE):
    print("❌ 缓存文件不存在")
else:
    print("✅ 缓存文件存在")

# 2. 检查文件大小
size = os.path.getsize(CACHE_FILE) / 1024
print(f"文件大小：{size:.1f} KB")
if size < 1000:
    print("⚠️ 文件过小，可能数据不完整")

# 3. 检查缓存时间
mtime = datetime.fromtimestamp(os.path.getmtime(CACHE_FILE))
age = datetime.now() - mtime
print(f"最后更新：{mtime}")
print(f"缓存年龄：{age}")
if age > timedelta(days=7):
    print("⚠️ 缓存超过 7 天，建议刷新")

# 4. 检查数据量
with open(CACHE_FILE) as f:
    cache = json.load(f)
print(f"实例数量：{len(cache)}")
if len(cache) < 10000:
    print("⚠️ 实例数量偏少，可能数据不完整")

# 5. 检查区域分布
from collections import Counter
regions = Counter(d["region"] for d in cache.values())
print("区域分布:")
for region, count in regions.items():
    print(f"  {region}: {count} 台")
```

---

## 📋 常见问题

### Q1: 缓存查询不到实例怎么办？

**A**: 三种可能：
1. **实例名称错误**：检查实例名是否正确
2. **区域缓存缺失**：按需刷新该区域
3. **实例已删除**：确认实例是否存在

**解决**：
```python
# 1. 检查缓存
if phone_name not in cache:
    print("实例不存在于缓存")
    
    # 2. 推断区域并刷新
    if phone_name.startswith("wx-"):
        refresh_region("CIDC-RP-12")
    elif phone_name.startswith("gz-"):
        refresh_region("CIDC-RP-2006")
    # ...
```

---

### Q2: 增量更新和全量刷新有什么区别？

**A**:
| 项目 | 增量更新 | 全量刷新 |
|------|---------|---------|
| **耗时** | ~5-10 秒 | ~2-3 分钟 |
| **API 调用** | 少（只查服务器列表） | 多（查所有实例） |
| **准确性** | 高（检测变化） | 100%（重新获取） |
| **适用** | 日常维护 | 定期校准 |

---

### Q3: 缓存文件可以手动编辑吗？

**A**: ❌ 不建议
- 手动编辑可能导致格式错误
- 建议使用脚本更新
- 如需修改，先备份再编辑

---

## 📊 监控指标

### 建议监控的指标

1. **缓存年龄**：超过 7 天告警
2. **实例数量**：波动超过 10% 告警
3. **查询失败率**：超过 1% 告警
4. **更新时间**：超过 5 分钟告警

### 监控脚本示例

```python
def check_cache_health():
    """检查缓存健康状态"""
    alerts = []
    
    # 检查缓存年龄
    mtime = datetime.fromtimestamp(os.path.getmtime(CACHE_FILE))
    if datetime.now() - mtime > timedelta(days=7):
        alerts.append("缓存超过 7 天未更新")
    
    # 检查实例数量
    with open(CACHE_FILE) as f:
        cache = json.load(f)
    if len(cache) < 10000:
        alerts.append(f"实例数量偏少：{len(cache)}")
    
    # 发送告警
    if alerts:
        send_alert("\n".join(alerts))
```

---

## 📝 更新日志

| 日期 | 操作 | 说明 |
|------|------|------|
| 2026-03-10 | 初始缓存 | 全量刷新，11,670 台实例 |
| 2026-03-11 | 增量更新 | 新增 2 台服务器，+180 台实例 |
| ... | ... | ... |

---

**最后更新**：2026-03-10  
**维护人员**：自动维护
