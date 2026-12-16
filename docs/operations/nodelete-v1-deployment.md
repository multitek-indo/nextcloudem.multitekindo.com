# No-Delete Guard v1.0.0 — deployment record

Date: 2026-12-16. Status: deployed; production smoke tests passed.

## Scope and evidence

The policy targets a designated user group and preserves normal Nextcloud access controls. The native permission-mask pilot was not selected because it also prevented rename operations. An event-based application was tested with isolated QA users before production activation.

| Test | Result |
|---|---|
| Personal storage: create, upload, edit, rename, move, download | PASS |
| Managed group folder: create, upload, edit, rename, move, download | PASS |
| File and folder delete attempts on both production storage types | Denied (HTTP 403) |
| Content integrity following delete attempts | PASS |
| Direct outgoing/incoming sharing, chunked upload, non-member delete | Isolated pilot PASS |
| Production membership | Unchanged |
| Local health endpoint | HTTP 200, 33.11 ms |
| Failed systemd units | 0 |

The production smoke test used one authorized member and disposable files. The policy is group-based; this is not a claim that every user, client, storage backend, or deletion route has been tested.

## Change control

Application source checksums were matched against the tested build before activation. The previous access settings were exported locally for rollback. No migration of user data or restart was performed. Restore the prior folder permissions before disabling the guard if rollback is required. Keep local deployment evidence and exact rollback commands in restricted operational storage.

## Outstanding acceptance gates

- Desktop sync / virtual files and Office workflow validation.
- Additional storage and access-route coverage, restore and version recovery.
- Persistent health monitoring and restart/upgrade regression testing.
- Verified external backup and restore exercise. The policy does not replace backup or prevent content overwrite.
- Versioned application source in an access-controlled repository.

## Performance decision

The service recovered from the earlier storage-pressure incident. Preserve existing database, cache and PHP settings unless representative measurements justify a change. The latest local health sample is not a full application benchmark or evidence of permanent stability.

This public record deliberately excludes credentials, internal account identifiers, raw logs, implementation details, and operational backup locations.
