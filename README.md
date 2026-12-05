# NovaMart — Live Online Shop Microservices

NovaMart is a simple online shop built for this project, similar in shape to Online Boutique using our own FastAPI services (not Google's deployment). It runs on Docker and Docker Compose only (no Kubernetes).

## Services

| Service | Port | Role | Calls |
|---|---|---|---|
| `frontend` | `8080` | Storefront Web UI | `productcatalogservice`, `currencyservice`, `cartservice`, `recommendationservice`, `shippingservice`, `checkoutservice`, `adservice` |
| `cartservice` | `8081` | Cart state & items | `redis-cart` |
| `productcatalogservice` | `8082` | Product catalog & search | — |
| `currencyservice` | `8083` | Currency conversion | — |
| `checkoutservice` | `8084` | Order checkout orchestration | `cartservice`, `productcatalogservice`, `shippingservice`, `currencyservice`, `paymentservice`, `emailservice` |
| `recommendationservice` | `8085` | Product recommendations | `productcatalogservice` |
| `paymentservice` | `8086` | Mock payment gateway | — |
| `shippingservice` | `8087` | Shipping quote & dispatch | — |
| `emailservice` | `8088` | Mock order confirmation | — |
| `adservice` | `8089` | Promotional ads | — |
| `redis-cart` | `6379` | In-memory cart cache | — |
| `loadgenerator` | `8090` | Locust traffic generator | `frontend` |

## Monitoring Stack

- **Storefront:** `http://localhost:8080`
- **Locust Load UI:** `http://localhost:8090`
- **Prometheus:** `http://localhost:9090` (targets at `http://localhost:9090/targets`)
- **cAdvisor:** `http://localhost:8091`
- **Node Exporter:** `http://localhost:9100`

## Quick Start

```powershell
cd D:\MajorProject\shop-app
docker compose up -d
docker compose ps
```

1. Open `http://localhost:9090/targets` to confirm all scrape targets are `UP`.
2. Open `http://localhost:8080` for the storefront.
3. Open `http://localhost:8090` to change Locust user count and spawn rate.

## Metrics & Key PromQL Features

Each service exposes `GET /metrics` and `GET /health` via `shared/service_template.py`. Key PromQL features queried by the monitor:
- `rate(process_cpu_seconds_total[1m])` and `process_resident_memory_bytes` (per-service CPU and memory)
- `histogram_quantile(0.95, sum by (le, service) (rate(http_request_duration_seconds_bucket{service="SERVICE"}[1m])))` (p95 latency)
- `rate(http_requests_total{service="SERVICE",status_code=~"5.."}[1m]) / rate(http_requests_total{service="SERVICE"}[1m])` (error rate)

## Fault Scripts (`faults/`)

All scripts log start/end metadata to [fault_log.jsonl](file:///D:/MajorProject/shop-app/faults/fault_log.jsonl) (`timestamp_start`, `timestamp_end`, `fault_type`, `target_service`, `parameters`, `description`).

| Fault Script | Type | Method | Status |
|---|---|---|---|
| `inject_cpu.py` | `cpu` | `/admin/fault` CPU burn | Works |
| `inject_memory.py` | `memory` | `/admin/fault` memory leak | Works |
| `inject_delay.py` | `delay` | `/admin/fault` artificial delay | Works |
| `inject_packet_loss.py` | `packet_loss` | `tc netem` loss | Partly (not visible in Docker Desktop metrics) |
| `inject_disk.py` | `disk` | `dd` disk I/O stress | Partly (not visible in Docker Desktop metrics) |
| `inject_socket.py` | `socket` | FD/socket exhaustion | Partly (not visible in Docker Desktop metrics) |
| `inject_kill.py` | `kill` | `docker kill` container | Works (extra) |
| `inject_traffic_spike.py` | `traffic_spike` | Locust `/swarm` spike | Works (extra) |

Force an HTTP error rate directly via `/admin/fault`:
```powershell
Invoke-RestMethod -Method Post -Uri http://localhost:8084/admin/fault -ContentType "application/json" -Body '{"error_rate": 0.2}'
```

## Known Limitations & Resources

- **cAdvisor labels:** On Docker Desktop, cAdvisor omits container name labels (`container_label_com_docker_compose_service`), so per-service CPU and memory come from Prometheus process metrics (`process_cpu_seconds_total`, `process_resident_memory_bytes`).
- **Resources & Deployment:** Allocate ~4 GB RAM to Docker Desktop for all 15 containers (total service memory limits ~1.5 GB plus Prometheus/cAdvisor/Locust). Docker and Docker Compose only (no Kubernetes).
- **Contract:** See [integration_contract.md](file:///D:/MajorProject/shop-app/docs/integration_contract.md).
