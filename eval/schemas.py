#!/usr/bin/env python3
"""SS4O index mappings matching Data Prepper output"""

LOGS_INDEX_MAPPING = {
    "settings": {"number_of_shards": 1, "number_of_replicas": 0},
    "mappings": {
        "properties": {
            "body": {"type": "text"},
            "droppedAttributesCount": {"type": "long"},
            "flags": {"type": "long"},
            "instrumentationScope": {
                "properties": {"name": {"type": "keyword"}}
            },
            "log": {
                "properties": {
                    "attributes": {
                        "properties": {
                            "level": {"type": "keyword"},
                            "serviceName": {"type": "keyword"},
                            "severity": {"type": "keyword"},
                            "otelServiceName": {"type": "keyword"},
                            "otelSpanID": {"type": "keyword"},
                            "otelTraceID": {"type": "keyword"},
                            "err": {"type": "text", "fields": {"keyword": {"type": "keyword", "ignore_above": 256}}}
                        }
                    }
                }
            },
            "observedTime": {"type": "date"},
            "resource": {
                "properties": {
                    "attributes": {
                        "properties": {
                            "container@id": {"type": "keyword"},
                            "host@name": {"type": "keyword"},
                            "service@name": {"type": "keyword"},
                            "telemetry@sdk@language": {"type": "keyword"}
                        }
                    }
                }
            },
            "serviceName": {"type": "keyword"},
            "severityNumber": {"type": "long"},
            "severityText": {"type": "keyword"},
            "spanId": {"type": "keyword"},
            "time": {"type": "date", "format": "strict_date_optional_time||epoch_millis"},
            "traceId": {"type": "keyword"}
        }
    }
}

METRICS_INDEX_MAPPING = {
    "settings": {"number_of_shards": 1, "number_of_replicas": 0},
    "mappings": {
        "properties": {
            "@timestamp": {"type": "date"},
            "name": {"type": "keyword", "ignore_above": 256},
            "kind": {"type": "keyword", "ignore_above": 128},
            "unit": {"type": "keyword", "ignore_above": 128},
            "description": {"type": "text", "fields": {"keyword": {"type": "keyword", "ignore_above": 256}}},
            "value": {"type": "float"},
            "count": {"type": "long"},
            "sum": {"type": "float"},
            "min": {"type": "float"},
            "max": {"type": "float"},
            "serviceName": {"type": "keyword"},
            "startTime": {"type": "date"},
            "time": {"type": "date"},
            "instrumentationScope": {
                "properties": {
                    "name": {"type": "keyword", "ignore_above": 256},
                    "version": {"type": "keyword", "ignore_above": 256}
                }
            },
            "attributes": {
                "properties": {
                    "metric": {
                        "properties": {
                            "attributes": {
                                "properties": {
                                    "state": {"type": "text", "fields": {"keyword": {"type": "keyword", "ignore_above": 256}}},
                                    "cpu": {"type": "text", "fields": {"keyword": {"type": "keyword", "ignore_above": 256}}},
                                    "http@method": {"type": "text", "fields": {"keyword": {"type": "keyword", "ignore_above": 256}}},
                                    "http@status_code": {"type": "long"},
                                    "http@route": {"type": "text", "fields": {"keyword": {"type": "keyword", "ignore_above": 256}}},
                                    "rpc@method": {"type": "text", "fields": {"keyword": {"type": "keyword", "ignore_above": 256}}},
                                    "rpc@service": {"type": "text", "fields": {"keyword": {"type": "keyword", "ignore_above": 256}}}
                                }
                            }
                        }
                    },
                    "resource": {
                        "properties": {
                            "attributes": {
                                "properties": {
                                    "service@name": {"type": "text", "fields": {"keyword": {"type": "keyword", "ignore_above": 256}}},
                                    "host@name": {"type": "text", "fields": {"keyword": {"type": "keyword", "ignore_above": 256}}},
                                    "container@id": {"type": "text", "fields": {"keyword": {"type": "keyword", "ignore_above": 256}}}
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
