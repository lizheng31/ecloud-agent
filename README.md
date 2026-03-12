# ecloud-agent

和云平台（移动云）查询 Agent 技能，支持：

- CPH 云手机查询与告警汇总
- CES 云监控数据查询
- LTS 日志查询
- 批量查询、自动翻页、CSV 导出

> ⚠️ **安全提示**：本技能仅限查询操作，禁止对和云服务、资源、配置进行任何修改操作。

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install requests
```

### 2. 配置 ecloud CLI

下载并配置[和云 CLI 工具](https://ecloud.10086.cn/)，确保在 PATH 中可用。

### 3. 生成实例缓存（可选）

```bash
python scripts/ces/build_instance_cache.py --region CIDC-RP-12
python scripts/ces/build_instance_cache.py --region CIDC-RP-2006
# ... 其他区域
```

### 4. 使用示例

```bash
# CPH 告警汇总
python scripts/cph/cph_alarm_summary.py --all-regions --group-by region

# CES 数据导出
python scripts/ces/ces_export_cph_bandwidth.py
```

## 📁 目录结构

```
ecloud-agent/
├── SKILL.md                  # OpenClaw Skill 说明
├── scripts/
│   ├── ces/
│   │   ├── ces_export.py           # CES 数据导出
│   │   ├── ces_export_cph_bandwidth.py  # CPH 带宽导出
│   │   └── build_instance_cache.py # 构建实例缓存
│   └── cph/
│       └── cph_alarm_summary.py    # CPH 告警汇总
└── references/
    ├── lts-api.md            # LTS API 参考
    └── metrics.md            # 监控指标说明
```

## 📋 支持的区域

| 区域名 | 区域 ID |
|--------|---------|
| 华东 - 无锡 | CIDC-RP-12 |
| 华南 - 广州 | CIDC-RP-2006 |
| 西北 - 咸阳 | CIDC-RP-2011 |
| 华北 - 廊坊 | CIDC-RP-2005 |

## 🔧 主要功能

### CPH 告警汇总

```bash
python scripts/cph/cph_alarm_summary.py \
  --all-regions \
  --group-by region        # 按区域/服务器/云机汇总
```

### CES 监控查询

支持查询云主机、云手机、GPU 等监控指标。

### 自动翻页

CLI 单次最多返回 100 条，脚本自动处理翻页，确保数据完整。

## ⚠️ 安全规范

本技能**仅限查询操作**，禁止：

- 启动/停止/重启资源
- 创建/删除/修改资源
- 修改配置参数
- 删除日志或数据

## 📄 许可证

MIT