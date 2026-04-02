#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LTS 日志告警查询工具 - ecloud-agent 技能组件

功能：
  1. 查询关键词告警规则列表
  2. 查询已触发的告警实例
  3. 查询日志组/日志流列表
  4. 查询日志内容（关键词搜索）

认证方式：AK/SK → Token（ecloud 标准方式，无需签名）

使用方式：
  # 交互式菜单
  python scripts/lts/lts_alarm_query.py

  # 直接查询告警规则
  python scripts/lts/lts_alarm_query.py --action=rules

  # 查询日志内容
  python scripts/lts/lts_alarm_query.py --action=logs --log-stream-id=xxx --keywords="ERROR"

依赖：
  pip install requests python-dotenv

作者：ecloud-agent
版本：1.2.0
"""

import requests
import json
import sys
import io
import argparse
from datetime import datetime, timedelta
from pathlib import Path
import os
import ctypes
from ctypes import wintypes
from dotenv import load_dotenv

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

try:
    from requests.packages.urllib3.exceptions import InsecureRequestWarning
    requests.packages.urllib3.disable_warnings(InsecureRequestWarning)
except ImportError:
    pass

CREDENTIAL_SOURCE = "default"
LOADED_CREDENTIAL_FILE = None
WINCRED_TARGET = os.getenv("ECLOUD_WINDOWS_CREDENTIAL_TARGET", "ecloud-agent")


def _load_windows_credentials(target_name: str):
    """从 Windows 凭据管理器读取通用凭据。"""
    if sys.platform != "win32":
        return None

    CRED_TYPE_GENERIC = 1

    class FILETIME(ctypes.Structure):
        _fields_ = [("dwLowDateTime", wintypes.DWORD), ("dwHighDateTime", wintypes.DWORD)]

    class CREDENTIALW(ctypes.Structure):
        _fields_ = [
            ("Flags", wintypes.DWORD),
            ("Type", wintypes.DWORD),
            ("TargetName", wintypes.LPWSTR),
            ("Comment", wintypes.LPWSTR),
            ("LastWritten", FILETIME),
            ("CredentialBlobSize", wintypes.DWORD),
            ("CredentialBlob", ctypes.POINTER(ctypes.c_byte)),
            ("Persist", wintypes.DWORD),
            ("AttributeCount", wintypes.DWORD),
            ("Attributes", ctypes.c_void_p),
            ("TargetAlias", wintypes.LPWSTR),
            ("UserName", wintypes.LPWSTR),
        ]

    advapi32 = ctypes.WinDLL("Advapi32.dll")
    cred_ptr = ctypes.POINTER(CREDENTIALW)()
    CredReadW = advapi32.CredReadW
    CredReadW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(ctypes.POINTER(CREDENTIALW))]
    CredReadW.restype = wintypes.BOOL
    CredFree = advapi32.CredFree
    CredFree.argtypes = [ctypes.c_void_p]
    CredFree.restype = None

    ok = CredReadW(target_name, CRED_TYPE_GENERIC, 0, ctypes.byref(cred_ptr))
    if not ok:
        return None

    try:
        cred = cred_ptr.contents
        blob_size = int(cred.CredentialBlobSize)
        if blob_size <= 0:
            return None
        blob = ctypes.string_at(cred.CredentialBlob, blob_size)
        text = blob.decode("utf-16-le") if blob_size % 2 == 0 else blob.decode("utf-8")
        data = json.loads(text)
        if isinstance(data, dict):
            return data
        return None
    except Exception:
        return None
    finally:
        CredFree(cred_ptr)


def load_windows_credentials(target_name: str = None):
    """将 Windows 凭据管理器中的配置注入到环境变量。"""
    global CREDENTIAL_SOURCE
    target = target_name or WINCRED_TARGET
    data = _load_windows_credentials(target)
    if not data:
        return None

    mapping = {
        "ECLOUD_AK": data.get("ECLOUD_AK") or data.get("ak"),
        "ECLOUD_SK": data.get("ECLOUD_SK") or data.get("sk"),
        "ECLOUD_PROJECT_NAME": data.get("ECLOUD_PROJECT_NAME") or data.get("project_name"),
        "ECLOUD_PROJECT_ID": data.get("ECLOUD_PROJECT_ID") or data.get("project_id"),
        "ECLOUD_DOMAIN_ID": data.get("ECLOUD_DOMAIN_ID") or data.get("domain_id"),
        "ECLOUD_IAM_HOST": data.get("ECLOUD_IAM_HOST") or data.get("iam_host"),
        "ECLOUD_LTS_HOST": data.get("ECLOUD_LTS_HOST") or data.get("lts_host"),
    }

    injected = False
    for key, value in mapping.items():
        if value and not os.getenv(key):
            os.environ[key] = str(value)
            injected = True

    if injected:
        CREDENTIAL_SOURCE = f"windows-credential-manager:{target}"
    return data


def load_local_credentials():
    """自动加载本地凭证文件。"""
    global LOADED_CREDENTIAL_FILE, CREDENTIAL_SOURCE
    candidates = []

    cwd_file = Path.cwd() / ".ecloud-credentials"
    candidates.append(cwd_file)

    script_dir = Path(__file__).resolve().parent
    for parent in [script_dir, *script_dir.parents]:
        candidates.append(parent / ".ecloud-credentials")

    candidates.append(Path.home() / ".ecloud-credentials")

    seen = set()
    for candidate in candidates:
        candidate_str = str(candidate)
        if candidate_str in seen:
            continue
        seen.add(candidate_str)
        if candidate.exists() and candidate.is_file():
            load_dotenv(candidate, override=False)
            LOADED_CREDENTIAL_FILE = candidate
            if CREDENTIAL_SOURCE == "default":
                CREDENTIAL_SOURCE = f"file:{candidate}"
            return candidate
    return None


# 优先级：运行环境变量 > Windows 凭据管理器 > 本地 .ecloud-credentials > 默认值
load_windows_credentials()
load_local_credentials()

AK = os.getenv("ECLOUD_AK", "WVG770HRR2GXK4CDOXPE")
SK = os.getenv("ECLOUD_SK", "0FBGQ5SFbSLx6PRurKf85Weo7dXyY8rCfX4uMMvT")
PROJECT_NAME = os.getenv("ECLOUD_PROJECT_NAME", "CIDC-RP-12")
PROJECT_ID = os.getenv("ECLOUD_PROJECT_ID", "0c041f0a3582abcd2fd2c01cc6c3ad5c")
DOMAIN_ID = os.getenv("ECLOUD_DOMAIN_ID", "0c041f0a3582abcd2fd2c01cc6c3ad5c")
IAM_HOST = os.getenv("ECLOUD_IAM_HOST", "iam.cidc-rp-12.joint.cmecloud.cn")
LTS_HOST = os.getenv("ECLOUD_LTS_HOST", "lts.cidc-rp-12.joint.cmecloud.cn")


def get_token():
    """使用 AK/SK 获取 Token（不需要签名）"""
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
            "scope": {
                "project": {"name": PROJECT_NAME}
            }
        }
    }
    
    try:
        response = requests.post(url, json=body, timeout=30, verify=False)
        if response.status_code in [200, 201]:
            token = response.headers.get("x-subject-token") or response.headers.get("X-Subject-Token")
            if token:
                return token
        return None
    except Exception:
        return None


def print_json(data, indent=2):
    """格式化输出 JSON"""
    print(json.dumps(data, indent=indent, ensure_ascii=False))


def query_alarm_rules(token: str, project_id: str, output_json: bool = False):
    """查询关键词告警规则列表"""
    url = f"https://{LTS_HOST}/v2/{project_id}/lts/alarms/keywords-alarm-rule"
    headers = {"X-Auth-Token": token, "Content-Type": "application/json;charset=UTF-8"}
    
    try:
        response = requests.get(url, headers=headers, timeout=30, verify=False)
        if response.status_code == 200:
            data = response.json()
            if output_json:
                print_json(data)
            else:
                rules = data.get("keywords_alarm_rules", [])
                print(f"✅ 找到 {len(rules)} 条告警规则")
                
                # 统计
                status_count = {}
                level_count = {}
                for rule in rules:
                    status = rule.get("status", "UNKNOWN")
                    level = rule.get("keywords_alarm_level", "UNKNOWN")
                    status_count[status] = status_count.get(status, 0) + 1
                    level_count[level] = level_count.get(level, 0) + 1
                
                print(f"状态：{status_count}")
                print(f"级别：{level_count}")
            return data
        else:
            print(f"❌ 失败：{response.status_code}")
            print(response.text[:500])
            return None
    except Exception as e:
        print(f"❌ 错误：{e}")
        return None


def query_alarm_instances(token: str, project_id: str, domain_id: str = None, output_json: bool = False):
    """查询已触发的告警实例"""
    if domain_id is None:
        domain_id = DOMAIN_ID
    
    url = f"https://{LTS_HOST}/v2/{project_id}/{domain_id}/lts/alarms/sql-alarm/query"
    headers = {"X-Auth-Token": token, "Content-Type": "application/json;charset=UTF-8"}
    
    body = {
        "offset": 0,
        "limit": 100
    }
    
    try:
        response = requests.post(url, headers=headers, json=body, timeout=30, verify=False)
        if response.status_code == 200:
            data = response.json()
            if output_json:
                print_json(data)
            else:
                instances = data.get("alarm_instances", [])
                total = data.get("total", len(instances))
                print(f"✅ 找到 {total} 条告警实例")
            return data
        else:
            print(f"❌ 失败：{response.status_code}")
            return None
    except Exception as e:
        print(f"❌ 错误：{e}")
        return None


def list_log_groups(token: str, project_id: str, output_json: bool = False):
    """查询日志组列表"""
    url = f"https://{LTS_HOST}/v2/{project_id}/lts/log-groups"
    headers = {"X-Auth-Token": token, "Content-Type": "application/json;charset=UTF-8"}
    
    try:
        response = requests.get(url, headers=headers, timeout=30, verify=False)
        if response.status_code == 200:
            data = response.json()
            if output_json:
                print_json(data)
            else:
                groups = data.get("log_groups", [])
                print(f"✅ 找到 {len(groups)} 个日志组")
            return data
        else:
            print(f"❌ 失败：{response.status_code}")
            return None
    except Exception as e:
        print(f"❌ 错误：{e}")
        return None


def list_log_streams(token: str, project_id: str, log_group_id: str = None, output_json: bool = False):
    """查询日志流列表"""
    if log_group_id:
        url = f"https://{LTS_HOST}/v2/{project_id}/lts/log-streams?log_group_id={log_group_id}"
    else:
        url = f"https://{LTS_HOST}/v2/{project_id}/lts/log-streams"
    
    headers = {"X-Auth-Token": token, "Content-Type": "application/json;charset=UTF-8"}
    
    try:
        response = requests.get(url, headers=headers, timeout=30, verify=False)
        if response.status_code == 200:
            data = response.json()
            if output_json:
                print_json(data)
            else:
                streams = data.get("log_streams", [])
                print(f"✅ 找到 {len(streams)} 个日志流")
            return data
        else:
            print(f"❌ 失败：{response.status_code}")
            return None
    except Exception as e:
        print(f"❌ 错误：{e}")
        return None


def query_logs(token: str, project_id: str, log_group_id: str, log_stream_id: str,
               keywords: str = "", hours: int = 1, limit: int = 50, output_json: bool = False):
    """查询日志内容"""
    url = f"https://{LTS_HOST}/v2/{project_id}/lts/logs/query"
    headers = {"X-Auth-Token": token, "Content-Type": "application/json;charset=UTF-8"}
    
    end_ms = int(datetime.now().timestamp() * 1000)
    start_ms = end_ms - (hours * 3600000)
    
    body = {
        "log_group_id": log_group_id,
        "log_stream_id": log_stream_id,
        "start_time": start_ms,
        "end_time": end_ms,
        "limit": limit,
        "is_desc": True,
        "highlight": True,
        "keywords": keywords
    }
    
    try:
        response = requests.post(url, headers=headers, json=body, timeout=30, verify=False)
        if response.status_code == 200:
            data = response.json()
            if output_json:
                print_json(data)
            else:
                logs = data.get("logs", [])
                total = data.get("total", len(logs))
                print(f"✅ 找到 {total} 条日志")
            return data
        else:
            print(f"❌ 失败：{response.status_code}")
            return None
    except Exception as e:
        print(f"❌ 错误：{e}")
        return None


def main():
    parser = argparse.ArgumentParser(description="LTS 日志告警查询工具")
    parser.add_argument("--action", choices=["rules", "instances", "groups", "streams", "logs", "all"],
                        default="rules", help="查询动作")
    parser.add_argument("--log-group-id", help="日志组 ID（查询日志流/日志时需要）")
    parser.add_argument("--log-stream-id", help="日志流 ID（查询日志时需要）")
    parser.add_argument("--keywords", default="", help="日志关键词")
    parser.add_argument("--hours", type=int, default=1, help="查询最近 N 小时的日志")
    parser.add_argument("--limit", type=int, default=50, help="返回条数限制")
    parser.add_argument("--json", action="store_true", help="输出 JSON 格式")
    parser.add_argument("--interactive", action="store_true", help="交互式菜单模式")
    parser.add_argument("--show-config", action="store_true", help="显示当前加载的配置来源（不输出完整密钥）")

    args = parser.parse_args()

    if args.show_config:
        print("当前配置：")
        print(f"  凭证来源: {CREDENTIAL_SOURCE}")
        print(f"  凭证文件: {LOADED_CREDENTIAL_FILE or '未加载'}")
        print(f"  Windows 凭据目标: {WINCRED_TARGET}")
        print(f"  ECLOUD_AK: {AK[:6]}***{AK[-4:] if len(AK) > 10 else ''}")
        print(f"  ECLOUD_PROJECT_NAME: {PROJECT_NAME}")
        print(f"  ECLOUD_PROJECT_ID: {PROJECT_ID}")
        print(f"  ECLOUD_IAM_HOST: {IAM_HOST}")
        print(f"  ECLOUD_LTS_HOST: {LTS_HOST}")
        return

    # 获取 Token
    token = get_token()
    if not token:
        print("❌ Token 获取失败，请检查 AK/SK 配置")
        sys.exit(1)
    
    if args.interactive:
        # 交互式菜单
        while True:
            print("\n" + "=" * 60)
            print("LTS 日志告警查询工具")
            print("=" * 60)
            print("1. 查询告警规则")
            print("2. 查询告警实例")
            print("3. 查询日志组")
            print("4. 查询日志流")
            print("5. 查询日志内容")
            print("0. 退出")
            
            choice = input("\n请选择 [0-5]: ").strip()
            
            if choice == "1":
                query_alarm_rules(token, PROJECT_ID, args.json)
            elif choice == "2":
                query_alarm_instances(token, PROJECT_ID, DOMAIN_ID, args.json)
            elif choice == "3":
                list_log_groups(token, PROJECT_ID, args.json)
            elif choice == "4":
                list_log_streams(token, PROJECT_ID, args.log_group_id, args.json)
            elif choice == "5":
                if not args.log_group_id or not args.log_stream_id:
                    print("❌ 需要提供 --log-group-id 和 --log-stream-id")
                    continue
                query_logs(token, PROJECT_ID, args.log_group_id, args.log_stream_id,
                          args.keywords, args.hours, args.limit, args.json)
            elif choice == "0":
                break
            else:
                print("❌ 无效选项")
    else:
        # 命令行模式
        if args.action == "rules":
            query_alarm_rules(token, PROJECT_ID, args.json)
        elif args.action == "instances":
            query_alarm_instances(token, PROJECT_ID, DOMAIN_ID, args.json)
        elif args.action == "groups":
            list_log_groups(token, PROJECT_ID, args.json)
        elif args.action == "streams":
            list_log_streams(token, PROJECT_ID, args.log_group_id, args.json)
        elif args.action == "logs":
            if not args.log_group_id or not args.log_stream_id:
                print("❌ 查询日志需要提供 --log-group-id 和 --log-stream-id")
                sys.exit(1)
            query_logs(token, PROJECT_ID, args.log_group_id, args.log_stream_id,
                      args.keywords, args.hours, args.limit, args.json)
        elif args.action == "all":
            print("=== 告警规则 ===")
            query_alarm_rules(token, PROJECT_ID, args.json)
            print("\n=== 告警实例 ===")
            query_alarm_instances(token, PROJECT_ID, DOMAIN_ID, args.json)
            print("\n=== 日志组 ===")
            list_log_groups(token, PROJECT_ID, args.json)
            print("\n=== 日志流 ===")
            list_log_streams(token, PROJECT_ID, args.json)


if __name__ == "__main__":
    main()
