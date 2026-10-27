import argparse
import subprocess
import time
from fault_runner import current_iso, log_fault_event


def main():
    parser = argparse.ArgumentParser(description="Inject Disk IO stress.")
    parser.add_argument("--service", default="frontend")
    parser.add_argument("--size-mb", type=int, default=150)
    parser.add_argument("--duration", type=int, default=20)
    args = parser.parse_args()

    container_name = f"novamart-{args.service}"
    t_start = current_iso()
    print(f"Injecting disk write pressure on {container_name} ({args.size_mb} MB)...")

    # Run dd write in container
    res = subprocess.run(
        ["docker", "exec", container_name, "dd", "if=/dev/zero", "of=/tmp/disk_fill.tmp", "bs=1M", f"count={args.size_mb}"],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        print(f"[WARN] Disk write returned non-zero: {res.stderr}")

    try:
        time.sleep(args.duration)
    finally:
        # Cleanup file
        subprocess.run(["docker", "exec", container_name, "rm", "-f", "/tmp/disk_fill.tmp"], capture_output=True)
        t_end = current_iso()
        log_fault_event(
            timestamp_start=t_start,
            timestamp_end=t_end,
            fault_type="disk",
            target_service=args.service,
            parameters={"size_mb": args.size_mb, "duration_s": args.duration},
            description=f"Disk I/O stress on {container_name} writing {args.size_mb} MB",
        )
        print("[OK] Disk stress test finished.")


if __name__ == "__main__":
    main()

