# ecloud-agent - 和云平台查询工具

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)

和云平台（移动云）查询工具集，支持 CES 监控查询、LTS 日志告警、CPH 云手机带宽分析等功能。

## ⚠️ 重要声明

- **仅供学习研究使用**
- **严禁用于生产环境的未授权访问**
- **使用前请确保已获得合法授权**
- **本工具仅限查询操作，不包含任何修改功能**

---

## 🚀 快速开始

### 1. 环境要求

- Python 3.8+
- Windows / Linux / macOS
- 和云平台账号及 AK/SK 凭证

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置凭证

脚本会按以下优先级自动加载凭证，因此配置一次后可直接执行：

1. **运行环境变量**
2. **Windows 凭据管理器**（目标名默认：`ecloud-agent`）
3. **仓库根目录下的 `.ecloud-credentials`**

#### 方式 A：Windows 凭据管理器（推荐，Windows）

把 AK/SK 保存到 Windows 凭据管理器后，脚本可直接运行，无需再手工输入。

#### 方式 B：本地凭证文件

复制示例配置文件并填入真实凭证：

```bash
cp .ecloud-credentials.example .ecloud-credentials
```

编辑 `.ecloud-credentials` 文件：

```ini
ECLOUD_AK=你的 AK
ECLOUD_SK=你的 SK
ECLOUD_PROJECT_NAME=CIDC-RP-12
ECLOUD_PROJECT_ID=你的项目 ID
```

也支持外部环境变量覆盖 Windows 凭据管理器或本地文件配置。

### 4. 使用示例

#### 查询告警规则

```bash
python scripts/lts/lts_alarm_query.py --action=rules
```

#### 查询告警实例

```bash
python scripts/lts/lts_alarm_query.py --action=instances
```

#### 查询日志内容

```bash
python scripts/lts/lts_alarm_query.py --action=logs \
  --log-group-id=xxx \
  --log-stream-id=xxx \
  --keywords="ERROR" \
  --hours=1
```

#### 交互式菜单

```bash
python scripts/lts/lts_alarm_query.py --interactive
```

---

## 📚 功能列表

### CES 监控查询

- ✅ 单实例监控数据查询
- ✅ 批量实例监控导出
- ✅ 云手机带宽分析
- ✅ CSV 格式导出

### LTS 日志告警

- ✅ 关键词告警规则查询
- ✅ 已触发告警实例查询
- ✅ 日志组/日志流列表
- ✅ 日志内容关键词搜索

### CPH 云手机

- ✅ 实例列表查询（支持翻页）
- ✅ 服务器列表查询
- ✅ 告警历史汇总
- ✅ 带宽 Top500 统计

---

## 🔐 认证方式

ecloud（移动云）使用特殊的 AK/SK 认证方式，**不需要签名**：

```python
import requests

AK = "你的 AK"
SK = "你的 SK"
PROJECT_NAME = "CIDC-RP-12"
IAM_HOST = "iam.cidc-rp-12.joint.cmecloud.cn"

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
```

详见 [SKILL.md](skills/ecloud-agent/SKILL.md) 文档。

---

## 📁 目录结构

```
ecloud-agent/
├── README.md                     # 本文件
├── requirements.txt              # Python 依赖
├── .ecloud-credentials.example   # 凭证配置示例
├── .gitignore                    # Git 忽略文件
├── skills/ecloud-agent/
│   ├── SKILL.md                  # 详细使用文档
│   ├── scripts/
│   │   ├── ces/                  # CES 数据导出
│   │   ├── cph/                  # CPH 告警汇总
│   │   └── lts/                  # LTS 日志告警
│   └── references/               # API 参考文档
└── examples/                     # 使用示例
```

---

## 🔧 可用脚本

### LTS 日志告警

| 脚本 | 功能 | 示例 |
|------|------|------|
| `lts_alarm_query.py` | 告警规则查询 | `--action=rules` |
| `lts_alarm_query.py` | 告警实例查询 | `--action=instances` |
| `lts_alarm_query.py` | 日志内容查询 | `--action=logs --keywords="ERROR"` |

### CES 监控

| 脚本 | 功能 | 示例 |
|------|------|------|
| `ces_export.py` | 监控数据导出 | 支持 CSV 格式 |
| `ces_export_cph_bandwidth.py` | 云机带宽导出 | 自动单位换算 |

### CPH 云手机

| 脚本 | 功能 | 示例 |
|------|------|------|
| `cph_alarm_summary.py` | 告警汇总统计 | 支持多区域 |
| `build_instance_cache.py` | 构建实例缓存 | 加速查询 |

---

## 📖 文档

- [完整使用文档](skills/ecloud-agent/SKILL.md)
- [LTS API 参考](skills/ecloud-agent/references/lts-api.md)
- [监控指标说明](skills/ecloud-agent/references/metrics.md)

---

## ⚠️ 安全注意事项

1. **凭证安全**
   - 不要将 `.ecloud-credentials` 提交到 Git
   - 使用环境变量管理敏感信息
   - 定期轮换 AK/SK

2. **使用限制**
   - 本工具仅限查询操作
   - 禁止用于任何未授权的访问
   - 遵守和云平台使用条款

3. **API 限流**
   - 建议并发数 ≤ 3
   - 设置合理的超时时间（90s+）
   - 实现重试机制

---

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

---

## 📄 许可证

MIT License - 详见 [LICENSE](LICENSE) 文件

---

## 📞 支持

如有问题，请提交 Issue 或联系维护者。

---

**最后更新**: 2026-04-01  
**维护者**: ecloud-agent
