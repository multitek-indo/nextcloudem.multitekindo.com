"""Bounded passive snapshot for the Office runbook. No network or control actions."""
import argparse
import datetime as dt
import json
import math
from pathlib import Path
import time


WIB = dt.timezone(dt.timedelta(hours=7))
STEP = 5
BATCH = "/sys/fs/cgroup/multitekbatch.slice/io.stat"


def read(path):
    try:
        return Path(path).read_text(encoding="ascii")
    except (OSError, UnicodeError):
        return ""


def pressure(text):
    for line in text.splitlines():
        if line.split()[:1] != ["full"]:
            continue
        try:
            fields = dict(x.split("=") for x in line.split()[1:])
            a, b = float(fields["avg10"]), float(fields["avg60"])
            total = int(fields["total"])
            if 0 <= a <= 100 and 0 <= b <= 100 and total >= 0:
                return a, b, total
        except (KeyError, ValueError):
            return None


def disk(text, name):
    for line in text.splitlines():
        row = line.split()
        if len(row) < 14 or row[2] != name:
            continue
        try:
            # Linux diskstats fields 1, 4, 5, 8, 9, 11 after major/minor/name.
            values = tuple(int(row[i]) for i in (3, 6, 7, 10, 11, 13))
            if min(values) >= 0:
                return (int(row[0]), int(row[1])), values
        except ValueError:
            return None


def batch(text, device):
    for line in text.splitlines():
        row = line.split()
        if row[:1] != ["%d:%d" % device]:
            continue
        try:
            fields = dict(x.split("=") for x in row[1:])
            values = tuple(int(fields[k]) for k in ("rios", "wios"))
            if min(values) >= 0:
                return values
        except (KeyError, ValueError):
            return None


def governor():
    path = Path("/run/multitek-io-governor.json")
    try:
        before = path.stat()
        data = json.loads(read(path))
        after = path.stat()
        age = time.time() - after.st_mtime
        if (before.st_ino, before.st_mtime_ns) != (after.st_ino, after.st_mtime_ns):
            return None
        if not isinstance(data, dict) or not 0 <= age <= 90:
            return None
        if data.get("mode") not in ("NORMAL", "PROTECT", "CRITICAL"):
            return None
        if data.get("version") not in ("1.0.1", "1.0.2"):
            return None
        return dict(version=data["version"], mode=data["mode"], age_s=round(age, 1))
    except (OSError, ValueError, RecursionError):
        return None


def capture(role, name):
    dev = disk(read("/proc/diskstats"), name)
    psi = pressure(read("/proc/pressure/io"))
    sample = dict(at=dt.datetime.now(WIB).isoformat(timespec="milliseconds"),
                  tick=time.monotonic(), psi=psi, dev=dev)
    if role == "guest":
        sample["batch"] = batch(read(BATCH), dev[0]) if dev else None
        sample["governor"] = governor()
    return sample


def disk_delta(old, new, seconds):
    if not old or not new or old[0] != new[0]:
        return None
    r, rt, w, wt, _, qt = (b - a for a, b in zip(old[1], new[1]))
    # In-flight (field 9) is a gauge, not a monotonic counter.
    if min(r, rt, w, wt, qt) < 0:
        return None
    return dict(read_iops=round(r / seconds, 2), write_iops=round(w / seconds, 2),
                r_await_ms=round(rt / r, 2) if r else None,
                w_await_ms=round(wt / w, 2) if w else None,
                queue=round(qt / (1000 * seconds), 3), inflight=new[1][4])


def interval(role, old, new):
    seconds = new["tick"] - old["tick"]
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError("invalid monotonic interval")
    dev = disk_delta(old["dev"], new["dev"], seconds)
    missing = [] if dev else ["disk"]
    out = dict(role=role, start=old["at"], end=new["at"],
               seconds=round(seconds, 3), disk=dev, full_pct=None)
    if old["psi"] and new["psi"]:
        a, b, total = new["psi"]
        us = total - old["psi"][2]
        if 0 <= us <= seconds * 1_000_000:
            out["full_pct"] = dict(avg10=a, avg60=b, interval=round(us / (seconds * 10000), 2))
    if out["full_pct"] is None:
        missing.append("psi")
    if role == "guest":
        out.update(governor=new["governor"], batch_ops=None)
        if not new["governor"]:
            missing.append("governor")
        if dev and old["batch"] and new["batch"]:
            r, w = (b - a for a, b in zip(old["batch"], new["batch"]))
            if min(r, w) >= 0:
                out["batch_ops"] = dict(read=r, write=w)
        if out["batch_ops"] is None:
            missing.append("batch")
    out["missing"] = missing
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=("host", "guest"))
    parser.add_argument("device", help="KNAME from lsblk on this node, without /dev/")
    parser.add_argument("--samples", type=int, choices=range(1, 13), default=6)
    args = parser.parse_args()
    prev = capture(args.role, args.device)
    if not prev["dev"]:
        parser.error("device missing in /proc/diskstats, check lsblk KNAME")
    partial = False
    for _ in range(args.samples):
        time.sleep(STEP)
        current = capture(args.role, args.device)
        row = interval(args.role, prev, current)
        partial |= bool(row["missing"])
        print(json.dumps(row, allow_nan=False), flush=True)
        prev = current
    # Exit status covers evidence completeness only. Never use for admission.
    return 1 if partial else 0


if __name__ == "__main__":
    raise SystemExit(main())
