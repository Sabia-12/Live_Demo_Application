# Integration Contract: NovaMart Microservices & Telemetry Platform

This document specifies the integration contract for the **NovaMart** microservice shopping application and its telemetry exposition. It defines scrape targets, label taxonomies, feature parity against Phase 1 (RCAEval RE2 benchmark), the fault logging contract, and network connectivity.

---

## 1. Monitoring Endpoints & Architecture

| Component | In-Docker Network URI | Host External URI | Purpose |
| :--- | :--- | :--- | :--- |
| **Prometheus Server** | `http://prometheus:9090` | `http://localhost:9090` | Metric TSDB and PromQL Engine |
| **cAdvisor** | `http://cadvisor:8080` | `http://localhost:8091` | Container resource telemetry |
| **Node Exporter** | `http://node-exporter:9100` | `http://localhost:9100` | Host hardware & OS metrics |
| **Locust Load Gen** | `http://loadgenerator:8090` | `http://localhost:8090` | Traffic generator web UI |

### Reaching Prometheus from Different Environments
- **From Host Machine (CLI, Python scripts, or Jupyter notebooks):**
  Connect to `http://localhost:9090`.
- **From Other Docker Containers (Collectors/Detectors on shared network):**
  Connect to `http://prometheus:9090` (or `http://host.docker.internal:9090` if on default bridge).

---

## 2. Microservice Scrape Targets & Ports

All application services export standard Prometheus metrics at `GET /metrics` and health checks at `GET /health`.

| Service | Port | Metric Endpoint | Role |
| :--- | :--- | :--- | :--- |
| `frontend` | 8080 | `http://frontend:8080/metrics` | Storefront Web UI |
| `cartservice` | 8081 | `http://cartservice:8081/metrics` | Cart CRUD & Cache Interface |
| `productcatalogservice` | 8082 | `http://productcatalogservice:8082/metrics` | Product Catalog Provider |
| `currencyservice` | 8083 | `http://currencyservice:8083/metrics` | Exchange Rate & Conversion |
| `checkoutservice` | 8084 | `http://checkoutservice:8084/metrics` | Order Coordinator |
| `recommendationservice` | 8085 | `http://recommendationservice:8085/metrics` | Product Recommendations |
| `paymentservice` | 8086 | `http://paymentservice:8086/metrics` | Payment Gateway Mock |
| `shippingservice` | 8087 | `http://shippingservice:8087/metrics` | Shipping Rates & Tracking |
| `emailservice` | 8088 | `http://emailservice:8088/metrics` | Order Confirmation Mock |
| `adservice` | 8089 | `http://adservice:8089/metrics` | Promotional Ads Provider |
| `redis-cart` | 6379 | Internal TCP | In-memory key-value store |

---

## 3. Application Telemetry Metrics & Label Schema

Every Python service is instrumented via `shared/service_template.py`:

### `http_request_duration_seconds` (Histogram)
Latency observations broken down by buckets:
- **Buckets:** `[0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0]`
- **Labels:**
  - `service`: Name of the service (e.g., `checkoutservice`)
  - `method`: HTTP Verb (`GET`, `POST`, `DELETE`, etc.)
  - `endpoint`: Normalized URL path (e.g., `/products/{id}`, `/cart/items`)
  - `status_code`: HTTP response status (`200`, `400`, `500`)

### `http_requests_total` (Counter)
Cumulative count of HTTP requests processed:
- **Labels:** `service`, `method`, `endpoint`, `status_code`

### `http_requests_in_flight` (Gauge)
Number of concurrent HTTP requests currently executing:
- **Labels:** `service`

---

## 4. Phase 1 Feature Reproduction Matrix

Status of the 15 features engineered in Phase 1 / RCAEval RE2 dataset analysis:

| # | Feature Name | Source Metric | Reproduction Status | PromQL Expression |
| :--- | :--- | :--- | :--- | :--- |
| 1 | `cpu_usage_rate` | `container_cpu_usage_seconds_total` | **Reproduced Exactly** | `rate(container_cpu_usage_seconds_total{name=~".*SERVICE.*"}[1m])` |
| 2 | `memory_usage_bytes` | `container_memory_working_set_bytes` | **Reproduced Exactly** | `container_memory_working_set_bytes{name=~".*SERVICE.*"}` |
| 3 | `memory_usage_percent` | `container_memory_working_set_bytes` / limit | **Reproduced Exactly** | `container_memory_working_set_bytes{name=~".*SERVICE.*"} / container_spec_memory_limit_bytes{name=~".*SERVICE.*"} * 100` |
| 4 | `network_receive_rate` | `container_network_receive_bytes_total` | **Reproduced Exactly** | `rate(container_network_receive_bytes_total{name=~".*SERVICE.*"}[1m])` |
| 5 | `network_transmit_rate` | `container_network_transmit_bytes_total` | **Reproduced Exactly** | `rate(container_network_transmit_bytes_total{name=~".*SERVICE.*"}[1m])` |
| 6 | `request_rate` | `http_requests_total` | **Reproduced Exactly** | `rate(http_requests_total{service="SERVICE"}[1m])` |
| 7 | `error_rate` | `http_requests_total` | **Reproduced Exactly** | `rate(http_requests_total{service="SERVICE",status_code=~"5.."}[1m]) / rate(http_requests_total{service="SERVICE"}[1m])` |
| 8 | `p50_latency` | `http_request_duration_seconds` | **Reproduced Exactly** | `histogram_quantile(0.5, rate(http_request_duration_seconds_bucket{service="SERVICE"}[1m]))` |
| 9 | `p95_latency` | `http_request_duration_seconds` | **Reproduced Exactly** | `histogram_quantile(0.95, rate(http_request_duration_seconds_bucket{service="SERVICE"}[1m]))` |
| 10 | `p99_latency` | `http_request_duration_seconds` | **Reproduced Exactly** | `histogram_quantile(0.99, rate(http_request_duration_seconds_bucket{service="SERVICE"}[1m]))` |
| 11 | `request_in_flight` | `http_requests_in_flight` | **Reproduced Exactly** | `http_requests_in_flight{service="SERVICE"}` |
| 12 | `fs_usage_bytes` | `container_fs_usage_bytes` | **Reproduced Exactly** | `container_fs_usage_bytes{name=~".*SERVICE.*"}` |
| 13 | `fs_read_rate` | `container_fs_reads_total` | **Reproduced Exactly** | `rate(container_fs_reads_total{name=~".*SERVICE.*"}[1m])` |
| 14 | `fs_write_rate` | `container_fs_writes_total` | **Reproduced Exactly** | `rate(container_fs_writes_total{name=~".*SERVICE.*"}[1m])` |
| 15 | `cpu_throttle_rate` | `container_cpu_cfs_throttled_seconds_total` | **Reproduced Exactly** | `rate(container_cpu_cfs_throttled_seconds_total{name=~".*SERVICE.*"}[1m])` |

---

## 5. Fault Injection Contract

Faults are initiated through individual scripts located in `faults/` targeting `/admin/fault` endpoints or container management APIs.

### Fault Log Schema (`shop-app/faults/fault_log.jsonl`)
Every fault execution appends a JSON line with the following structure:

```json
{
  "timestamp_start": "2026-10-27T19:30:00+00:00",
  "timestamp_end": "2026-10-27T19:35:00+00:00",
  "fault_type": "cpu",
  "target_service": "checkoutservice",
  "parameters": {
    "duration_s": 30
  },
  "description": "CPU burn stress on checkoutservice for 30s"
}
```

### Docker Desktop Feasibility Notes
- **CPU / Memory / Delay / Kill / Traffic Spike:** Fully supported and validated.
- **Packet Loss (`inject_packet_loss.py`):** Uses `tc qdisc` with container privilege `NET_ADMIN`. Works in standard Linux container engines.
- **Disk I/O (`inject_disk.py`):** Exercises rootfs writes via `dd`. Note that cAdvisor filesystem metrics depend on the WSL2/Docker storage driver configuration.
- **Socket Exhaustion (`inject_socket.py`):** Opens active TCP handles to saturate socket descriptors.
