#!/usr/bin/env python3
"""
和云 CPH 带宽告警汇总（基于 ecloud CLI）

特点：
- 优先走 ecloud CLI，不直接调 API
- 自动分页（处理 ListAlarmHistories 单次最多 100 条）
- 支持单区域 / 多区域 / 全区域
- 支持按 region / server / phone 汇总
- 可选解析云机名、服务器名

示例：
  python cph_alarm_summary.py --region CIDC-RP-12 --hours 24 --group-by phone --with-names
  python cph_alarm_summary.py --all-regions --hours 24 --group-by region
  python cph_alarm_summary.py --all-regions --hours 24 --group-by server --top 20 --with-names
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

DEFAULT_ECLOUD = r"D:\download\executables\ecloud-cli-windows-amd64\ecloud.exe"
DEFAULT_PAGE_SIZE = 100

REGIONS = {
    "CIDC-RP-11": "华北节点2",
    "CIDC-RP-12": "华东节点1（无锡）",
    "CIDC-RP-13": "华东节点2（福建）",
    "CIDC-RP-19": "东北节点1（辽宁）",
    "CIDC-RP-2000": "华东节点3（浙江）",
    "CIDC-RP-2005": "华北-廊坊",
    "CIDC-RP-2006": "华南-广州4",
    "CIDC-RP-2011": "西北-咸阳",
    "CIDC-RP-2088": "华东-青岛",
}

CPH_METRICS = {"cph_net_rx", "cph_net_tx"}


def is_bandwidth_related(item: Dict[str, Any]) -> bool:
    metric_name = item.get("metric", {}).get("metric_name")
    alarm_name = (item.get("alarm_name") or "").lower()
    return "bandwidth" in alarm_name or metric_name in CPH_METRICS


def alarm_object_key(item: Dict[str, Any]) -> tuple[Any, Any, tuple[tuple[str, str], ...]]:
    metric = item.get("metric", {})
    dims = tuple(
        sorted(
            (dim.get("name") or "", dim.get("value") or "")
            for dim in metric.get("dimensions", [])
            if dim.get("name")
        )
    )
    return (item.get("alarm_id"), metric.get("metric_name"), dims)


def run_cli(ecloud: str, args: List[str]) -> Dict[str, Any]:
    cmd = [ecloud] + args + ["--cli-output=json"]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or proc.stdout.strip() or f"CLI exit {proc.returncode}")
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"JSON parse failed: {exc}; raw={proc.stdout[:500]}") from exc


def fetch_alarm_histories(ecloud: str, region: str, hours: int | None, status: str, page_size: int) -> List[Dict[str, Any]]:
    now_ms = int(time.time() * 1000)

    all_items: List[Dict[str, Any]] = []
    start = 0
    while True:
        query_args = [
            "CES",
            "ListAlarmHistories",
            f"--cli-region={region}",
            "--namespace=SYS.CPH",
            f"--limit={page_size}",
            f"--start={start}",
        ]

        if hours is not None:
            from_ms = now_ms - hours * 3600 * 1000
            query_args.extend([
                f"--from={from_ms}",
                f"--to={now_ms}",
            ])

        data = run_cli(ecloud, query_args)
        items = data.get("alarm_histories", [])
        total = data.get("meta_data", {}).get("total", 0)
        all_items.extend(items)
        start += page_size
        if start >= total:
            break

    bandwidth_items = [item for item in all_items if is_bandwidth_related(item)]

    latest_by_object: Dict[tuple[Any, Any, tuple[tuple[str, str], ...]], Dict[str, Any]] = {}
    for item in bandwidth_items:
        key = alarm_object_key(item)
        prev = latest_by_object.get(key)
        if prev is None or (item.get("trigger_time") or 0) > (prev.get("trigger_time") or 0):
            latest_by_object[key] = item

    return [item for item in latest_by_object.values() if item.get("alarm_status") == status]


def extract_dims(item: Dict[str, Any]) -> Dict[str, str]:
    dims = {}
    for dim in item.get("metric", {}).get("dimensions", []):
        name = dim.get("name")
        value = dim.get("value")
        if name:
            dims[name] = value
    return dims


def safe_phone_detail(ecloud: str, region: str, phone_id: str) -> Dict[str, Any]:
    try:
        return run_cli(ecloud, ["CPH", "ShowCloudPhoneDetail", f"--cli-region={region}", f"--phone_id={phone_id}"])
    except Exception:
        return {}


def safe_server_detail(ecloud: str, region: str, server_id: str) -> Dict[str, Any]:
    try:
        return run_cli(ecloud, ["CPH", "ShowCloudPhoneServerDetail", f"--cli-region={region}", f"--server_id={server_id}"])
    except Exception:
        return {}


def summarize_region(region: str, region_name: str, items: List[Dict[str, Any]]) -> Dict[str, Any]:
    unique_cph = set()
    unique_servers = set()
    metric_counts = Counter()
    cph_counts = Counter()

    for item in items:
        dims = extract_dims(item)
        cph_id = dims.get("cph_id")
        server_id = dims.get("instance_id")
        metric = item.get("metric", {}).get("metric_name")
        if cph_id:
            unique_cph.add(cph_id)
            cph_counts[cph_id] += 1
        if server_id:
            unique_servers.add(server_id)
        if metric:
            metric_counts[metric] += 1

    return {
        "region": region,
        "region_name": region_name,
        "alarm_records": len(items),
        "unique_cloud_phones": len(unique_cph),
        "unique_servers": len(unique_servers),
        "metric_counts": dict(metric_counts),
        "top_cph_counts": cph_counts.most_common(10),
    }


def summarize_phone(ecloud: str, region: str, region_name: str, items: List[Dict[str, Any]], with_names: bool) -> List[Dict[str, Any]]:
    by_phone: Dict[str, Dict[str, Any]] = defaultdict(lambda: {
        "count": 0,
        "metrics": Counter(),
        "alarms": Counter(),
        "server_id": "",
    })

    for item in items:
        dims = extract_dims(item)
        cph_id = dims.get("cph_id")
        server_id = dims.get("instance_id")
        if not cph_id:
            continue
        rec = by_phone[cph_id]
        rec["count"] += 1
        if server_id:
            rec["server_id"] = server_id
        metric = item.get("metric", {}).get("metric_name")
        if metric:
            rec["metrics"][metric] += 1
        alarm_name = item.get("alarm_name")
        if alarm_name:
            rec["alarms"][alarm_name] += 1

    phone_cache: Dict[str, Dict[str, Any]] = {}
    server_cache: Dict[str, Dict[str, Any]] = {}
    rows = []

    for cph_id, rec in by_phone.items():
        phone_name = ""
        server_id = rec["server_id"]
        server_name = ""

        if with_names:
            if cph_id not in phone_cache:
                phone_cache[cph_id] = safe_phone_detail(ecloud, region, cph_id)
            detail = phone_cache[cph_id]
            phone_name = detail.get("phone_name", "")
            server_id = detail.get("server_id", server_id)
            if server_id and server_id not in server_cache:
                server_cache[server_id] = safe_server_detail(ecloud, region, server_id)
            if server_id:
                server_name = server_cache.get(server_id, {}).get("server_name", "")

        rows.append({
            "region": region,
            "region_name": region_name,
            "cloud_phone_name": phone_name,
            "cloud_phone_id": cph_id,
            "server_name": server_name,
            "server_id": server_id,
            "alarm_count": rec["count"],
            "rx_count": rec["metrics"].get("cph_net_rx", 0),
            "tx_count": rec["metrics"].get("cph_net_tx", 0),
            "top_alarm_names": rec["alarms"].most_common(5),
        })

    rows.sort(key=lambda x: (-x["alarm_count"], x["region"], x["cloud_phone_id"]))
    return rows


def summarize_server(ecloud: str, region: str, region_name: str, items: List[Dict[str, Any]], with_names: bool) -> List[Dict[str, Any]]:
    by_server: Dict[str, Dict[str, Any]] = defaultdict(lambda: {
        "count": 0,
        "metrics": Counter(),
        "alarms": Counter(),
        "phones": set(),
    })

    for item in items:
        dims = extract_dims(item)
        cph_id = dims.get("cph_id")
        server_id = dims.get("instance_id")
        if not server_id:
            continue
        rec = by_server[server_id]
        rec["count"] += 1
        if cph_id:
            rec["phones"].add(cph_id)
        metric = item.get("metric", {}).get("metric_name")
        if metric:
            rec["metrics"][metric] += 1
        alarm_name = item.get("alarm_name")
        if alarm_name:
            rec["alarms"][alarm_name] += 1

    server_cache: Dict[str, Dict[str, Any]] = {}
    rows = []
    for server_id, rec in by_server.items():
        server_name = ""
        if with_names:
            if server_id not in server_cache:
                server_cache[server_id] = safe_server_detail(ecloud, region, server_id)
            server_name = server_cache[server_id].get("server_name", "")

        rows.append({
            "region": region,
            "region_name": region_name,
            "server_name": server_name,
            "server_id": server_id,
            "affected_phones": len(rec["phones"]),
            "alarm_count": rec["count"],
            "rx_count": rec["metrics"].get("cph_net_rx", 0),
            "tx_count": rec["metrics"].get("cph_net_tx", 0),
            "top_alarm_names": rec["alarms"].most_common(5),
        })

    rows.sort(key=lambda x: (-x["alarm_count"], x["region"], x["server_id"]))
    return rows


def render_text(group_by: str, rows: List[Dict[str, Any]], total_regions: int, hours: int | None, status: str, top: int) -> str:
    window = f"{hours}h" if hours is not None else "default(7d)"
    lines = [f"CPH bandwidth alarms | window={window} | status={status} | group_by={group_by} | queried_regions={total_regions}"]
    if not rows:
        lines.append("No matching alarms.")
        return "\n".join(lines)

    shown = rows[:top] if top > 0 else rows
    for idx, row in enumerate(shown, start=1):
        if group_by == "region":
            lines.append(
                f"{idx}. {row['region_name']} ({row['region']}) | alarms={row['alarm_records']} | phones={row['unique_cloud_phones']} | servers={row['unique_servers']} | rx={row['metric_counts'].get('cph_net_rx', 0)} | tx={row['metric_counts'].get('cph_net_tx', 0)}"
            )
        elif group_by == "server":
            name = row.get("server_name") or row["server_id"]
            lines.append(
                f"{idx}. {name} | region={row['region']} | alarms={row['alarm_count']} | phones={row['affected_phones']} | rx={row['rx_count']} | tx={row['tx_count']}"
            )
        else:
            name = row.get("cloud_phone_name") or row["cloud_phone_id"]
            server_name = row.get("server_name") or row.get("server_id") or ""
            lines.append(
                f"{idx}. {name} | region={row['region']} | server={server_name} | alarms={row['alarm_count']} | rx={row['rx_count']} | tx={row['tx_count']}"
            )
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="和云 CPH 带宽告警汇总（基于 ecloud CLI）")
    parser.add_argument("--ecloud", default=DEFAULT_ECLOUD, help="ecloud CLI 路径")
    parser.add_argument("--region", help="单个区域，例如 CIDC-RP-12")
    parser.add_argument("--regions", help="多个区域，逗号分隔，例如 CIDC-RP-12,CIDC-RP-2006")
    parser.add_argument("--all-regions", action="store_true", help="扫描预置的所有区域")
    parser.add_argument("--hours", type=int, default=None, help="查询最近多少小时；不传则使用接口默认时间范围（最近7天）")
    parser.add_argument("--status", default="alarm", choices=["alarm", "ok", "insufficient_data"], help="告警状态")
    parser.add_argument("--group-by", default="region", choices=["region", "server", "phone"], help="汇总维度")
    parser.add_argument("--top", type=int, default=20, help="文本输出时最多展示多少条；0 表示全部")
    parser.add_argument("--page-size", type=int, default=DEFAULT_PAGE_SIZE, help="每页大小，建议保留 100")
    parser.add_argument("--with-names", action="store_true", help="补查云机名/服务器名")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    return parser.parse_args()


def select_regions(args: argparse.Namespace) -> List[str]:
    if args.all_regions:
        return list(REGIONS.keys())
    if args.regions:
        return [r.strip() for r in args.regions.split(",") if r.strip()]
    if args.region:
        return [args.region]
    return ["CIDC-RP-12"]


def main() -> int:
    args = parse_args()
    ecloud = args.ecloud
    if not Path(ecloud).exists():
        print(json.dumps({"error": f"ecloud not found: {ecloud}"}, ensure_ascii=False))
        return 2

    selected_regions = select_regions(args)
    results: List[Dict[str, Any]] = []
    errors: List[Dict[str, Any]] = []

    for region in selected_regions:
        region_name = REGIONS.get(region, region)
        try:
            items = fetch_alarm_histories(ecloud, region, args.hours, args.status, args.page_size)
            if args.group_by == "region":
                results.append(summarize_region(region, region_name, items))
            elif args.group_by == "server":
                results.extend(summarize_server(ecloud, region, region_name, items, args.with_names))
            else:
                results.extend(summarize_phone(ecloud, region, region_name, items, args.with_names))
        except Exception as exc:
            errors.append({"region": region, "region_name": region_name, "error": str(exc)})

    if args.group_by == "region":
        results.sort(key=lambda x: (-x["alarm_records"], x["region"]))

    payload = {
        "meta": {
            "hours": args.hours,
            "status": args.status,
            "group_by": args.group_by,
            "regions": selected_regions,
            "queried_regions": len(selected_regions),
            "result_count": len(results),
            "error_count": len(errors),
        },
        "results": results,
        "errors": errors,
    }

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(render_text(args.group_by, results, len(selected_regions), args.hours, args.status, args.top))
        if errors:
            print("\nErrors:")
            for err in errors:
                print(f"- {err['region']} ({err['region_name']}): {err['error']}")
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
