#!/usr/bin/env python3
"""
和云 CES 监控数据导出工具
模拟界面导出功能，无 400 条限制
"""

import subprocess
import json
import time
import csv
from datetime import datetime

ECloud = r'D:\download\executables\ecloud-cli-windows-amd64\ecloud.exe'
REGION = 'CIDC-RP-12'
NAMESPACE = 'SYS.CPH'

def get_metric_data(metric_name, dim_key, dim_value, from_ms, to_ms, period=300):
    """查询单个指标的监控数据"""
    cmd = [
        ECloud, 'CES', 'ShowMetricData',
        '--cli-region=' + REGION,
        '--namespace=' + NAMESPACE,
        f'--metric_name={metric_name}',
        f'--dim.0={dim_key},{dim_value}',
        f'--from={from_ms}',
        f'--to={to_ms}',
        f'--period={period}',
        '--filter=average',
        '--cli-output=json'
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8')
    if proc.returncode != 0:
        print(f"Error: {proc.stderr}")
        return None
    return json.loads(proc.stdout)

def export_instance_bandwidth(phone_id, phone_name, server_id, from_ms, to_ms, period=300):
    """导出单个云机实例的带宽数据"""
    print(f"正在导出：{phone_name} ({phone_id})")
    
    rx_data = get_metric_data('net_rx', 'cph_id', phone_id, from_ms, to_ms, period)
    tx_data = get_metric_data('net_tx', 'cph_id', phone_id, from_ms, to_ms, period)
    
    # 合并数据
    rx_points = {p['timestamp']: p['average'] for p in rx_data.get('datapoints', [])} if rx_data else {}
    tx_points = {p['timestamp']: p['average'] for p in tx_data.get('datapoints', [])} if tx_data else {}
    
    all_timestamps = sorted(set(list(rx_points.keys()) + list(tx_points.keys())))
    
    rows = []
    for ts in all_timestamps:
        rows.append({
            'timestamp': ts,
            'datetime': datetime.fromtimestamp(ts/1000).strftime('%Y-%m-%d %H:%M:%S'),
            'phone_id': phone_id,
            'phone_name': phone_name,
            'server_id': server_id,
            'net_rx': rx_points.get(ts, ''),
            'net_tx': tx_points.get(ts, '')
        })
    
    return rows

def export_server_bandwidth(server_id, server_name, from_ms, to_ms, period=300):
    """导出服务器级别的带宽数据"""
    print(f"正在导出：{server_name} ({server_id})")
    
    rx_data = get_metric_data('net_rx', 'instance_id', server_id, from_ms, to_ms, period)
    tx_data = get_metric_data('net_tx', 'instance_id', server_id, from_ms, to_ms, period)
    
    rx_points = {p['timestamp']: p['average'] for p in rx_data.get('datapoints', [])} if rx_data else {}
    tx_points = {p['timestamp']: p['average'] for p in tx_data.get('datapoints', [])} if tx_data else {}
    
    all_timestamps = sorted(set(list(rx_points.keys()) + list(tx_points.keys())))
    
    rows = []
    for ts in all_timestamps:
        rows.append({
            'timestamp': ts,
            'datetime': datetime.fromtimestamp(ts/1000).strftime('%Y-%m-%d %H:%M:%S'),
            'server_id': server_id,
            'server_name': server_name,
            'net_rx': rx_points.get(ts, ''),
            'net_rx_mbps': round(rx_points.get(ts, 0) * 8 / 1000000, 2) if rx_points.get(ts) else '',
            'net_tx': tx_points.get(ts, ''),
            'net_tx_mbps': round(tx_points.get(ts, 0) * 8 / 1000000, 2) if tx_points.get(ts) else ''
        })
    
    return rows

def save_csv(rows, filename):
    """保存为 CSV 文件"""
    if not rows:
        print("无数据可保存")
        return
    
    fieldnames = list(rows[0].keys())
    with open(filename, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    
    print(f"已保存 {len(rows)} 条记录到：{filename}")

def main():
    # 时间范围：最近 24 小时
    to_ms = int(time.time() * 1000)
    from_ms = to_ms - 24 * 3600 * 1000
    
    print("=== 和云 CES 监控数据导出工具 ===")
    print(f"区域：{REGION}")
    print(f"时间范围：{datetime.fromtimestamp(from_ms/1000).strftime('%Y-%m-%d %H:%M:%S')} 到 {datetime.fromtimestamp(to_ms/1000).strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # 示例：导出之前分析过的几台服务器
    servers = [
        {'server_id': '237f7ca904754717ab1f41ade72e6d8e', 'server_name': 'wx-paas-ysj-0039'},
        {'server_id': '9071b14d439e4f33811e031a15591760', 'server_name': 'wx-paas-ysj-0013'},
        {'server_id': 'ea907e369ca141a18207dcc0015dc732', 'server_name': 'wx-paas-ysj-0029'},
        {'server_id': 'b9d5a08d4a1b487cacc8a7a83b221dd2', 'server_name': 'wx-paas-ysj-0008'},
    ]
    
    all_rows = []
    for srv in servers:
        rows = export_server_bandwidth(srv['server_id'], srv['server_name'], from_ms, to_ms)
        all_rows.extend(rows)
    
    # 保存
    filename = f"C:\\Users\\Lyzing\\.openclaw\\workspace\\reports\\ces_bandwidth_export_{time.strftime('%Y%m%d_%H%M%S')}.csv"
    save_csv(all_rows, filename)
    
    print()
    print("=== 使用说明 ===")
    print("1. 修改脚本中的 servers 列表，添加需要导出的服务器/实例")
    print("2. 调整 from_ms 和 to_ms 设置时间范围")
    print("3. period 参数：300=5 分钟，3600=1 小时，86400=1 天")
    print("4. 支持导出单个云机 (cph_id) 或服务器 (instance_id) 级别的数据")

if __name__ == '__main__':
    main()
