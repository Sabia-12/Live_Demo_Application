import argparse
import socket
import time
from fault_runner import current_iso, log_fault_event


def main():
    parser = argparse.ArgumentParser(description="Inject socket connection stress into service.")
    parser.add_argument("--service", default="frontend")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--conns", type=int, default=120, help="Number of concurrent connections to hold")
    parser.add_argument("--duration", type=int, default=20, help="Hold duration in seconds")
    args = parser.parse_args()

    t_start = current_iso()
    print(f"Opening {args.conns} idle TCP connections to localhost:{args.port} for {args.duration}s...")
    sockets = []
    try:
        for _ in range(args.conns):
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.connect(("localhost", args.port))
                sockets.append(s)
            except Exception as e:
                print(f"Connection limit reached or refused: {e}")
                break
        print(f"Holding {len(sockets)} open sockets...")
        time.sleep(args.duration)
    finally:
        for s in sockets:
            try:
                s.close()
            except Exception:
                pass
        t_end = current_iso()
        log_fault_event(
            timestamp_start=t_start,
            timestamp_end=t_end,
            fault_type="socket",
            target_service=args.service,
            parameters={"connections": len(sockets), "duration_s": args.duration},
            description=f"Socket connection exhaustion ({len(sockets)} connections for {args.duration}s)",
        )
        print("[OK] Socket fault finished.")


if __name__ == "__main__":
    main()

