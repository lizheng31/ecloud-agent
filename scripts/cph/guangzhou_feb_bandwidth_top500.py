#!/usr/bin/env python3
"""
广州区域云手机 2026 年 2 月带宽 Top 500 报告
安全模式：串行查询，进度保存，断点续传
"""

import subprocess
import json
import time
import sys
import os
from datetime import datetime
from collections import defaultdict

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

ECloud = r"D:\download\executables\ecloud-cli-windows-amd64\ecloud.exe"
REGION = "CIDC-RP-2006"
NAMESPACE = "SYS.CPH"
FEB_START = int(datetime(2026, 2, 1, 0, 0, 0).timestamp() * 1000)
FEB_END = int(datetime(2026, 2, 28, 23, 59, 59).timestamp() * 1000)

PROGRESS_FILE = r"C:\Users\Lyzing\.openclaw\workspace\reports\guangzhou_feb_progress.json"
REPORT_FILE = r"C:\Users\Lyzing\.openclaw\workspace\reports\guangzhou_cph_bandwidth_top500_202602.csv"

def run_cli(args, timeout=60):
    cmd = [ECloud] + args + ["--cli-output=json"]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", timeout=timeout)
        if proc.returncode != 0:
            return None
        return json.loads(proc.stdout)
    except Exception as e:
        print(f"Error: {e}")
        return None

def save_progress(progress):
    with open(PROGRESS_FILE, "w", encoding="utf-8") as f:
        json.dump(progress, f, ensure_ascii=False, indent=2)

def load_progress():
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return None

def get_cloud_phones():
    print("[1/4] 获取云手机列表...")
    phones = []
    offset = 0
    while offset < 8000:
        data = run_cli(["CPH", "ListCloudPhones", f"--cli-region={REGION}", "--limit=100", f"--offset={offset}"])
        if not data or not data.get("phones"):
            break
        phones.extend(data["phones"])
        print(f"  已获取 {len(phones)} 台...", end="\r")
        if len(data["phones"]) < 100:
            break
        offset += 100
        time.sleep(0.3)
    print(f"  共获取 {len(phones)} 台云手机")
    return phones

def batch_query(batch):
    args = ["CES", "BatchListMetricData", f"--cli-region={REGION}", "--filter=average", "--period=3600", f"--from={FEB_START}", f"--to={FEB_END}"]
    for i, m in enumerate(batch):
        args.extend([
            f"--metrics.{i}.namespace={NAMESPACE}",
            f"--metrics.{i}.metric_name={m['metric_name']}",
            f"--metrics.{i}.dimensions.0.name=cph_id",
            f"--metrics.{i}.dimensions.0.value={m['cph_id']}",
            f"--metrics.{i}.dimensions.1.name=instance_id",
            f"--metrics.{i}.dimensions.1.value={m['instance_id']}"
        ])
    return run_cli(args, timeout=60)

def main():
    print("=" * 70)
    print("广州区域云手机 2026 年 2 月带宽 Top 500 报告")
    print("=" * 70)
    
    progress = load_progress()
    if progress:
        print(f"[恢复进度] 已完成 {progress['batch_done']}/{progress['total_batches']} 批")
        phone_data = defaultdict(lambda: {"rx_values": [], "tx_values": [], "phone_name": ""})
        for k, v in progress["phone_data"].items():
            phone_data[k] = v
    else:
        phone_data = defaultdict(lambda: {"rx_values": [], "tx_values": [], "phone_name": ""})
    
    phones = get_cloud_phones()
    if not phones:
        print("[ERROR] 未获取到云手机列表")
        return
    
    metrics = []
    for p in phones:
        metrics.append({"cph_id": p["phone_id"], "instance_id": p["server_id"], "phone_name": p["phone_name"], "metric_name": "cph_net_rx"})
        metrics.append({"cph_id": p["phone_id"], "instance_id": p["server_id"], "phone_name": p["phone_name"], "metric_name": "cph_net_tx"})
    
    batch_size = 50
    total_batches = (len(metrics) + batch_size - 1) // batch_size
    start_batch = progress["batch_done"] if progress else 0
    
    print(f"\n[2/4] 批量查询监控数据（第 {start_batch+1}/{total_batches} 批开始）...")
    print(f"  批次大小：{batch_size} 指标/批")
    print(f"  请求间隔：2 秒")
    print(f"  预计耗时：约 30 分钟")
    print()
    
    for i in range(start_batch * batch_size, len(metrics), batch_size):
        batch = metrics[i:i+batch_size]
        batch_num = i // batch_size + 1
        
        result = batch_query(batch)
        if result and "datapoints" in result:
            for dp in result["datapoints"]:
                metric = dp.get("metric", {})
                dims = {d["name"]: d["value"] for d in metric.get("dimensions", [])}
                cph_id = dims.get("cph_id", "")
                metric_name = metric.get("metric_name", "")
                values = [v["average"] for v in dp.get("datapoints", []) if v.get("average") is not None]
                if cph_id and values:
                    phone_data[cph_id]["phone_name"] = dims.get("phone_name", cph_id[:8])
                    if metric_name == "cph_net_rx":
                        phone_data[cph_id]["rx_values"].extend(values)
                    elif metric_name == "cph_net_tx":
                        phone_data[cph_id]["tx_values"].extend(values)
        
        progress = {
            "batch_done": batch_num,
            "total_batches": total_batches,
            "phone_data": {k: dict(v) for k, v in phone_data.items()},
            "timestamp": datetime.now().isoformat()
        }
        save_progress(progress)
        
        print(f"  批次 {batch_num}/{total_batches} 完成，已处理 {len(phone_data)} 台云手机", end="\r")
        
        if batch_num < total_batches:
            time.sleep(2)
    
    print("\n\n[3/4] 统计分析...")
    results = []
    for cph_id, data in phone_data.items():
        rx_avg = sum(data["rx_values"]) / len(data["rx_values"]) if data["rx_values"] else 0
        tx_avg = sum(data["tx_values"]) / len(data["tx_values"]) if data["tx_values"] else 0
        results.append({
            "cph_id": cph_id,
            "phone_name": data["phone_name"],
            "rx_avg_mbps": round(rx_avg * 8 / 1000000, 2),
            "tx_avg_mbps": round(tx_avg * 8 / 1000000, 2),
            "total_avg_mbps": round((rx_avg + tx_avg) * 8 / 1000000, 2)
        })
    results.sort(key=lambda x: x["total_avg_mbps"], reverse=True)
    
    print(f"\n[4/4] 生成报告...")
    with open(REPORT_FILE, "w", encoding="utf-8-sig") as f:
        f.write("排名，云机 ID，云机名称，下行平均 (Mbps)，上行平均 (Mbps)，总平均 (Mbps)\n")
        for i, r in enumerate(results[:500], 1):
            f.write(f"{i},{r['cph_id']},{r['phone_name']},{r['rx_avg_mbps']},{r['tx_avg_mbps']},{r['total_avg_mbps']}\n")
    
    os.unlink(PROGRESS_FILE)
    
    print(f"\n[OK] 报告已生成：{REPORT_FILE}")
    print(f"\n【Top 10 带宽实例】")
    print("-" * 90)
    print(f"{'排名':<6}{'云机名称':<35}{'下行 (Mbps)':<15}{'上行 (Mbps)':<15}{'总平均 (Mbps)':<15}")
    print("-" * 90)
    for i, r in enumerate(results[:10], 1):
        print(f"{i:<6}{r['phone_name']:<35}{r['rx_avg_mbps']:<15}{r['tx_avg_mbps']:<15}{r['total_avg_mbps']:<15}")
    print("-" * 90)
    
    print(f"\n【统计摘要】")
    print(f"  总云机数：{len(results)}")
    if results:
        print(f"  Top 1 总带宽：{results[0]['total_avg_mbps']} Mbps")
        print(f"  Top 100 平均带宽：{sum(r['total_avg_mbps'] for r in results[:100])/min(100,len(results)):.2f} Mbps")
        print(f"  Top 500 平均带宽：{sum(r['total_avg_mbps'] for r in results[:500])/min(500,len(results)):.2f} Mbps")

if __name__ == "__main__":
    main()
