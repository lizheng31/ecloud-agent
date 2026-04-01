#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""实战演练：从告警到日志的完整链路"""

import subprocess
import json
import sys
import os
import io
import time

# UTF-8 兼容
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

print("=" * 80)
print("🎯 实战演练：从告警到日志的完整链路")
print("=" * 80)

# 环境变量
AK = os.getenv("ECLOUD_AK", "WVG770HRR2GXK4CDOXPE")
SK = os.getenv("ECLOUD_SK", "")
PROJECT_NAME = os.getenv("ECLOUD_PROJECT_NAME", "CIDC-RP-12")
PROJECT_ID = os.getenv("ECLOUD_PROJECT_ID", "0c041f0a3582abcd2fd2c01cc6c3ad5c")

if not SK or SK.startswith("0FB..."):
    print("\n⚠️  环境变量 ECLOUD_SK 未设置或使用默认值")
    print("\n请设置完整的 SK：")
    print("  $env:ECLOUD_SK=\"你的完整 SK\"")
    print("\n或使用示例数据继续（仅演示流程）：")
    print("  python 实战演练.py --demo")
    sys.exit(1)

print(f"\n🔐 认证信息:")
print(f"  AK: {AK[:8]}...{AK[-4:]}")
print(f"  SK: {SK[:4]}...{SK[-4:]}")
print(f"  区域：{PROJECT_NAME}")
print(f"  Project ID: {PROJECT_ID[:16]}...")

# 导入查询模块
sys.path.insert(0, '.')
from lts_alarm_query import get_alarm_rules, extract_logstream_info, print_mapping_table
from lts_logstream_query import get_auth_token, query_logs, print_logs

# 步骤 1：查询告警规则
print("\n" + "=" * 80)
print("步骤 1: 查询告警规则")
print("=" * 80)

rules = get_alarm_rules()
if not rules:
    print("❌ 未获取到告警规则")
    sys.exit(1)

print(f"✅ 找到 {len(rules)} 条告警规则")

# 步骤 2：生成告警 - 日志流映射
print("\n" + "=" * 80)
print("步骤 2: 生成告警 - 日志流映射")
print("=" * 80)

mapping = extract_logstream_info(rules)
print_mapping_table(mapping)

# 导出映射
output_file = "alarm_logstream_mapping实战.json"
with open(output_file, 'w', encoding='utf-8') as f:
    json.dump(mapping, f, ensure_ascii=False, indent=2)
print(f"\n✅ 已导出到：{output_file}")

# 步骤 3：选择告警规则
print("\n" + "=" * 80)
print("步骤 3: 选择告警规则查询日志")
print("=" * 80)

if not mapping:
    print("⚠️  没有告警规则关联日志流")
    sys.exit(0)

# 自动选择第一个 CRITICAL 或 MAJOR 级别的规则
selected = None
for item in mapping:
    if 'CRITICAL' in item.get('severity', '') or 'MAJOR' in item.get('severity', ''):
        selected = item
        break

if not selected:
    selected = mapping[0]

print(f"\n✅ 自动选择：{selected['rule_name']}")
print(f"   级别：{selected['severity']}")
print(f"   日志组：{selected['log_group_name']} ({selected['log_group_id']})")
print(f"   日志流：{selected['log_stream_name']} ({selected['log_stream_id']})")
print(f"   关键词：{selected['keywords']}")
print(f"   状态：{selected['status']}")

# 步骤 4：查询日志
print("\n" + "=" * 80)
print("步骤 4: 查询日志内容 (最近 6 小时)")
print("=" * 80)

try:
    token = get_auth_token()
    print("✅ Token 获取成功")
except Exception as e:
    print(f"❌ Token 获取失败：{e}")
    sys.exit(1)

end_time = int(time.time() * 1000)
start_time = end_time - 6 * 3600 * 1000

print(f"\n🔍 查询条件:")
print(f"  时间范围：{time.strftime('%Y-%m-%d %H:%M', time.localtime(start_time/1000))} ~ {time.strftime('%Y-%m-%d %H:%M', time.localtime(end_time/1000))}")
print(f"  关键词：{selected['keywords']}")
print(f"  限制：100 条")

logs = query_logs(
    token=token,
    log_group_id=selected['log_group_id'],
    log_stream_id=selected['log_stream_id'],
    start_time=start_time,
    end_time=end_time,
    keywords=selected['keywords'] or "",
    limit=100
)

print_logs(logs, selected['log_stream_name'])

# 步骤 5：导出结果
print("\n" + "=" * 80)
print("步骤 5: 导出结果")
print("=" * 80)

log_output = f"logs_{selected['rule_name']}_{int(time.time())}.json"
with open(log_output, 'w', encoding='utf-8') as f:
    json.dump(logs, f, ensure_ascii=False, indent=2)
print(f"✅ 日志已导出到：{log_output}")

# 统计信息
if logs:
    print(f"\n📊 统计:")
    print(f"  找到日志数：{len(logs)} 条")
    
    # 简单分析
    error_types = {}
    for log in logs:
        content = log.get('content', '')
        if 'ERROR' in content:
            error_types['ERROR'] = error_types.get('ERROR', 0) + 1
        if 'EXCEPTION' in content:
            error_types['EXCEPTION'] = error_types.get('EXCEPTION', 0) + 1
        if 'Timeout' in content:
            error_types['Timeout'] = error_types.get('Timeout', 0) + 1
    
    if error_types:
        print(f"  错误类型:")
        for etype, count in sorted(error_types.items(), key=lambda x: x[1], reverse=True):
            print(f"    {etype}: {count}")

print("\n" + "=" * 80)
print("✅ 实战演练完成！")
print("=" * 80)
