# ecloud-agent GitHub 发布指南

## ✅ 已完成的工作

### 1. 鉴权认证方式总结

**问题回顾**：
- 现有技能文档和脚本都使用 ecloud CLI，没有记录 API 直接调用的鉴权方式
- 折腾 3.5 小时才发现 ecloud 使用特殊的 `hw_ak_sk` 认证方式（不需要签名）

**关键信息**：
| 配置项 | 值 |
|--------|-----|
| IAM Host | `iam.cidc-rp-12.joint.cmecloud.cn` |
| 认证方式 | `hw_ak_sk`（ecloud 特殊） |
| 请求体格式 | `auth.identity.hw_ak_sk.access.key` + `secret.key` |
| 是否需要签名 | ❌ 不需要 |
| Token 获取 | POST `/v3/auth/tokens` |

**已更新内容**：
- ✅ SKILL.md 新增"API 鉴权认证"章节
- ✅ 添加完整 Python 认证示例代码
- ✅ 添加环境变量配置说明
- ✅ 添加凭证安全守则

---

### 2. 脚本封装到 ecloud-agent 技能

**新增文件**：
```
skills/ecloud-agent/
├── scripts/lts/lts_alarm_query.py    # 新增：LTS 告警查询脚本
├── .ecloud-credentials.example       # 新增：凭证配置示例（脱敏）
├── .gitignore                        # 新增：Git 忽略文件
├── README.md                         # 新增：GitHub README
├── requirements.txt                  # 新增：Python 依赖
└── SKILL.md                          # 更新：添加鉴权说明和 LTS 查询章节
```

**脚本功能**：
- ✅ 查询告警规则列表（168 条）
- ✅ 查询告警实例（已触发的告警）
- ✅ 查询日志组/日志流列表
- ✅ 查询日志内容（关键词搜索）
- ✅ 支持命令行和交互式菜单
- ✅ 支持 JSON 格式输出
- ✅ 从环境变量读取凭证

**使用方式**：
```bash
# 配置环境变量
$env:ECLOUD_AK="你的 AK"
$env:ECLOUD_SK="你的 SK"

# 查询告警规则
python scripts/lts/lts_alarm_query.py --action=rules

# 交互式菜单
python scripts/lts/lts_alarm_query.py --interactive
```

---

### 3. 脱敏处理

**已脱敏的内容**：
- ✅ `.ecloud-credentials.example` - 使用示例 AK/SK（非真实）
- ✅ `README.md` - 所有代码示例使用占位符
- ✅ `lts_alarm_query.py` - 默认值使用示例凭证
- ✅ `.gitignore` - 确保真实凭证不会被提交

**严禁提交的文件**：
```
.ecloud-credentials          # 真实凭证
*.env                        # 环境变量文件
credentials.json             # 凭证 JSON
data/*.json                  # 可能包含敏感数据
reports/*.csv                # 可能包含业务数据
```

---

## 📤 GitHub 上传步骤

### 方案 A：使用现有仓库（如果你记得 repo 名称）

1. **找到仓库**
   ```bash
   # 搜索本地记录
   Get-ChildItem -Path ~ -Filter "*ecloud*" -Recurse -ErrorAction SilentlyContinue | Where-Object { $_.Name -eq ".git" }
   ```

2. **初始化 Git（如果是新仓库）**
   ```bash
   cd C:\Users\Lyzing\.openclaw\workspace\skills\ecloud-agent
   git init
   git add .
   git commit -m "Initial commit: ecloud-agent with LTS alarm query"
   ```

3. **关联远程仓库**
   ```bash
   git remote add origin https://github.com/你的用户名/ecloud-agent.git
   git branch -M main
   git push -u origin main
   ```

### 方案 B：创建新仓库

1. **在 GitHub 创建仓库**
   - 访问 https://github.com/new
   - 仓库名：`ecloud-agent` 或 `ecloud-tools`
   - 可见性：Private（推荐）或 Public
   - 不要初始化 README（我们已有）

2. **本地初始化**
   ```bash
   cd C:\Users\Lyzing\.openclaw\workspace\skills\ecloud-agent
   git init
   git add .
   git commit -m "Initial commit: ecloud query tools with LTS alarm support"
   git branch -M main
   ```

3. **关联并推送**
   ```bash
   git remote add origin https://github.com/你的用户名/ecloud-agent.git
   git push -u origin main
   ```

### 方案 C：上传到现有 OpenClaw 仓库

如果 ecloud-agent 是 OpenClaw 项目的一部分：

```bash
cd C:\Users\Lyzing\.openclaw\workspace
git add skills/ecloud-agent/
git commit -m "Add ecloud-agent skill with LTS alarm query tools"
git push
```

---

## 🔒 安全检查清单

在提交到 GitHub 前，请确认：

- [ ] `.ecloud-credentials` 文件不存在（或已添加到 .gitignore）
- [ ] 代码中没有硬编码的真实 AK/SK
- [ ] 所有示例使用占位符（如 `你的 AK`）
- [ ] 数据文件（data/*.json）已忽略
- [ ] 报告文件（reports/*.csv）已忽略
- [ ] README 中的截图不包含敏感信息
- [ ] 日志文件（*.log）已清理

**检查命令**：
```bash
# 查看将要提交的文件
git status

# 检查是否有凭证文件
Get-ChildItem -Recurse -Filter "*.env" -ErrorAction SilentlyContinue
Get-ChildItem -Recurse -Filter "*credentials*" -ErrorAction SilentlyContinue

# 检查代码中的 AK/SK
Select-String -Pattern "WVG|0FBG" -Path *.py -Recurse
```

---

## 📝 更新 GitHub 仓库后的工作

1. **设置 GitHub Secrets（如果使用 GitHub Actions）**
   - Settings → Secrets and variables → Actions
   - 添加：`ECLOUD_AK`, `ECLOUD_SK`, `ECLOUD_PROJECT_ID`

2. **配置分支保护**
   - Settings → Branches → Add branch protection rule
   - Branch: `main`
   - Require pull request reviews

3. **添加 License**
   - 已使用 MIT License
   - 可在 GitHub 上点击 "Add file" → "Create new file" → `LICENSE`

4. **添加 Topics**
   - 仓库首页 → 设置 Topics
   - 建议：`ecloud`, `cloud-monitoring`, `lts`, `ces`, `python`

---

## 🎯 后续优化建议

1. **添加单元测试**
   ```bash
   tests/
   ├── test_lts_query.py
   └── test_auth.py
   ```

2. **添加 GitHub Actions CI**
   ```yaml
   .github/workflows/ci.yml
   # 自动测试、代码检查
   ```

3. **添加 Docker 支持**
   ```dockerfile
   Dockerfile
   # 容器化部署
   ```

4. **完善文档**
   - 添加 API 文档（Sphinx）
   - 添加视频教程
   - 添加故障排查指南

---

## 📞 需要帮助？

如果在上传过程中遇到问题：
1. 检查 Git 配置：`git config --list`
2. 测试网络连接：`ping github.com`
3. 检查代理设置（如果需要）
4. 查看 Git 日志：`git log`

---

**准备时间**: 2026-04-01  
**文档版本**: 1.0.0
