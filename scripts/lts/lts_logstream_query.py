#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LTS 日志流查询工具

支持功能：
1. 查询日志组列表
2. 查询日志流列表
3. 查询日志内容
4. 基于告警规则查询关联日志

认证方式：hw_ak_sk（无需签名）
"""

import requests
import json
import time
import os
import sys
import io
from datetime import datetime, timedelta
from typing import List, Dict, Optional

# 设置 UTF-8 编码（Windows 兼容）
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# ==================== 配置 ====================

BASE_URL = "https://console.joint.ecloud.10086.cn/lts"
REGION = os.getenv("ECLOUD_PROJECT_NAME", "CIDC-RP-12")
PROJECT_ID = os.getenv("ECLOUD_PROJECT_ID", "0c041f0a3582abcd2fd2c01cc6c3ad5c")
AK = os.getenv("ECLOUD_AK")
SK = os.getenv("ECLOUD_SK")

if not AK or not SK:
    print("❌ 错误：请设置环境变量 ECLOUD_AK 和 ECLOUD_SK")
    print("示例：")
    print("  $env:ECLOUD_AK=\"你的 AK\"")
    print("  $env:ECLOUD_SK=\"你的 SK\"")
    exit(1)


# ==================== 认证 ====================

def get_auth_token() -> str:
    """使用 hw_ak_sk 方式获取 Token"""
    url = "https://console.joint.ecloud.10086.cn/v3/auth/tokens"
    
    body = {
        "auth": {
            "identity": {
                "hw_ak_sk": {
                    "access": {
                        "key": AK
                    },
                    "secret": {
                        "key": SK
                    }
                }
            },
            "scope": {
                "project": {
                    "name": REGION
                }
            }
        }
    }
    
    headers = {
        "Content-Type": "application/json;charset=UTF-8"
    }
    
    try:
        response = requests.post(url, json=body, headers=headers, timeout=30)
        response.raise_for_status()
        
        # Token 在响应头中
        token = response.headers.get("X-Subject-Token")
        if not token:
            # 尝试从响应体获取
            data = response.json()
            token = data.get("token", {}).get("token_id")
        
        if not token:
            raise Exception("无法从响应中获取 Token")
        
        return token
    
    except requests.exceptions.RequestException as e:
        print(f"❌ 获取 Token 失败：{e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"响应：{e.response.text}")
        exit(1)


# ==================== 日志组查询 ====================

def list_log_groups(token: str) -> List[Dict]:
    """查询所有日志组"""
    url = f"{BASE_URL}/v2/{PROJECT_ID}/groups"
    
    headers = {
        "X-Auth-Token": token,
        "Content-Type": "application/json;charset=UTF-8"
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get("log_groups", [])
    
    except requests.exceptions.RequestException as e:
        print(f"❌ 查询日志组失败：{e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"响应：{e.response.text}")
        return []


def print_log_groups(groups: List[Dict]):
    """打印日志组列表"""
    if not groups:
        print("⚠️  未找到日志组")
        return
    
    print(f"\n📊 找到 {len(groups)} 个日志组\n")
    print(f"{'ID':<40} {'名称':<30} {'TTL':<6} {'创建时间'}")
    print("-" * 100)
    
    for group in sorted(groups, key=lambda x: x.get("creation_time", 0), reverse=True):
        gid = group.get("log_group_id", "")[:36]
        name = group.get("log_group_name", "")[:28]
        ttl = group.get("ttl_in_days", 0)
        ctime = group.get("creation_time", 0)
        ctime_str = datetime.fromtimestamp(ctime/1000).strftime("%Y-%m-%d %H:%M") if ctime else "N/A"
        
        print(f"{gid:<40} {name:<30} {ttl:<6} {ctime_str}")


# ==================== 日志流查询 ====================

def list_log_streams(token: str, log_group_id: str) -> List[Dict]:
    """查询指定日志组下的所有日志流"""
    url = f"{BASE_URL}/v2/{PROJECT_ID}/groups/{log_group_id}/streams"
    
    headers = {
        "X-Auth-Token": token,
        "Content-Type": "application/json;charset=UTF-8"
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get("log_streams", [])
    
    except requests.exceptions.RequestException as e:
        print(f"❌ 查询日志流失败：{e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"响应：{e.response.text}")
        return []


def print_log_streams(streams: List[Dict], log_group_name: str = ""):
    """打印日志流列表"""
    if not streams:
        print("⚠️  未找到日志流")
        return
    
    prefix = f"[{log_group_name}] " if log_group_name else ""
    print(f"\n📊 {prefix}找到 {len(streams)} 个日志流\n")
    print(f"{'ID':<40} {'名称':<35} {'过滤器':<6} {'创建时间'}")
    print("-" * 110)
    
    for stream in sorted(streams, key=lambda x: x.get("creation_time", 0), reverse=True):
        sid = stream.get("log_stream_id", "")[:36]
        name = stream.get("log_stream_name", "")[:33]
        filters = stream.get("filter_count", 0)
        ctime = stream.get("creation_time", 0)
        ctime_str = datetime.fromtimestamp(ctime/1000).strftime("%Y-%m-%d %H:%M") if ctime else "N/A"
        
        print(f"{sid:<40} {name:<35} {filters:<6} {ctime_str}")


# ==================== 日志内容查询 ====================

def query_logs(
    token: str,
    log_group_id: str,
    log_stream_id: str,
    start_time: int,
    end_time: int,
    keywords: str = "",
    limit: int = 100,
    is_desc: bool = True
) -> List[Dict]:
    """查询日志内容"""
    url = f"{BASE_URL}/v2/{PROJECT_ID}/groups/{log_group_id}/streams/{log_stream_id}/content/query"
    
    headers = {
        "X-Auth-Token": token,
        "Content-Type": "application/json;charset=utf8"
    }
    
    body = {
        "start_time": str(start_time),
        "end_time": str(end_time),
        "keywords": keywords,
        "limit": limit,
        "is_desc": is_desc,
        "search_type": "init"
    }
    
    try:
        response = requests.post(url, json=body, headers=headers, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get("logs", [])
    
    except requests.exceptions.RequestException as e:
        print(f"❌ 查询日志失败：{e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"响应：{e.response.text}")
        return []


def print_logs(logs: List[Dict], log_stream_name: str = ""):
    """打印日志内容"""
    if not logs:
        print("⚠️  未找到匹配的日志")
        return
    
    prefix = f"[{log_stream_name}] " if log_stream_name else ""
    print(f"\n📊 {prefix}找到 {len(logs)} 条日志\n")
    print("-" * 100)
    
    for i, log in enumerate(logs, 1):
        content = log.get("content", "")
        line_num = log.get("line_num", "")
        labels = log.get("labels", {})
        
        # 格式化输出
        host = labels.get("hostName", "N/A")
        ip = labels.get("hostIP", "N/A")
        
        print(f"\n[{i}/{len(logs)}] 行号：{line_num}")
        print(f"主机：{host} ({ip})")
        print(f"内容：{content.strip()}")


# ==================== 交互式查询 ====================

def interactive_query():
    """交互式日志查询"""
    print("=" * 80)
    print("LTS 日志流查询工具")
    print("=" * 80)
    
    # 获取 Token
    print("\n🔐 正在获取认证 Token...")
    token = get_auth_token()
    print("✅ Token 获取成功")
    
    # 查询日志组
    print("\n📂 正在查询日志组...")
    groups = list_log_groups(token)
    print_log_groups(groups)
    
    if not groups:
        return
    
    # 选择日志组
    while True:
        choice = input("\n请输入日志组 ID（或输入名称搜索，q 退出）：").strip()
        if choice.lower() == 'q':
            break
        
        # 尝试精确匹配 ID
        selected_group = None
        for g in groups:
            if g.get("log_group_id") == choice or g.get("log_group_name") == choice:
                selected_group = g
                break
        
        # 尝试模糊匹配名称
        if not selected_group:
            matches = [g for g in groups if choice.lower() in g.get("log_group_name", "").lower()]
            if len(matches) == 1:
                selected_group = matches[0]
            elif len(matches) > 1:
                print(f"\n找到 {len(matches)} 个匹配的日志组：")
                for i, g in enumerate(matches, 1):
                    print(f"  {i}. {g.get('log_group_name')} ({g.get('log_group_id')[:8]}...)")
                continue
        
        if not selected_group:
            print("❌ 未找到匹配的日志组")
            continue
        
        print(f"\n✅ 已选择：{selected_group.get('log_group_name')}")
        
        # 查询日志流
        print("\n📋 正在查询日志流...")
        streams = list_log_streams(token, selected_group.get("log_group_id"))
        print_log_streams(streams, selected_group.get("log_group_name"))
        
        if not streams:
            continue
        
        # 选择日志流
        while True:
            stream_choice = input("\n请输入日志流 ID（或输入名称搜索，b 返回，q 退出）：").strip()
            if stream_choice.lower() == 'q':
                return
            if stream_choice.lower() == 'b':
                break
            
            # 查找日志流
            selected_stream = None
            for s in streams:
                if s.get("log_stream_id") == stream_choice or s.get("log_stream_name") == stream_choice:
                    selected_stream = s
                    break
            
            if not selected_stream:
                matches = [s for s in streams if stream_choice.lower() in s.get("log_stream_name", "").lower()]
                if len(matches) == 1:
                    selected_stream = matches[0]
                elif len(matches) > 1:
                    print(f"\n找到 {len(matches)} 个匹配的日志流：")
                    for i, s in enumerate(matches, 1):
                        print(f"  {i}. {s.get('log_stream_name')} ({s.get('log_stream_id')[:8]}...)")
                    continue
            
            if not selected_stream:
                print("❌ 未找到匹配的日志流")
                continue
            
            print(f"\n✅ 已选择：{selected_stream.get('log_stream_name')}")
            
            # 查询日志
            print("\n⏰ 设置时间范围（默认：最近 1 小时）")
            time_choice = input("时间范围（1h/6h/24h/自定义，默认 1h）：").strip().lower()
            
            end_time = int(time.time() * 1000)
            if time_choice == '6h':
                start_time = end_time - 6 * 3600 * 1000
            elif time_choice == '24h':
                start_time = end_time - 24 * 3600 * 1000
            elif time_choice.startswith('custom'):
                try:
                    start_str = input("起始时间（YYYY-MM-DD HH:MM）：").strip()
                    start_dt = datetime.strptime(start_str, "%Y-%m-%d %H:%M")
                    start_time = int(start_dt.timestamp() * 1000)
                except:
                    start_time = end_time - 3600 * 1000
            else:
                start_time = end_time - 3600 * 1000
            
            keywords = input("\n关键词（可选，直接回车跳过）：").strip()
            limit = input("返回条数（默认 100，最大 5000）：").strip()
            limit = int(limit) if limit.isdigit() else 100
            limit = min(limit, 5000)
            
            print(f"\n🔍 正在查询日志...")
            logs = query_logs(
                token=token,
                log_group_id=selected_group.get("log_group_id"),
                log_stream_id=selected_stream.get("log_stream_id"),
                start_time=start_time,
                end_time=end_time,
                keywords=keywords,
                limit=limit
            )
            
            print_logs(logs, selected_stream.get("log_stream_name"))
            
            # 导出选项
            if logs and input("\n是否导出到文件？(y/n): ").strip().lower() == 'y':
                filename = f"logs_{selected_stream.get('log_stream_name')}_{int(time.time())}.txt"
                with open(filename, 'w', encoding='utf-8') as f:
                    for log in logs:
                        f.write(f"{log.get('content', '')}\n")
                print(f"✅ 已导出到：{filename}")


# ==================== 命令行模式 ====================

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="LTS 日志流查询工具")
    parser.add_argument("--action", choices=["groups", "streams", "query", "interactive"],
                       default="interactive", help="操作类型")
    parser.add_argument("--group-id", help="日志组 ID")
    parser.add_argument("--stream-id", help="日志流 ID")
    parser.add_argument("--keywords", help="搜索关键词")
    parser.add_argument("--hours", type=int, default=1, help="查询最近 N 小时")
    parser.add_argument("--limit", type=int, default=100, help="返回条数")
    parser.add_argument("--output", help="导出文件路径")
    
    args = parser.parse_args()
    
    if args.action == "interactive":
        interactive_query()
        return
    
    # 获取 Token
    token = get_auth_token()
    
    if args.action == "groups":
        groups = list_log_groups(token)
        print_log_groups(groups)
        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                json.dump(groups, f, ensure_ascii=False, indent=2)
            print(f"\n✅ 已导出到：{args.output}")
    
    elif args.action == "streams":
        if not args.group_id:
            print("❌ 错误：--group-id 是必需的")
            exit(1)
        streams = list_log_streams(token, args.group_id)
        print_log_streams(streams)
        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                json.dump(streams, f, ensure_ascii=False, indent=2)
            print(f"\n✅ 已导出到：{args.output}")
    
    elif args.action == "query":
        if not args.group_id or not args.stream_id:
            print("❌ 错误：--group-id 和 --stream-id 是必需的")
            exit(1)
        
        end_time = int(time.time() * 1000)
        start_time = end_time - args.hours * 3600 * 1000
        
        logs = query_logs(
            token=token,
            log_group_id=args.group_id,
            log_stream_id=args.stream_id,
            start_time=start_time,
            end_time=end_time,
            keywords=args.keywords or "",
            limit=args.limit
        )
        print_logs(logs)
        
        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                json.dump(logs, f, ensure_ascii=False, indent=2)
            print(f"\n✅ 已导出到：{args.output}")


if __name__ == "__main__":
    main()
