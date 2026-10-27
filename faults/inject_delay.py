import argparse
import time
import requests
from fault_runner import current_iso, log_fault_event

SERVICE_PORTS = {
    "frontend": 8080,
    "cartservice": 8081,
    "productcatalogservice": 8082,
    "currencyservice": 8083,
    "checkoutservice": 8084,
    "recommendationservice": 8085,
    "paymentservice": 8086,
    "shippingservice": 8087,
    "emailservice": 8088,
    "adservice": 8089,
}


def main():
    parser = argparse.ArgumentParser(description="Inject latency/delay into a service.")
    parser.add_argument("--service", default="frontend", choices=list(SERVICE_PORTS.keys()))
    parser.add_argument("--delay-ms", type=float, default=600.0, help="Added delay in milliseconds")
    parser.add_argument("--duration", type=int, default=30, help="Duration in seconds")
    args = parser.parse_args()

    port = SERVICE_PORTS[args.service]
    url = f"http://localhost:{port}/admin/fault"

    t_start = current_iso()
    print(f"Injecting {args.delay_ms}ms delay on {args.service} for {args.duration}s...")
    try:
        resp = requests.post(url, json={"delay_ms": args.delay_ms}, timeout=5)
        print("Response:", resp.json())
        time.sleep(args.duration)
    finally:
        try:
            requests.post(url, json={"delay_ms": 0.0}, timeout=5)
            print("Reset delay.")
        except Exception:
            pass
        t_end = current_iso()
        log_fault_event(
            timestamp_start=t_start,
            timestamp_end=t_end,
            fault_type="delay",
            target_service=args.service,
            parameters={"delay_ms": args.delay_ms, "duration_s": args.duration},
            description=f"Injected {args.delay_ms}ms delay on {args.service} for {args.duration}s",
        )
        print(f"[OK] Delay fault finished on {args.service}.")


if __name__ == "__main__":
    main()

