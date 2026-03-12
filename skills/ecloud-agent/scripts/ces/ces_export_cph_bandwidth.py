#!/usr/bin/env python3
"""
导出指定云手机实例的带宽监控数据
监控维度：云手机服务器 - 云手机 (cph_id + instance_id)
指标：cph_net_rx (入网), cph_net_tx (出网)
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

def get_metric_data(metric_name, from_ms, to_ms, period=300):
    """查询单个指标的监控数据（云手机维度）"""
    cmd = [
        ECloud, 'CES', 'ShowMetricData',
        '--cli-region=' + REGION,
        '--namespace=' + NAMESPACE,
        f'--metric_name={metric_name}',
        f'--dim.0=cph_id,{PHONE_ID}',
        f'--dim.1=instance_id,{SERVER_ID}',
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
    
    print("=== 和云 CES 监控数据导出（云手机维度）===")
    print(f"监控维度：云手机服务器 - 云手机")
    print(f"云机：{PHONE_NAME} ({PHONE_ID})")
    print(f"服务器：{SERVER_ID}")
    print(f"区域：{REGION}")
    print(f"时间范围：{datetime.fromtimestamp(from_ms/1000).strftime('%Y-%m-%d %H:%M:%S')} 到 {datetime.fromtimestamp(to_ms/1000).strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"采样周期：5 分钟")
    print(f"指标：cph_net_rx (入网), cph_net_tx (出网)")
    print()
    
    # 查询 cph_net_rx 和 cph_net_tx
    print("正在查询 cph_net_rx (入网带宽)...")
    rx_data = get_metric_data('cph_net_rx', from_ms, to_ms, period=300)
    
    print("正在查询 cph_net_tx (出网带宽)...")
    tx_data = get_metric_data('cph_net_tx', from_ms, to_ms, period=300)
    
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
            'cph_net_rx_bps': int(rx_val) if rx_val else '',
            'cph_net_rx_mbps': round(rx_val * 8 / 1000000, 2) if rx_val else '',
            'cph_net_tx_bps': int(tx_val) if tx_val else '',
            'cph_net_tx_mbps': round(tx_val * 8 / 1000000, 2) if tx_val else ''
        })
    
    # 保存 CSV
    filename = f"C:\\Users\\Lyzing\\.openclaw\\workspace\\reports\\ces_{PHONE_NAME}_cph_bandwidth_{time.strftime('%Y%m%d_%H%M%S')}.csv"
    
    if rows:
        fieldnames = ['timestamp', 'datetime', 'phone_id', 'phone_name', 'server_id', 'cph_net_rx_bps', 'cph_net_rx_mbps', 'cph_net_tx_bps', 'cph_net_tx_mbps']
        with open(filename, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        
        print(f"\n[OK] 已保存 {len(rows)} 条记录")
        print(f"[FILE] 文件：{filename}")
        
        # 统计信息
        rx_vals = [r['cph_net_rx_bps'] for r in rows if r['cph_net_rx_bps']]
        tx_vals = [r['cph_net_tx_bps'] for r in rows if r['cph_net_tx_bps']]
        
        print()
        print("=== 统计摘要 ===")
        if rx_vals:
            rx_sorted = sorted(rx_vals)
            p95_idx = int(len(rx_sorted) * 0.95)
            print(f"入网 (cph_net_rx):")
            print(f"  平均={sum(rx_vals)/len(rx_vals):.0f} B/s ({sum(rx_vals)/len(rx_vals)*8/1000000:.2f} Mbps)")
            print(f"  峰值={max(rx_vals):.0f} B/s ({max(rx_vals)*8/1000000:.2f} Mbps)")
            print(f"  P95={rx_sorted[p95_idx] if p95_idx < len(rx_sorted) else max(rx_vals):.0f} B/s ({(rx_sorted[p95_idx] if p95_idx < len(rx_sorted) else max(rx_vals))*8/1000000:.2f} Mbps)")
        if tx_vals:
            tx_sorted = sorted(tx_vals)
            p95_idx = int(len(tx_sorted) * 0.95)
            print(f"出网 (cph_net_tx):")
            print(f"  平均={sum(tx_vals)/len(tx_vals):.0f} B/s ({sum(tx_vals)/len(tx_vals)*8/1000000:.2f} Mbps)")
            print(f"  峰值={max(tx_vals):.0f} B/s ({max(tx_vals)*8/1000000:.2f} Mbps)")
            print(f"  P95={tx_sorted[p95_idx] if p95_idx < len(tx_sorted) else max(tx_vals):.0f} B/s ({(tx_sorted[p95_idx] if p95_idx < len(tx_sorted) else max(tx_vals))*8/1000000:.2f} Mbps)")
    else:
        print("[WARN] 无数据返回，请检查实例 ID 或时间范围")

if __name__ == '__main__':
    main()
