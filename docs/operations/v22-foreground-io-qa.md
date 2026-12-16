# V22 — Foreground I/O acceptance protocol

Status: proposed validation, not a production deployment or a completed test. Baseline: V21 / Adaptive I/O Governor v1.0.1 (main 727f8d17c91d). The next operator report indicated Batch Control installed and admission denied in PROTECT mode; no representative workload acceptance has been recorded.

## Scope and safety

Prefer foreground Nextcloud operations over explicitly classified background jobs. Do not set a global VM I/O cap, stop Nextcloud, disable the deletion guard, run an expensive reconciliation query, restart services, trigger a full scan, or perform synthetic storage-write benchmarks. Existing restore and backup safety gates remain in force. Do not run another restore until candidate ownership/share reconciliation and capacity checks pass. No secrets or raw user data in this public repository.

## V22.1 — low-impact checkpoint, guest

Run only on the verified Nextcloud guest as an authorized administrator. Capture the existing timer, service, slice and admission status without modifying configuration. The check may return a nonzero exit code when admission is deferred; do not bypass it. Sample the live workload rather than launching an indexer.

```bash
(
export LC_ALL=C SYSTEMD_PAGER=cat
date -Is
systemctl show multitek-io-governor.timer -p ActiveState -p UnitFileState -p LastTriggerUSec -p NextElapseUSecMonotonic
systemctl show multitek-io-governor.service -p Result -p ExecMainStatus
systemctl show monitoringanggota-index.service -p ActiveState -p SubState -p Slice -p ControlGroup -p MainPID -p Result -p ExecMainStatus
CG=$(systemctl show multitekbatch.slice -p ControlGroup --value)
if [[ "$CG" == /multitekbatch.slice ]]; then
  for F in io.max io.stat io.pressure cgroup.procs; do
    printf '\n--- %s ---\n' "$F"
    cat "/sys/fs/cgroup$CG/$F" 2>/dev/null || true
  done
fi
if command -v multitek-batch >/dev/null; then
  timeout 10 multitek-batch --check
  printf 'BATCH_CHECK_RC=%s\n' "$?"
fi
for N in 1 2 3 4 5; do
  date -Is
  cat /proc/pressure/io
  curl -sS --max-time 5 -o /dev/null -w 'HTTP=%{http_code} TTFB=%{time_starttransfer}s TOTAL=%{time_total}s\n' http://127.0.0.1/status.php
  if [[ "$N" != 5 ]]; then sleep 5; fi
done
systemctl --failed --no-pager
)
```

If the indexer is inactive, its actual workload placement remains unverified; observe its next natural execution. Configuration alone does not prove runtime placement. Do not start it solely to satisfy this gate while pressure is elevated. Review service result and cgroup I/O counters across a natural run.

## V22.2 — host corroboration

On the authorized Proxmox host, not inside the guest, capture synchronized timestamps, PSI, thin pool usage, and device latency. Use existing iostat if available; do not install packages just for this step.

```bash
date -Is
cat /proc/pressure/io
lvs -o lv_name,lv_size,data_percent,metadata_percent
if command -v iostat >/dev/null; then iostat -xz -y 3 4; fi
cat /proc/pressure/io
```

Interpret guest and host signals together. An idle guest or fast status.php does not exclude host contention. Internal starting targets: PSI full avg60 below 5% on both scopes for optional tests; thin-pool data below 80% preferred; investigate capacity trend and headroom at or above 80%, escalate at 90%. No capacity benchmark has established safe sustained throughput.

## V22.3 — functional foreground acceptance

When host and guest are stable and no high-risk restore/backup conflicts exist, use an authorized noncritical test account and separate disposable test documents. Keep the deletion guard enabled; no test requires deleting files. Measure elapsed time and success/failure for each operation, using the normal production access path. Do not post URLs, account identifiers, filenames, or credentials.

| Operation | Evidence |
|---|---|
| File listing | Time to usable listing; no HTTP error |
| Photo preview | Time until image renders |
| PDF | Time until first page renders and later page navigation succeeds |
| Download | Size, elapsed time, throughput, SHA-256 matches source where available |
| Upload | One small noncritical file (e.g. 1–5 MiB), elapsed time, verify content on download |
| Office editing | Test document opens, change saves, reopen confirms persistence |
| Normal sync | Observe authorized existing client, no artificial mass sync |

Do not generate extra load while governor is PROTECT/CRITICAL, PSI is rising, pool headroom is insufficient, or users experience disruption. Stop optional tests if errors, timeouts, or sustained rising stalls occur. Existing foreground work should not be forcibly terminated. Compare with operator-agreed latency targets and repeat under comparable load only when safe. Observe 15–30 minutes of representative production workload; do not claim stability based on the short checkpoint.

## Gates and follow-up

- A: governor timer active and service successful; effective kernel limits match current policy; batch check respects admission policy.
- B: actual natural indexer membership and accounting verified; host contention/capacity sampled.
- C: all foreground functional tests pass with measured times; sustained PSI and service health acceptable during representative workload.
- D: safe nonproduction protective transition and stale-state tests, then planned reboot/rollback verification after backup and recovery readiness.
- G5 remains PARTIAL until evidence is recorded. G6/G7 remain OPEN. No extra recovery performed by this protocol.

If A fails, inspect the installed governor and batch wrapper before editing anything. If B/C fails while background limits are active, distinguish shared physical disk contention, foreground WebDAV, database, preview and Office backend delays. Avoid blind PHP/MySQL tuning or global disk caps. Any future configuration change needs preflight, backup, a single controlled change, verification and rollback.

## V22.1 result — 2026-12-16 20:33 WIB

Operator output: governor timer enabled/active, recent service result success (exit 0). Batch admission reported CRITICAL and deferred with exit 75; kernel limit 8 MiB/s read, 4 MiB/s write, 10 read IOPS and 6 write IOPS on the observed device. Five local status checks returned HTTP 200, TTFB 27.627–45.147 ms (mean 32.362 ms). Guest full PSI avg10 fell 47.09% to 9.35%, avg60 fell 50.08% to 36.76% over 21 seconds. Cumulative full stall increased 674,118 microseconds during that interval; rolling averages lag recovery. Slice PSI avg60 72.79%. The legacy Monitoring Anggota indexer is configured in the background slice but failed with timeout and main status 15; no live process at inspection. One failed unit. Direct slice process list does not include child cgroups; layered block-device counters must not be added. No proof of causality or live workload membership. Separate security collector is not implicated by this result.

Gate A partial (observed protective admission and kernel limits, full transitions untested); B blocked by indexer timeout and missing host evidence; C/D pending. G5 remains PARTIAL. Next: inspect actual indexer timer/retry and timeout metadata, journal around failure and process I/O interval, then corroborate host PSI/physical latency/thin pool. Do not force a retry, reset the failure, enlarge timeout, stop security collection, or run additional restore. No production changes were performed by this documentation update.

## V22.2 — 2026-12-16 20:34–20:35 WIB

Guest legacy indexer oneshot, TimeoutStartSec=180s, Restart=no, timer OnUnitInactiveSec=5min. Prior runs 7s/43 records, 5s/46, 5s/45; subsequent run 167s/75; next run terminated after 180s. Governor critical during last run; guest final PSI full avg10 8.93%, avg60 16.51%, batch exit 75, local HTTP 200/33.097ms. PHP-FPM read peak interval 17,494 KiB/s after indexer stopped; PostgreSQL and journal D-state observed. Host final PSI full avg10 1.14%, avg60 2.97%; physical write await peaked at 42.69ms in sampled intervals, thin pool 78.72% data/2.96% metadata. Host available RAM 1.2GiB; swap allocated does not establish active swapping. Samples not fully concurrent. Indexer timeout and restrictive limits are correlated, not proven sole cause. Separate security collector is out of scope.

V23 candidate: apply a persistent admission condition only to the legacy indexer; retain original ExecStart, user, schedule and timeout. Require live guest PSI below initial 5% thresholds and successful existing batch admission; defer on protection/lock refusal without executing indexer, report unexpected check errors distinctly. Validate original service execution identity and existing hooks, protect root-owned configuration, back up, verify effective unit, resume timer and observe natural trigger. Admission is a start gate, not a lock across the whole job or an in-flight cancellation mechanism. Record defer age/backlog, normal successful run and host/foreground measurements before acceptance. No V23 deployment verified. No changes to guard, security collection, database or Nextcloud services. G5 PARTIAL; G6/G7 OPEN.

## V23 deployment attempt — aborted safely; V23.1 follow-up

Operator output confirms preflight and configuration backup completed, then deployment aborted at the active-indexer safety check after pausing its timer. Rollback handler was invoked. No admission executable or drop-in creation was reached. Timer restoration is not independently verified by the output. The timer stop does not terminate a service already started by it.

V23.1 proposed procedure: verify existing timer and absence of target files/hooks, pause only the legacy indexer timer, allow its existing service to drain within a bounded observation window (up to 300s, consistent with the observed 180s start and 90s stop timeouts plus margin), abort and restore the timer if still busy. Never force-stop the indexer, security collector or Nextcloud. Once inactive/failed, install the same fail-closed admission condition, validate PSI parsing, effective service configuration, and timer restoration. Preserve previous failure evidence; do not start the indexer manually. Natural skipped/successful trigger and subsequent timer rearming remain mandatory QA. A condition is not an execution-long lock. V23 remains not deployed until operator output proves otherwise; G5 PARTIAL, G6/G7 OPEN.
