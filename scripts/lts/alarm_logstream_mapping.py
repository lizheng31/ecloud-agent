#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LTS 告警规则与日志流映射工具

功能：
1. 从告警规则提取日志流信息
2. 生成告警规则 - 日志流映射表
3. 根据告警规则快速查询日志
"""

import subprocess
import json
import sys
import os
import io
from typing import List, Dict

# 设置 UTF-8 编码（Windows 兼容）
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# 脚本路径
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ALARM_QUERY_SCRIPT = os.path.join(SCRIPT_DIR, "lts_alarm_query.py")
LOGSTREAM_QUERY_SCRIPT = os.path.join(SCRIPT_DIR, "lts_logstream_query.py")


def get_alarm_rules() -> List[Dict]:
    """获取告警规则列表"""
    if not os.path.exists(ALARM_QUERY_SCRIPT):
        print(f"❌ 脚本不存在：{ALARM_QUERY_SCRIPT}")
        return []
    
    cmd = [
        sys.executable,
        ALARM_QUERY_SCRIPT,
        "--action", "rules",
        "--json"
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30, shell=True)
        if result.returncode != 0:
            print(f"❌ 查询告警规则失败：{result.stderr}")
            return []
        
        rules = json.loads(result.stdout)
        return rules
    
    except Exception as e:
        print(f"❌ 错误：{e}")
        return []


def extract_logstream_info(rules: List[Dict]) -> List[Dict]:
    """从告警规则提取日志流信息"""
    mapping = []
    
    for rule in rules:
        # 提取关键字段
        log_group_id = rule.get("log_group_id", "")
        log_group_name = rule.get("log_group_name", "")
        log_stream_id = rule.get("log_stream_id", "")
        log_stream_name = rule.get("log_stream_name", "")
        keywords = rule.get("keywords", "")
        severity = rule.get("severity", "")
        rule_name = rule.get("rule_name", "")
        rule_id = rule.get("rule_id", "")
        status = rule.get("status", "")
        
        if log_stream_id:  # 只处理有关联日志流的规则
            mapping.append({
                "rule_id": rule_id,
                "rule_name": rule_name,
                "log_group_id": log_group_id,
                "log_group_name": log_group_name,
                "log_stream_id": log_stream_id,
                "log_stream_name": log_stream_name,
                "keywords": keywords,
                "severity": severity,
                "status": status
            })
    
    return mapping


def print_mapping_table(mapping: List[Dict]):
    """打印映射表"""
    if not mapping:
        print("⚠️  未找到告警规则与日志流的映射关系")
        return
    
    print(f"\n📊 告警规则 - 日志流映射表 (共 {len(mapping)} 条)\n")
    print(f"{'告警规则':<25} {'日志组':<20} {'日志流':<20} {'级别':<10} {'状态':<10}")
    print("-" * 95)
    
    for item in sorted(mapping, key=lambda x: x.get("severity", ""), reverse=True):
        rule_name = item.get("rule_name", "")[:23]
        group_name = item.get("log_group_name", "")[:18]
        stream_name = item.get("log_stream_name", "")[:18]
        severity = item.get("severity", "")[:8]
        status = item.get("status", "")[:8]
        
        print(f"{rule_name:<25} {group_name:<20} {stream_name:<20} {severity:<10} {status:<10}")


def export_mapping(mapping: List[Dict], output_file: str):
    """导出映射表到文件"""
    # JSON 格式
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(mapping, f, ensure_ascii=False, indent=2)
    print(f"\n✅ 已导出到：{output_file}")
    
    # CSV 格式
    csv_file = output_file.replace('.json', '.csv')
    with open(csv_file, 'w', encoding='utf-8-sig') as f:
        f.write("告警规则 ID,告警规则名称，日志组 ID，日志组名称，日志流 ID，日志流名称，关键词，级别，状态\n")
        for item in mapping:
            f.write(f"{item.get('rule_id','')},{item.get('rule_name','')},{item.get('log_group_id','')},"
                   f"{item.get('log_group_name','')},{item.get('log_stream_id','')},"
                   f"{item.get('log_stream_name','')},{item.get('keywords','').replace(',', '，')},"
                   f"{item.get('severity','')},{item.get('status','')}\n")
    print(f"✅ 已导出 CSV: {csv_file}")


def query_logs_by_rule(rule_name: str, hours: int = 6, limit: int = 200):
    """根据告警规则名称查询日志"""
    # 获取所有规则
    rules = get_alarm_rules()
    
    # 查找匹配的规则
    matched_rules = [r for r in rules if rule_name.lower() in r.get("rule_name", "").lower()]
    
    if not matched_rules:
        print(f"❌ 未找到匹配的告警规则：{rule_name}")
        print("\n可用的告警规则：")
        for r in rules[:20]:
            print(f"  - {r.get('rule_name')}")
        return
    
    if len(matched_rules) > 1:
        print(f"⚠️  找到 {len(matched_rules)} 个匹配的规则，请选择：")
        for i, r in enumerate(matched_rules, 1):
            print(f"  {i}. {r.get('rule_name')} (关键词：{r.get('keywords')})")
        
        try:
            choice = int(input("请输入序号："))
            rule = matched_rules[choice - 1]
        except:
            return
    else:
        rule = matched_rules[0]
    
    # 提取日志流信息
    log_group_id = rule.get("log_group_id")
    log_stream_id = rule.get("log_stream_id")
    keywords = rule.get("keywords")
    
    if not log_group_id or not log_stream_id:
        print(f"❌ 规则 {rule.get('rule_name')} 未关联日志流")
        return
    
    print(f"\n📋 告警规则信息：")
    print(f"  规则名称：{rule.get('rule_name')}")
    print(f"  日志组：{rule.get('log_group_name')} ({log_group_id})")
    print(f"  日志流：{rule.get('log_stream_name')} ({log_stream_id})")
    print(f"  关键词：{keywords}")
    print(f"  级别：{rule.get('severity')}")
    
    # 查询日志
    print(f"\n🔍 正在查询最近 {hours} 小时的日志...")
    
    cmd = [
        sys.executable,
        LOGSTREAM_QUERY_SCRIPT,
        "--action", "query",
        "--group-id", log_group_id,
        "--stream-id", log_stream_id,
        "--keywords", keywords,
        "--hours", str(hours),
        "--limit", str(limit)
    ]
    
    try:
        subprocess.run(cmd, timeout=60, shell=True)
    except Exception as e:
        print(f"❌ 查询失败：{e}")


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="LTS 告警规则与日志流映射工具")
    parser.add_argument("--action", choices=["mapping", "query"], default="mapping",
                       help="操作类型：mapping(生成映射表) / query(根据规则查日志)")
    parser.add_argument("--rule-name", help="告警规则名称（用于 query 模式）")
    parser.add_argument("--hours", type=int, default=6, help="查询最近 N 小时（query 模式）")
    parser.add_argument("--limit", type=int, default=200, help="返回条数（query 模式）")
    parser.add_argument("--output", help="导出文件路径（mapping 模式）")
    
    args = parser.parse_args()
    
    if args.action == "mapping":
        print("=" * 80)
        print("LTS 告警规则 - 日志流映射工具")
        print("=" * 80)
        
        # 获取告警规则
        print("\n📋 正在获取告警规则...")
        rules = get_alarm_rules()
        
        if not rules:
            print("❌ 未获取到告警规则")
            return
        
        print(f"✅ 找到 {len(rules)} 条告警规则")
        
        # 提取日志流信息
        mapping = extract_logstream_info(rules)
        
        # 打印映射表
        print_mapping_table(mapping)
        
        # 导出
        if args.output:
            export_mapping(mapping, args.output)
        else:
            # 默认导出
            default_output = "alarm_logstream_mapping.json"
            export_mapping(mapping, default_output)
    
    elif args.action == "query":
        if not args.rule_name:
            print("❌ 错误：--rule-name 是必需的")
            exit(1)
        
        query_logs_by_rule(args.rule_name, args.hours, args.limit)


if __name__ == "__main__":
    main()
