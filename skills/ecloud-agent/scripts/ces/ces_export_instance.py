#!/usr/bin/env python3
"""
导出指定云机实例的带宽监控数据
"""

import subprocess
import json
import time
import csv
from datetime import datetime

ECloud = r'D:\download\executables\ecloud-cli-windows-amd64\ecloud.exe'
REGION = 'CIDC-RP-12'
NAMESPACE = 'SYS.CPH'

# 目标实例
PHONE_ID = '937ea29ab08d47769ba4716fd840559b'
PHONE_NAME = 'wx-paas-ysj-0046-00090'
SERVER_ID = 'b79b20a3fd164fa2bb64783986176847'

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

def main():
    # 时间范围：最近 24 小时
    to_ms = int(time.time() * 1000)
    from_ms = to_ms - 24 * 3600 * 1000
    
    print("=== 和云 CES 监控数据导出 ===")
    print(f"实例：{PHONE_NAME} ({PHONE_ID})")
    print(f"服务器：{SERVER_ID}")
    print(f"区域：{REGION}")
    print(f"时间范围：{datetime.fromtimestamp(from_ms/1000).strftime('%Y-%m-%d %H:%M:%S')} 到 {datetime.fromtimestamp(to_ms/1000).strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"采样周期：5 分钟")
    print()
    
    # 查询 net_rx 和 net_tx - 先试 cph_id，如果没有数据再试 instance_id
    print("正在查询 net_rx (入网带宽) [cph_id 维度]...")
    rx_data = get_metric_data('net_rx', 'cph_id', PHONE_ID, from_ms, to_ms, period=300)
    
    print("正在查询 net_tx (出网带宽) [cph_id 维度]...")
    tx_data = get_metric_data('net_tx', 'cph_id', PHONE_ID, from_ms, to_ms, period=300)
    
    # 如果 cph_id 维度没有数据，尝试 instance_id 维度
    if not rx_data.get('datapoints') and not tx_data.get('datapoints'):
        print("[WARN] cph_id 维度无数据，尝试 instance_id 维度...")
        rx_data = get_metric_data('net_rx', 'instance_id', SERVER_ID, from_ms, to_ms, period=300)
        tx_data = get_metric_data('net_tx', 'instance_id', SERVER_ID, from_ms, to_ms, period=300)
    
    # 合并数据
    rx_points = {p['timestamp']: p['average'] for p in rx_data.get('datapoints', [])} if rx_data else {}
    tx_points = {p['timestamp']: p['average'] for p in tx_data.get('datapoints', [])} if tx_data else {}
    
    all_timestamps = sorted(set(list(rx_points.keys()) + list(tx_points.keys())))
    
    # 构建行数据
    rows = []
    for ts in all_timestamps:
        rx_val = rx_points.get(ts)
        tx_val = tx_points.get(ts)
        rows.append({
            'timestamp': ts,
            'datetime': datetime.fromtimestamp(ts/1000).strftime('%Y-%m-%d %H:%M:%S'),
            'phone_id': PHONE_ID,
            'phone_name': PHONE_NAME,
            'server_id': SERVER_ID,
            'net_rx_bps': int(rx_val) if rx_val else '',
            'net_rx_mbps': round(rx_val * 8 / 1000000, 2) if rx_val else '',
            'net_tx_bps': int(tx_val) if tx_val else '',
            'net_tx_mbps': round(tx_val * 8 / 1000000, 2) if tx_val else ''
        })
    
    # 保存 CSV
    filename = f"C:\\Users\\Lyzing\\.openclaw\\workspace\\reports\\ces_{PHONE_NAME}_bandwidth_{time.strftime('%Y%m%d_%H%M%S')}.csv"
    
    if rows:
        fieldnames = ['timestamp', 'datetime', 'phone_id', 'phone_name', 'server_id', 'net_rx_bps', 'net_rx_mbps', 'net_tx_bps', 'net_tx_mbps']
        with open(filename, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        
        print(f"\n[OK] 已保存 {len(rows)} 条记录")
        print(f"[FILE] 文件：{filename}")
        
        # 统计信息
        rx_vals = [r['net_rx_bps'] for r in rows if r['net_rx_bps']]
        tx_vals = [r['net_tx_bps'] for r in rows if r['net_tx_bps']]
        
        print()
        print("=== 统计摘要 ===")
        if rx_vals:
            print(f"入网 (RX): 平均={sum(rx_vals)/len(rx_vals):.0f} B/s ({sum(rx_vals)/len(rx_vals)*8/1000000:.2f} Mbps), "
                  f"峰值={max(rx_vals):.0f} B/s ({max(rx_vals)*8/1000000:.2f} Mbps)")
        if tx_vals:
            print(f"出网 (TX): 平均={sum(tx_vals)/len(tx_vals):.0f} B/s ({sum(tx_vals)/len(tx_vals)*8/1000000:.2f} Mbps), "
                  f"峰值={max(tx_vals):.0f} B/s ({max(tx_vals)*8/1000000:.2f} Mbps)")
    else:
        print("[WARN] 无数据返回，请检查实例 ID 或时间范围")

if __name__ == '__main__':
    main()
