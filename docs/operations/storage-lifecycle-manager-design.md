# Multitek Storage Lifecycle Manager (MSLM) — proposal V27

Date: 2026-12-17. Status: DESIGN ONLY, not deployed. Production-first policy applies. No-Delete Guard remains enabled; no automatic destructive action is authorized.

## Baseline and business case

Last verified pool usage 79.04% (1351.18/1709.49 GiB, 358.31 GiB available), metadata 2.97%. RRD net growth +3.45 GiB/day weekly and +13.67 GiB/day monthly; conditional headroom to 85% 29.5 or 7.5 days respectively. Pool covers multiple VMs; user quota totals, shared logical sizes and pool allocation are different measurements. Existing host Storage Monitor v1.0 logs every 15 minutes; first natural timer QA pending. Guest has a confirmed QEMU discard forwarding blocker; no reclaim yet. Backup/restore acceptance and earlier deletion recovery remain open.

## Proposed workflow

- Phase A read-only: show current pool/guest health, sample time, coverage, user and team-folder quotas/usage, growth, headroom, and estimated time to thresholds. Separate attributed logical usage from unattributed physical overhead; never add shared copies or Docker mount duplicates. Cache snapshots and use bounded incremental collection; no full scans during work hours.
- Phase B notifications: native Nextcloud notifications and optional approved administrator channel, threshold transitions, daily digest, deduplication, recovery messages, stale/missing telemetry alerts. Measure delivery success. Proposed user quota thresholds 70/85/95%; pool 70/80/85/90%, independent metadata monitoring. Forecast <14 days to 85% triggers planning alert. No quota change or upload blocking solely by a forecast.
- Phase C request and approval: employees can request archive/deletion or quota adjustments; manager reviews only explicitly delegated organizational scope, not the entire protected group by default. Super Admin approves final storage-changing action; approval is distinct from execution. Native organizational manager property is not an authorization grant. No self-approval. Revalidate scope, stable object identity, version/ETag, current shares, holds, restore readiness and destination capacity before execution; changed objects require new review. Append-only audit trail with action result, not just attempted event. Reject unsafe or stale requests.
- Phase D controlled execution: approved jobs only, dry-run, bounded batch, idempotency, rate limits and existing IO admission policy. Approved archival uses independent storage, verified copy and recoverability, preserves required metadata/access or explicitly records changes; source deletion only after separate approval and verification. Trashbin move is not physical space release. Permanent purge is a separate, explicit retention/hold/backup-gated operation; disabled during current recovery. No direct data-directory removal, database manipulation, guard disablement or unrestricted privileged web endpoint. No automatic delete based on age, hash duplicate or quota.
- Phase E capacity: verify backup and restore; reviewed off-peak discard configuration and measured reclamation; add independent archive/backup capacity if reclaim insufficient. Never create emergency zero-fill or run blkdiscard on live volume. Archive and backup are different functions.

## Proposed access matrix

Employee: own usage, own accessible files, submit requests and see own statuses.
Manager: scoped aggregate usage and authorized metadata, review/reject or recommend quota/archive/delete within delegated scope; no direct deletion, arbitrary path reads, global quota changes or host access.
Super Admin: global aggregate view, set policies, approve reviewed changes, manage approved jobs/alerts and audit. Execution through least-privilege server-side workflow, not user-provided paths or shell commands. Proposed second approval for irreversible/bulk or cross-owner jobs.

## State machine

SUBMITTED -> MANAGER_REVIEW -> ADMIN_REVIEW -> APPROVED -> PRECHECK -> QUEUED -> EXECUTING -> VERIFIED; alternatives REJECTED, EXPIRED, HOLD, FAILED, CANCELLED. Revalidate on execution; uncertain result is HOLD, not success. Preserve original object until independent archive verification and authorization to remove it. Maintain evidence without publishing filenames or user data.

## Gates

A: validate installed app/version, source-of-truth and telemetry transport; read-only RBAC including direct URLs and exports, scope tests and overhead baseline. B: delivery, dedup, stale-data and threshold tests. C: negative authorization and stale approval tests; no live destructive operations. D: disposable nonproduction fixtures, access/share integrity, backup/restore test, failure/retry tests, operator-approved maintenance and bounded workload acceptance. E: compare logical, guest and actual pool allocation before/after. No claims of reclaimed bytes until measured. Existing G5 PARTIAL, G6/G7 OPEN; no recovery data cleanup until reconciled.

Public design only; implementation, secrets, private file metadata, identities, raw logs and security configuration belong in restricted operational storage. Reference: https://docs.nextcloud.com/server/stable/admin_manual/configuration_user/user_configuration.html ; https://docs.nextcloud.com/server/stable/user_manual/en/files/quota.html ; https://docs.nextcloud.com/server/stable/admin_manual/configuration_files/trashbin_configuration.html .
