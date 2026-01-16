#!/usr/bin/env python3
"""Generate SS4O logs with anomalies matching feature flags"""

import random
import uuid
from datetime import datetime, timedelta
from typing import List, Dict, Generator
from config import START_TIME, END_TIME, SERVICES, get_anomaly_windows, AnomalyWindow

# Severity levels: 1=TRACE, 5=DEBUG, 9=INFO, 13=WARN, 17=ERROR, 21=FATAL
SEVERITY_MAP = {
    'TRACE': 1, 'DEBUG': 5, 'INFO': 9, 'WARN': 13, 'ERROR': 17, 'FATAL': 21
}

def is_in_anomaly(ts: datetime, windows: List[AnomalyWindow], service: str) -> AnomalyWindow:
    for w in windows:
        if w.start <= ts <= w.end and w.service == service:
            return w
    return None

def generate_log(ts: datetime, service: str, anomaly: AnomalyWindow = None) -> Dict:
    """Generate a single log document matching SS4O schema"""
    
    severity = 'INFO'
    severity_num = 9
    body = f"Processing request in {service}"
    err = None
    
    # Normal error rate ~1%
    if random.random() < 0.01:
        severity = 'ERROR'
        severity_num = 17
        body = f"Error processing request in {service}"
        err = "Unexpected error occurred"
    
    # Apply anomaly effects
    if anomaly and anomaly.anomaly_type == 'error':
        error_rate = anomaly.params.get('anomaly_error_rate', 0.8)
        if random.random() < error_rate:
            severity = 'ERROR'
            severity_num = 17
            body = f"Error: {anomaly.description}"
            err = f"Exception triggered by {anomaly.flag_name}"
    
    trace_id = uuid.uuid4().hex
    span_id = uuid.uuid4().hex[:16]
    
    doc = {
        "time": ts.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z",
        "observedTime": ts.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z",
        "body": body,
        "severityText": severity,
        "severityNumber": severity_num,
        "serviceName": service,
        "traceId": trace_id,
        "spanId": span_id,
        "droppedAttributesCount": 0,
        "flags": 0,
        "instrumentationScope": {"name": service},
        "log": {
            "attributes": {
                "level": severity.lower(),
                "serviceName": service,
                "severity": severity,
                "otelServiceName": service,
                "otelTraceID": trace_id,
                "otelSpanID": span_id
            }
        },
        "resource": {
            "attributes": {
                "service@name": service,
                "host@name": f"{service}-pod-{random.randint(1,3)}",
                "container@id": uuid.uuid4().hex[:12],
                "telemetry@sdk@language": get_lang(service)
            }
        }
    }
    
    if err:
        doc["log"]["attributes"]["err"] = err
    
    return doc

def get_lang(service: str) -> str:
    return {
        'adservice': 'java', 'cartservice': 'dotnet', 'checkoutservice': 'go',
        'currencyservice': 'cpp', 'emailservice': 'ruby', 'frontend': 'nodejs',
        'paymentservice': 'nodejs', 'productcatalogservice': 'go',
        'recommendationservice': 'python', 'shippingservice': 'rust',
        'quoteservice': 'php', 'frauddetectionservice': 'kotlin'
    }.get(service, 'unknown')

def generate_logs(batch_size: int = 5000) -> Generator[List[Dict], None, None]:
    """Generate all log documents in batches"""
    windows = get_anomaly_windows()
    current = START_TIME
    batch = []
    
    while current < END_TIME:
        for service in SERVICES:
            anomaly = is_in_anomaly(current, windows, service)
            
            # Base: ~5 logs per minute per service
            logs_per_min = 5
            if anomaly and anomaly.anomaly_type == 'traffic':
                logs_per_min = anomaly.params.get('traffic_multiplier', 100)
            
            for _ in range(logs_per_min):
                log_ts = current + timedelta(seconds=random.uniform(0, 60))
                batch.append(generate_log(log_ts, service, anomaly))
                
                if len(batch) >= batch_size:
                    yield batch
                    batch = []
        
        current += timedelta(minutes=1)
    
    if batch:
        yield batch

if __name__ == "__main__":
    count = 0
    for batch in generate_logs(1000):
        count += len(batch)
        if count >= 3000:
            break
    print(f"Generated {count} test logs")
