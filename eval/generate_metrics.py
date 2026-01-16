#!/usr/bin/env python3
"""Generate SS4O metrics with anomalies matching feature flags"""

import random
import uuid
from datetime import datetime, timedelta
from typing import List, Dict, Generator
from config import START_TIME, END_TIME, SERVICES, get_anomaly_windows, AnomalyWindow

# Key metrics to generate
METRICS = [
    ('system.cpu.utilization', 'Gauge', '1'),
    ('system.memory.usage', 'Gauge', 'By'),
    ('process.runtime.jvm.memory.usage', 'Gauge', 'By'),
    ('http.server.request.duration', 'Histogram', 'ms'),
    ('rpc.server.duration', 'Histogram', 'ms'),
]

BASE_MEMORY_MB = {
    'adservice': 350, 'cartservice': 280, 'checkoutservice': 200,
    'currencyservice': 150, 'emailservice': 500, 'frontend': 400,
    'paymentservice': 250, 'productcatalogservice': 180,
    'recommendationservice': 400, 'shippingservice': 120,
    'quoteservice': 100, 'frauddetectionservice': 300
}

def is_in_anomaly(ts: datetime, windows: List[AnomalyWindow], service: str) -> AnomalyWindow:
    for w in windows:
        if w.start <= ts <= w.end and w.service == service:
            return w
    return None

def generate_metric(ts: datetime, service: str, name: str, kind: str, unit: str, anomaly: AnomalyWindow = None) -> Dict:
    """Generate a single metric document matching SS4O schema"""
    
    value = 0.0
    
    if name == 'system.cpu.utilization':
        value = random.uniform(0.15, 0.35)
        if anomaly and anomaly.anomaly_type == 'cpu':
            cpu_range = anomaly.params.get('anomaly_cpu', (0.85, 0.98))
            value = random.uniform(*cpu_range)
    
    elif name == 'system.memory.usage':
        base = BASE_MEMORY_MB.get(service, 300)
        value = base * (1 + random.uniform(-0.1, 0.1)) * 1024 * 1024
        
        if anomaly and anomaly.anomaly_type in ('memory', 'memory_latency'):
            if anomaly.params.get('ramp'):
                progress = (ts - anomaly.start).total_seconds() / (anomaly.end - anomaly.start).total_seconds()
                mult = anomaly.params.get('leak_multiplier', 4)
                value = base * (1 + (mult - 1) * progress) * 1024 * 1024
            else:
                value = anomaly.params.get('anomaly_mb', base * 2) * 1024 * 1024
    
    elif name == 'process.runtime.jvm.memory.usage':
        if service not in ('adservice', 'frauddetectionservice'):
            return None
        base = BASE_MEMORY_MB.get(service, 300)
        value = base * (1 + random.uniform(-0.1, 0.1)) * 1024 * 1024
        if anomaly and anomaly.anomaly_type == 'cpu':
            value = base * random.uniform(1.3, 1.6) * 1024 * 1024
    
    elif name in ('http.server.request.duration', 'rpc.server.duration'):
        value = random.uniform(10, 80)
        if anomaly and anomaly.anomaly_type == 'memory_latency':
            value = random.uniform(200, 500)
    
    if value is None:
        return None
    
    return {
        "@timestamp": ts.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z",
        "time": ts.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z",
        "startTime": ts.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z",
        "name": name,
        "kind": kind,
        "unit": unit,
        "value": round(value, 6) if 'cpu' in name else round(value),
        "serviceName": service,
        "instrumentationScope": {"name": f"{service}-metrics", "version": "1.0.0"},
        "attributes": {
            "metric": {
                "attributes": {
                    "state": "idle" if 'cpu' in name else None
                }
            },
            "resource": {
                "attributes": {
                    "service@name": service,
                    "host@name": f"{service}-pod-1",
                    "container@id": uuid.uuid4().hex[:12]
                }
            }
        }
    }

def generate_metrics(batch_size: int = 5000) -> Generator[List[Dict], None, None]:
    """Generate all metric documents in batches"""
    windows = get_anomaly_windows()
    current = START_TIME
    batch = []
    
    while current < END_TIME:
        for service in SERVICES:
            anomaly = is_in_anomaly(current, windows, service)
            
            for name, kind, unit in METRICS:
                metric = generate_metric(current, service, name, kind, unit, anomaly)
                if metric:
                    batch.append(metric)
                    if len(batch) >= batch_size:
                        yield batch
                        batch = []
        
        current += timedelta(minutes=1)
    
    if batch:
        yield batch

if __name__ == "__main__":
    count = 0
    for batch in generate_metrics(1000):
        count += len(batch)
        if count >= 3000:
            break
    print(f"Generated {count} test metrics")
