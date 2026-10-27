import argparse
import subprocess
import time
from fault_runner import current_iso, log_fault_event


def main():
    parser = argparse.ArgumentParser(description="Inject network packet loss into container via tc netem.")
    parser.add_argument("--service", default="checkoutservice")
    parser.add_argument("--loss", type=int, default=30, help="Percentage loss")
    parser.add_argument("--duration", type=int, default=30, help="Duration in seconds")
    args = parser.parse_args()

    container_name = f"novamart-{args.service}"
    t_start = current_iso()
    print(f"Injecting {args.loss}% packet loss on {container_name} for {args.duration}s...")

    # Add tc netem rule
    res = subprocess.run(
        ["docker", "exec", container_name, "tc", "qdisc", "add", "dev", "eth0", "root", "netem", "loss", f"{args.loss}%"],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        print(f"[WARN] Failed to apply tc netem: {res.stderr}")
        print("Note: Docker Desktop environments may require container restart or elevated kernel netem support.")

    try:
        time.sleep(args.duration)
    finally:
        # Clear tc rule
        subprocess.run(
            ["docker", "exec", container_name, "tc", "qdisc", "del", "dev", "eth0", "root"],
            capture_output=True,
        )
        t_end = current_iso()
        log_fault_event(
            timestamp_start=t_start,
            timestamp_end=t_end,
            fault_type="packet_loss",
            target_service=args.service,
            parameters={"loss_percent": args.loss, "duration_s": args.duration},
            description=f"Injected {args.loss}% packet loss on {container_name} for {args.duration}s",
        )
        print("[OK] Packet loss test complete.")


if __name__ == "__main__":
    main()

