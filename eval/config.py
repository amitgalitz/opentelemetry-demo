#!/usr/bin/env python3
"""Configuration for OTel eval data generation"""

from datetime import datetime, timedelta
from dataclasses import dataclass, field
from typing import List, Dict, Any

END_TIME = datetime.utcnow()
START_TIME = END_TIME - timedelta(days=3)

# Index names matching SS4O format
LOGS_INDEX = "ss4o_logs-otel-eval"
METRICS_INDEX = "ss4o_metrics-otel-eval"

SERVICES = [
    'adservice', 'cartservice', 'checkoutservice', 'currencyservice',
    'emailservice', 'frontend', 'paymentservice', 'productcatalogservice',
    'recommendationservice', 'shippingservice', 'quoteservice', 'frauddetectionservice'
]

@dataclass
class AnomalyWindow:
    start: datetime
    end: datetime
    service: str
    flag_name: str
    anomaly_type: str
    description: str
    params: Dict[str, Any] = field(default_factory=dict)

def get_anomaly_windows() -> List[AnomalyWindow]:
    return [
        # adHighCpu - 4 threads doing Math.log() continuously
        AnomalyWindow(
            start=END_TIME - timedelta(days=2, hours=14),
            end=END_TIME - timedelta(days=2, hours=13, minutes=30),
            service='adservice',
            flag_name='adHighCpu',
            anomaly_type='cpu',
            description='CPU spike from busy threads',
            params={'normal_cpu': (0.15, 0.35), 'anomaly_cpu': (0.85, 0.98)}
        ),
        # emailMemoryLeak - mail deliveries accumulate
        AnomalyWindow(
            start=END_TIME - timedelta(days=1, hours=20),
            end=END_TIME - timedelta(days=1, hours=19),
            service='emailservice',
            flag_name='emailMemoryLeak',
            anomaly_type='memory',
            description='Memory leak from accumulated mail',
            params={'normal_mb': 500, 'leak_multiplier': 4, 'ramp': True}
        ),
        # recommendationCacheFailure - unbounded cache growth
        AnomalyWindow(
            start=END_TIME - timedelta(days=1, hours=10),
            end=END_TIME - timedelta(days=1, hours=9, minutes=30),
            service='recommendationservice',
            flag_name='recommendationCacheFailure',
            anomaly_type='memory_latency',
            description='Cache grows unbounded',
            params={'normal_mb': 400, 'anomaly_mb': 900}
        ),
        # cartFailure - EmptyCart throws RpcException
        AnomalyWindow(
            start=END_TIME - timedelta(days=2, hours=8),
            end=END_TIME - timedelta(days=2, hours=7, minutes=30),
            service='cartservice',
            flag_name='cartFailure',
            anomaly_type='error',
            description='EmptyCart fails with RpcException',
            params={'anomaly_error_rate': 0.85}
        ),
        # productCatalogFailure - GetProduct fails for specific product
        AnomalyWindow(
            start=END_TIME - timedelta(days=1, hours=16),
            end=END_TIME - timedelta(days=1, hours=15, minutes=30),
            service='productcatalogservice',
            flag_name='productCatalogFailure',
            anomaly_type='error',
            description='GetProduct returns Internal error',
            params={'anomaly_error_rate': 0.15}
        ),
        # paymentFailure - Charge fails at configured rate
        AnomalyWindow(
            start=END_TIME - timedelta(days=1, hours=6),
            end=END_TIME - timedelta(days=1, hours=5, minutes=30),
            service='paymentservice',
            flag_name='paymentFailure',
            anomaly_type='error',
            description='Payment charge fails',
            params={'anomaly_error_rate': 0.90}
        ),
        # loadGeneratorFloodHomepage - 100x traffic
        AnomalyWindow(
            start=END_TIME - timedelta(hours=12),
            end=END_TIME - timedelta(hours=11, minutes=30),
            service='frontend',
            flag_name='loadGeneratorFloodHomepage',
            anomaly_type='traffic',
            description='100x traffic spike',
            params={'traffic_multiplier': 100}
        ),
    ]
