# Adaptive I/O Governor v1.0.1 — deployment checkpoint

Date: 2026-12-16. Status: installed and configuration QA passed; workload efficacy remains unverified.

## Objective
Protect interactive production by throttling explicitly assigned background work rather than setting a global VM disk cap. PSI is a feedback signal, not a guaranteed hardware limit.

## Evidence
- Host cgroup v2 and I/O controller available. Rotational shared storage with mq-deadline; host thin pool 78.72% data and 2.96% metadata used at preflight.
- Host PSI full avg60 1.92% at preflight. Samples of physical disk write latency included 37.33 ms at 156 write IOPS. These samples are not a sustained maximum or controlled capacity benchmark.
- Initial V1.0 preflight stopped without completing installation. V1.0.1 raw lsblk dependency mapping passed. Guest root LVM maps to the virtual disk.
- Dedicated background slice installed; aggregate read/write limits confirmed by kernel io.max. A transient scope membership test passed. Legacy monitoring indexer has new slice assignment for subsequent starts.
- Governor timer enabled and active, state advanced on a subsequent tick. Installation state NORMAL, PSI full avg60 2.16%; later measurement 2.33%. Kernel limits remained consistent with NORMAL.
- Local HTTP health check 200 in 25.265 ms; zero failed systemd units at installation. No Nextcloud restart.
- CPUAccounting deprecation warning was nonfatal.
- Local rollback script created. Rollback has not been exercised on production.
- No global cap on the production VM, no change to host VM disk configuration, database, security collector or deletion guard in this installation.

## Policy
The deployed controller samples guest PSI approximately every 30 seconds. Background limits become more restrictive when PSI reaches the protection and critical thresholds; recovery requires ten consecutive low-pressure samples. Existing production processes outside the background slice remain outside its limits. The controller does not guarantee a maximum PSI or reserve physical disk throughput; indirect database activity, other VMs, and storage-layer behavior remain outside the direct control scope.

## Outstanding validation
1. Verify actual indexer process membership and I/O accounting on its next natural run; configuration and a test scope are not proof of a completed real workload.
2. Validate protective transitions using a nonproduction test, and assess a representative workload with latency and throughput measurements.
3. Establish independent host monitoring and batch admission coordination. Do not throttle other production VMs without workload classification.
4. Validate stale-state handling, rollback and reboot persistence. Monitor thin-pool capacity and backup readiness.
5. Recovery remains incomplete: first account restore 296/296 verified, 1,643 root trashbin entries remain in another account; 17 name/timestamp matches are not proof of duplicates, and three account trashbin directories were unavailable. No further restore was executed in V20.3. Preserve evidence and reconcile before starting a bounded batch.

References: Linux cgroup v2 documentation (https://docs.kernel.org/admin-guide/cgroup-v2.html) and systemd.resource-control (https://www.freedesktop.org/software/systemd/man/latest/systemd.resource-control.html). Internal service configuration, account identifiers, raw logs and rollback paths remain private.
