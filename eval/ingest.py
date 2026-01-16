#!/usr/bin/env python3
"""
Generate and ingest OTel evaluation data into OpenSearch.

Usage:
    python ingest.py --host localhost --port 9200
    python ingest.py --host localhost --port 9200 --dry-run
"""

import argparse
import json
from datetime import datetime
from opensearchpy import OpenSearch, helpers

from config import LOGS_INDEX, METRICS_INDEX, START_TIME, END_TIME, get_anomaly_windows
from schemas import LOGS_INDEX_MAPPING, METRICS_INDEX_MAPPING
from generate_logs import generate_logs
from generate_metrics import generate_metrics


def create_client(host: str, port: int, user: str = None, pwd: str = None) -> OpenSearch:
    auth = (user, pwd) if user and pwd else None
    return OpenSearch(
        hosts=[{'host': host, 'port': port}],
        http_auth=auth,
        use_ssl=False,
        verify_certs=False
    )


def create_indices(client: OpenSearch):
    for idx, mapping in [(LOGS_INDEX, LOGS_INDEX_MAPPING), (METRICS_INDEX, METRICS_INDEX_MAPPING)]:
        if client.indices.exists(idx):
            print(f"Deleting: {idx}")
            client.indices.delete(idx)
        client.indices.create(idx, body=mapping)
        print(f"Created: {idx}")


def ingest(client: OpenSearch, index: str, generator, name: str):
    print(f"\n=== Ingesting {name} ===")
    total = 0
    for batch in generator:
        actions = [{"_index": index, "_source": doc} for doc in batch]
        success, _ = helpers.bulk(client, actions, raise_on_error=False)
        total += success
        print(f"  {total:,} {name}...", end='\r')
    print(f"\n  Total: {total:,}")
    return total


def save_ground_truth():
    windows = get_anomaly_windows()
    gt = {
        'generated_at': datetime.utcnow().isoformat() + 'Z',
        'time_range': {'start': START_TIME.isoformat() + 'Z', 'end': END_TIME.isoformat() + 'Z'},
        'indices': {'logs': LOGS_INDEX, 'metrics': METRICS_INDEX},
        'anomaly_windows': [
            {
                'start': w.start.isoformat() + 'Z',
                'end': w.end.isoformat() + 'Z',
                'service': w.service,
                'flag_name': w.flag_name,
                'anomaly_type': w.anomaly_type,
                'description': w.description
            }
            for w in windows
        ]
    }
    with open('ground_truth.json', 'w') as f:
        json.dump(gt, f, indent=2)
    print(f"\nGround truth saved: ground_truth.json")
    print(f"Anomaly windows: {len(windows)}")
    for w in windows:
        print(f"  - {w.flag_name}: {w.service} ({w.anomaly_type})")
    return gt


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--host', default='localhost')
    parser.add_argument('--port', type=int, default=9200)
    parser.add_argument('--user', default=None)
    parser.add_argument('--password', default=None)
    parser.add_argument('--batch-size', type=int, default=5000)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()

    print("=" * 50)
    print("OTel Eval Data Generator")
    print("=" * 50)
    print(f"Range: {START_TIME} to {END_TIME}")
    print(f"Target: {args.host}:{args.port}")

    gt = save_ground_truth()

    if args.dry_run:
        print("\nDry run - no data ingested")
        return

    client = create_client(args.host, args.port, args.user, args.password)
    create_indices(client)

    logs = ingest(client, LOGS_INDEX, generate_logs(args.batch_size), "logs")
    metrics = ingest(client, METRICS_INDEX, generate_metrics(args.batch_size), "metrics")

    print("\n" + "=" * 50)
    print("COMPLETE")
    print("=" * 50)
    print(f"Logs:    {logs:,}")
    print(f"Metrics: {metrics:,}")
    print(f"Windows: {len(gt['anomaly_windows'])}")
    print(f"\nIndices: {LOGS_INDEX}, {METRICS_INDEX}")
    print("\nNext: Run CreateAnomalyDetectorToolEnhanced on these indices")


if __name__ == "__main__":
    main()
