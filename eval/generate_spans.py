#!/usr/bin/env python3
"""Generate span data with anomalies matching feature flag behaviors"""

import random
import uuid
from datetime import datetime, timedelta
from typing import List, Dict, Generator
from config import START_TIME, END_TIME, SERVICES, get_anomaly_windows, AnomalyWindow

# Operations per service (based on actual OTel demo)
SERVICE_OPERATIONS = {
    'adservice': [('GetAds', 'SPAN_KIND_SERVER', 'grpc')],
    'cartservice': [
        ('AddItem', 'SPAN_KIND_SERVER', 'grpc'),
        ('GetCart', 'SPAN_KIND_SERVER', 'grpc'),
        ('EmptyCart', 'SPAN_KIND_SERVER', 'grpc')
    ],
    'checkoutservice': [('PlaceOrder', 'SPAN_KIND_SERVER', 'grpc')],
    'currencyservice': [
        ('GetSupportedCurrencies', 'SPAN_KIND_SERVER', 'grpc'),
        ('Convert', 'SPAN_KIND_SERVER', 'grpc')
    ],
    'emailservice': [('SendOrderConfirmation', 'SPAN_KIND_SERVER', 'http')],
    'frontend': [
        ('GET /', 'SPAN_KIND_SERVER', 'http'),
        ('GET /cart', 'SPAN_KIND_SERVER', 'http'),
        ('GET /product/{id}', 'SPAN_KIND_SERVER', 'http'),
        ('POST /cart', 'SPAN_KIND_SERVER', 'http'),
        ('POST /checkout', 'SPAN_KIND_SERVER', 'http')
    ],
    'paymentservice': [('Charge', 'SPAN_KIND_SERVER', 'grpc')],
    'productcatalogservice': [
        ('ListProducts', 'SPAN_KIND_SERVER', 'grpc'),
        ('GetProduct', 'SPAN_KIND_SERVER', 'grpc'),
        ('SearchProducts', 'SPAN_KIND_SERVER', 'grpc')
    ],
    'recommendationservice': [('ListRecommendations', 'SPAN_KIND_SERVER', 'grpc')],
    'shippingservice': [
        ('GetQuote', 'SPAN_KIND_SERVER', 'grpc'),
        ('ShipOrder', 'SPAN_KIND_SERVER', 'grpc')
    ],
    'quoteservice': [('getQuote', 'SPAN_KIND_SERVER', 'http')],
    'frauddetectionservice': [('ProcessOrder', 'SPAN_KIND_CONSUMER', 'kafka')]
}

def is_in_anomaly_window(timestamp: datetime, windows: List[AnomalyWindow], service: str = None) -> AnomalyWindow:
    """Check if timestamp falls within any anomaly window for the given service"""
    for w in windows:
        if w.start <= timestamp <= w.end:
            if service is None or w.service == service:
                return w
    return None

def generate_trace_id() -> str:
    return uuid.uuid4().hex

def generate_span_id() -> str:
    return uuid.uuid4().hex[:16]

def generate_span(
    timestamp: datetime,
    service: str,
    operation: str,
    kind: str,
    protocol: str,
    anomaly: AnomalyWindow = None,
    trace_id: str = None,
    parent_span_id: str = None
) -> Dict:
    """Generate a single span document matching Data Prepper schema"""
    
    trace_id = trace_id or generate_trace_id()
    span_id = generate_span_id()
    
    # Base latency
    if protocol == 'grpc':
        base_latency_ms = random.uniform(10, 80)
    elif protocol == 'kafka':
        base_latency_ms = random.uniform(5, 30)
    else:
        base_latency_ms = random.uniform(20, 100)
    
    # Status defaults
    status_code = 0  # UNSET (success)
    status_message = ""
    
    # Apply anomaly effects
    if anomaly:
        params = anomaly.params or {}
        
        if anomaly.anomaly_type == 'error':
            target_op = params.get('operation', '')
            if target_op in operation or not target_op:
                error_rate = params.get('anomaly_error_rate', 0.8)
                if random.random() < error_rate:
                    status_code = 2  # ERROR
                    status_message = f"Error triggered by {anomaly.flag_name}"
        
        elif anomaly.anomaly_type == 'latency':
            latency_range = params.get('anomaly_latency_ms', (1000, 5000))
            base_latency_ms = random.uniform(*latency_range)
        
        elif anomaly.anomaly_type == 'memory_latency':
            latency_range = params.get('anomaly_latency_ms', (200, 500))
            base_latency_ms = random.uniform(*latency_range)
    
    duration_nanos = int(base_latency_ms * 1_000_000)
    start_time = timestamp
    end_time = timestamp + timedelta(milliseconds=base_latency_ms)
    
    # Build span document
    span = {
        "traceId": trace_id,
        "spanId": span_id,
        "parentSpanId": parent_span_id or "",
        "traceState": "",
        "name": operation,
        "kind": kind,
        "startTime": start_time.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z",
        "endTime": end_time.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z",
        "durationInNanos": duration_nanos,
        "serviceName": service,
        "events": [],
        "links": [],
        "droppedAttributesCount": 0,
        "droppedEventsCount": 0,
        "droppedLinksCount": 0,
        "traceGroup": operation.split()[0] if ' ' in operation else operation,
        "traceGroupFields": {
            "endTime": end_time.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z",
            "durationInNanos": duration_nanos,
            "statusCode": status_code
        },
        "resource.attributes.service@name": service,
        "resource.attributes.telemetry@sdk@language": get_sdk_language(service),
        "resource.attributes.host@name": f"{service}-pod-{random.randint(1,3)}",
        "instrumentationScope.name": service,
        "status.code": status_code,
        "status.message": status_message
    }
    
    # Add protocol-specific attributes
    if protocol == 'http':
        span["span.attributes.http@method"] = operation.split()[0] if ' ' in operation else "POST"
        span["span.attributes.http@route"] = operation.split()[1] if ' ' in operation else f"/{operation.lower()}"
        span["span.attributes.http@status_code"] = 500 if status_code == 2 else 200
    elif protocol == 'grpc':
        span["span.attributes.rpc@system"] = "grpc"
        span["span.attributes.rpc@service"] = f"oteldemo.{service.replace('service', '').title()}Service"
        span["span.attributes.rpc@method"] = operation
    elif protocol == 'kafka':
        span["span.attributes.messaging@system"] = "kafka"
        span["span.attributes.messaging@operation"] = "process"
    
    return span

def get_sdk_language(service: str) -> str:
    """Return SDK language based on service implementation"""
    lang_map = {
        'adservice': 'java',
        'cartservice': 'dotnet',
        'checkoutservice': 'go',
        'currencyservice': 'cpp',
        'emailservice': 'ruby',
        'frontend': 'nodejs',
        'paymentservice': 'nodejs',
        'productcatalogservice': 'go',
        'recommendationservice': 'python',
        'shippingservice': 'rust',
        'quoteservice': 'php',
        'frauddetectionservice': 'kotlin'
    }
    return lang_map.get(service, 'unknown')

def generate_spans(batch_size: int = 10000) -> Generator[List[Dict], None, None]:
    """Generate all span documents in batches"""
    
    anomaly_windows = get_anomaly_windows()
    current = START_TIME
    batch = []
    
    while current < END_TIME:
        for service, operations in SERVICE_OPERATIONS.items():
            # Check for traffic anomaly
            anomaly = is_in_anomaly_window(current, anomaly_windows, service)
            
            # Determine number of spans to generate
            spans_per_minute = 10  # baseline
            if anomaly and anomaly.anomaly_type == 'traffic':
                spans_per_minute = anomaly.params.get('anomaly_rps', 100)
            
            for _ in range(spans_per_minute):
                op_name, kind, protocol = random.choice(operations)
                
                # Check for operation-specific anomaly
                op_anomaly = None
                if anomaly:
                    target_op = anomaly.params.get('operation', '') if anomaly.params else ''
                    if not target_op or target_op in op_name:
                        op_anomaly = anomaly
                
                span = generate_span(
                    timestamp=current + timedelta(seconds=random.uniform(0, 60)),
                    service=service,
                    operation=op_name,
                    kind=kind,
                    protocol=protocol,
                    anomaly=op_anomaly
                )
                batch.append(span)
                
                if len(batch) >= batch_size:
                    yield batch
                    batch = []
        
        current += timedelta(minutes=1)
    
    if batch:
        yield batch

if __name__ == "__main__":
    # Test generation
    count = 0
    for batch in generate_spans(batch_size=1000):
        count += len(batch)
        if count >= 5000:
            break
    print(f"Generated {count} test spans")
    print(f"Sample span: {batch[0] if batch else 'empty'}")
