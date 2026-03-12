# 和云监控指标参考

## 命名空间列表

| 命名空间 | 服务 |
|----------|------|
| SYS.ECS | 云主机 |
| SYS.BMS | 裸金属服务器 |
| SYS.CPH | 云手机服务器 |
| AGT.ECS | 云主机Agent监控（需安装Agent） |
| SYS.EVS | 云硬盘 |
| SYS.VPC | 虚拟私有云 |
| SYS.ELB | 弹性负载均衡 |
| SYS.RDS | 关系型数据库 |
| SYS.DCS | 分布式缓存服务 |
| SYS.DMS | 分布式消息服务 |
| SYS.OBS | 对象存储 |

---

## 云主机 (SYS.ECS)

### 基础监控指标

| 指标名 | 说明 | 单位 |
|--------|------|------|
| cpu_util | CPU使用率 | % |
| mem_util | 内存使用率 | % |
| disk_usage_inband | 磁盘使用率 | % |
| network_incoming_bytes_rate | 网络流入带宽 | byte/s |
| network_outgoing_bytes_rate | 网络流出带宽 | byte/s |
| network_incoming_bytes | 网络流入流量 | byte |
| network_outgoing_bytes | 网络流出流量 | byte |

### 维度

- `instance_id` - 实例ID

---

## 云主机Agent监控 (AGT.ECS)

**注意**: 需要安装云监控Agent

### CPU指标

| 指标名 | 说明 | 单位 |
|--------|------|------|
| cpu_usage | CPU使用率 | % |
| cpu_total_usage | 总CPU使用率 | % |
| cpu_user | 用户态CPU使用率 | % |
| cpu_system | 内核态CPU使用率 | % |

### 内存指标

| 指标名 | 说明 | 单位 |
|--------|------|------|
| mem_usedPercent | 内存使用率 | % |
| mem_used | 已用内存 | MB |
| mem_free | 空闲内存 | MB |
| mem_total | 总内存 | MB |

### 磁盘指标

| 指标名 | 说明 | 单位 |
|--------|------|------|
| disk_usedPercent | 磁盘使用率 | % |
| disk_used | 已用磁盘空间 | GB |
| disk_free | 空闲磁盘空间 | GB |
| disk_total | 总磁盘空间 | GB |
| disk_ioUtil | 磁盘IO使用率 | % |

### 维度

- `instance_id` - 实例ID
- `mount_point` - 挂载点（磁盘指标）
- `disk_name` - 磁盘名称

---

## 云手机服务器 (SYS.CPH)

### 网络指标

| 指标名 | 说明 | 单位 |
|--------|------|------|
| cph_net_rx | 网络流入带宽 | byte/s |
| cph_net_tx | 网络流出带宽 | byte/s |

### 系统指标

| 指标名 | 说明 | 单位 |
|--------|------|------|
| cpu_usage | CPU使用率 | % |
| mem_usedPercent | 内存使用率 | % |
| load_average5 | 5分钟平均负载 | - |

### GPU指标

| 指标名 | 说明 | 单位 |
|--------|------|------|
| gpu_usage_gpu_load | GPU使用率 | % |
| gpu_mem_busy_percent | GPU显存使用率 | % |

### 维度

**必须同时提供两个维度：**
- `instance_id` - 服务器实例ID
- `cph_id` - 云手机ID

### 示例

```bash
# 查询网络流入带宽（需要两个维度）
python ces_client.py data --namespace SYS.CPH --metric cph_net_rx \
  --dim "cph_id,686b8625f69d4f04b37cee8dbdf31ef2;instance_id,ade900f4f0d14750a7bdd718a207d367"

# 查询CPU使用率
python ces_client.py data --namespace SYS.CPH --metric cpu_usage \
  --dim "cph_id,xxx;instance_id,xxx"
```

---

## 裸金属服务器 (SYS.BMS)

| 指标名 | 说明 | 单位 |
|--------|------|------|
| cpu_util | CPU使用率 | % |
| mem_util | 内存使用率 | % |
| disk_usage_inband | 磁盘使用率 | % |
| network_incoming_bytes_rate | 网络流入带宽 | byte/s |
| network_outgoing_bytes_rate | 网络流出带宽 | byte/s |

### 维度

- `instance_id` - 实例ID

---

## 云硬盘 (SYS.EVS)

| 指标名 | 说明 | 单位 |
|--------|------|------|
| disk_usage | 磁盘使用率 | % |
| disk_read_bytes_rate | 磁盘读带宽 | byte/s |
| disk_write_bytes_rate | 磁盘写带宽 | byte/s |
| disk_read_requests_rate | 磁盘读IOPS | request/s |
| disk_write_requests_rate | 磁盘写IOPS | request/s |

### 维度

- `volume_id` - 云硬盘ID

---

## 弹性负载均衡 (SYS.ELB)

| 指标名 | 说明 | 单位 |
|--------|------|------|
| l7_http_code_2xx | HTTP 2xx状态码 | count |
| l7_http_code_4xx | HTTP 4xx状态码 | count |
| l7_http_code_5xx | HTTP 5xx状态码 | count |
| l7_request_count | 请求数 | count |
| l7_request_latency | 请求延迟 | ms |
| m1_ctps | 并发连接数 | count |
| m1_mcps | 新建连接数 | count/s |

### 维度

- `listener_id` - 监听器ID
- `pool_id` - 后端服务器组ID

---

## 时间和聚合参数

### period 取值

| 值 | 说明 |
|----|------|
| 1 | 实时数据 |
| 300 | 5分钟粒度 |
| 1200 | 20分钟粒度 |
| 3600 | 1小时粒度 |
| 14400 | 4小时粒度 |
| 86400 | 1天粒度 |

### filter 聚合方式

| 值 | 说明 |
|----|------|
| average | 平均值 |
| max | 最大值 |
| min | 最小值 |
| sum | 求和 |
| variance | 方差 |

---

## 常用查询示例

### 查询云主机CPU使用率（最近1小时，5分钟粒度）

```
GET /V1.0/{project_id}/metric-data
  ?namespace=SYS.ECS
  &metric_name=cpu_util
  &dim.0=instance_id,{instance_id}
  &from={now-1h}
  &to={now}
  &period=300
  &filter=average
```

### 查询云手机服务器网络流量（最近5分钟）

```
GET /V1.0/{project_id}/metric-data
  ?namespace=SYS.CPH
  &metric_name=network_incoming_bytes_rate
  &dim.0=instance_id,{instance_id}
  &from={now-5m}
  &to={now}
  &period=1
  &filter=average
```

### 查询Agent监控的内存使用率

```
GET /V1.0/{project_id}/metric-data
  ?namespace=AGT.ECS
  &metric_name=mem_usedPercent
  &dim.0=instance_id,{instance_id}
  &from={now-1h}
  &to={now}
  &period=300
  &filter=average
```