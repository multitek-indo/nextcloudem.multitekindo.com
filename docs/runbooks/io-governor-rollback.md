# Runbook — rollback Adaptive I/O Governor V1.0.2 → V1.0.1

**17 Desember 2026 · V27.7 documentation checkpoint · eksekusi rollback belum terverifikasi**

[Master handbook](../handbook/01-system-overview.md) · [Backup catalog](../handbook/05-backup-recovery-guide.md) · [Incident record](../incidents/2026-12-17-io-and-audit-index.md)

## 1. Tujuan dan scope

Kembalikan program Governor ke versi sebelum perubahan threshold. Jangan me-restart Nextcloud, database, VM atau Proxmox. Jangan ubah Guard, ACL, retensi, legacy indexer HOLD, quota atau file pengguna.

| Parameter | V1.0.2 terakhir terverifikasi | Target V1.0.1 |
|---|---:|---:|
| PROTECT | 20% | 10% |
| CRITICAL | 30% | 20% |
| Recovery | <5%, 10 sampel | Sama |
| Admission avg10/avg60 | <5% | Sama |
| IOPS NORMAL | 40/25 | Sama |
| Bandwidth read/write | 8/4 MiB/s | Sama |
| Timer | 30 detik | Sama |

Operator melaporkan respons Nextcloud terasa lambat. Threshold lebih tinggi dapat menunda pembatasan job yang aktif dalam slice; bila slice tidak memiliki workload, perubahan tersebut tidak langsung membebani aplikasi. Tidak ada bukti kausalitas atau hasil rollback hingga checkpoint ini.

## 2. Pilih file backup yang benar

| Nama file | Fungsi |
|---|---|
| governor.original | Executable V1.0.1 sebelum upgrade; sumber rollback |
| state-before.json | Evidence mode/counter lama; **jangan restore ke runtime** |
| governor.v1.0.2 | Salinan yang dibuat pada rollback; dipakai jika perlu membatalkan rollback |
| state-current.json | Evidence tambahan sebelum rollback jika dibuat; bukan state yang boleh dipulihkan |

Lokasi direktori privat ditentukan dari output deployment lokal, bukan dari GitHub. Jangan memilih berdasarkan tanggal terbaru saja. Periksa checksum, owner, mode, scope dan versi. Jangan ambil program dari backup yang tidak dikenal.

Checksum deployment terverifikasi (fingerprint program, bukan secret):
- V1.0.1: `17cb9e2229b38c162f26c5d38b8133691197db1142356aecde5cf671d4c53349`
- V1.0.2: `f1f6ca8a35a8c910127a75f5535cb8de048ac40495bff6e48c261a5ad96ba1b4`

Jika baseline berbeda, **STOP**; prosedur ini tidak berlaku pada versi lain.

## 3. Read-only preflight

Jalankan pada guest Nextcloud berwenang, bukan host Proxmox. Gunakan inventory privat untuk memastikan host.

```bash
date -Is
hostname -s
sha256sum /usr/local/sbin/multitek-io-governor
cat /run/multitek-io-governor.json
systemctl is-active multitek-io-governor.timer
systemctl show multitek-io-governor.service -p ActiveState -p Result
cat /sys/fs/cgroup/multitekbatch.slice/io.max
cat /proc/pressure/io
```

Simpan hasil secara privat; cek aktivitas user normal dan slice IO sebelum/sesudah jika memungkinkan. Bila sudah V1.0.1, tidak perlu mengulang rollback; verifikasi timer/state/checksum saja.

## 4. Controlled rollback (mutasi source Governor saja)

Contoh prosedur untuk baseline di atas. Isi dua variabel berdasarkan inventory dan lokasi backup asli yang sudah terverifikasi. Baca seluruh script dahulu. Jalankan sebagai root. Script tidak mengembalikan state JSON lama dan tidak force-stop service yang masih bekerja. Backup hasil rollback harus disimpan.

```bash
(
set -Eeuo pipefail
umask 077
export LC_ALL=C SYSTEMD_PAGER=cat

EXPECTED_HOST='ISI_HOST_GUEST_YANG_BENAR'
ORIGINAL='/ISI/LOKASI/BACKUP/governor.original'
BIN=/usr/local/sbin/multitek-io-governor
STATE=/run/multitek-io-governor.json
TIMER=multitek-io-governor.timer
SERVICE=multitek-io-governor.service
OLD_SHA=17cb9e2229b38c162f26c5d38b8133691197db1142356aecde5cf671d4c53349
NEW_SHA=f1f6ca8a35a8c910127a75f5535cb8de048ac40495bff6e48c261a5ad96ba1b4

test "$EUID" -eq 0
test "$(hostname -s)" = "$EXPECTED_HOST"
test -f "$ORIGINAL" && test ! -L "$ORIGINAL"
test -f "$BIN" && test ! -L "$BIN"
echo "$OLD_SHA  $ORIGINAL" | sha256sum -c -
echo "$NEW_SHA  $BIN" | sha256sum -c -
systemctl is-active --quiet "$TIMER"

B=$(mktemp -d /root/multitek-governor-rollback.XXXXXX)
cp -a "$BIN" "$B/governor.v1.0.2"
cp -a "$STATE" "$B/state-current.json"
echo "$NEW_SHA  $B/governor.v1.0.2" | sha256sum -c -
TMP=$(mktemp /usr/local/sbin/.governor-rollback.XXXXXX)
CHANGED=0
finish() {
    rc=$?
    trap - EXIT
    set +e
    if (( rc != 0 && CHANGED == 1 )); then
        echo "ACTIVATION_FAILED: restore verified V1.0.2"
        if systemctl stop "$TIMER" &&
           [[ "$(systemctl show "$SERVICE" -p ActiveState --value)" =~ ^(inactive|failed)$ ]] &&
           test "$(systemctl show "$SERVICE" -p MainPID --value)" = 0 &&
           test "$(systemctl show "$SERVICE" -p ControlPID --value)" = 0 &&
           cp -a "$B/governor.v1.0.2" "$TMP" &&
           echo "$NEW_SHA  $TMP" | sha256sum -c - &&
           mv -f "$TMP" "$BIN" &&
           systemctl start "$SERVICE" &&
           python3 -c 'import json; assert json.load(open("/run/multitek-io-governor.json"))["version"] == "1.0.2"'; then
            echo "PREVIOUS_VERSION_RESTORED"
        else
            echo "RECOVERY_NEEDS_REVIEW" >&2
            rc=1
        fi
    fi
    rm -f "$TMP"
    if ! systemctl start "$TIMER" ||
       ! systemctl is-active --quiet "$TIMER"; then
        echo "TIMER_REARM_FAILED" >&2
        rc=1
    fi
    echo "Private rollback backup: $B"
    exit "$rc"
}
trap finish EXIT
cp -a "$ORIGINAL" "$TMP"
echo "$OLD_SHA  $TMP" | sha256sum -c -
python3 - "$TMP" <<'PY'
import sys
from pathlib import Path
p = Path(sys.argv[1])
compile(p.read_text(), str(p), "exec")
PY

systemctl stop "$TIMER"
# Biarkan oneshot yang sedang berjalan selesai; jangan kill paksa.
for i in {1..30}; do
    test "$(systemctl show "$SERVICE" -p ActiveState --value)" = inactive && break
    sleep 1
done
test "$(systemctl show "$SERVICE" -p ActiveState --value)" = inactive
echo "$NEW_SHA  $BIN" | sha256sum -c -
mv -f "$TMP" "$BIN"
CHANGED=1
echo "$OLD_SHA  $BIN" | sha256sum -c -
systemctl start "$SERVICE"

python3 - <<'PY'
import json, os
from pathlib import Path
d = json.loads(Path("/run/multitek-io-governor.json").read_text())
assert d["version"] == "1.0.1", d
r,w = {"NORMAL": (40,25), "PROTECT": (20,12), "CRITICAL": (10,6)}[d["mode"]]
assert (d["read_iops"],d["write_iops"]) == (r,w)
dev = os.stat("/dev/sda").st_rdev
key = f"{os.major(dev)}:{os.minor(dev)}"
rows = Path("/sys/fs/cgroup/multitekbatch.slice/io.max").read_text().splitlines()
fields = next(row.split()[1:] for row in rows if row.split() and row.split()[0] == key)
limits = dict(field.split("=", 1) for field in fields)
assert all(limits.get(k)==v for k,v in {"riops":str(r),"wiops":str(w),"rbps":"8388608","wbps":"4194304"}.items()), limits
print(json.dumps(d, indent=2))
PY

systemctl start "$TIMER"
systemctl is-active --quiet "$TIMER"
echo "GOVERNOR_V1.0.1_ROLLBACK_CONFIG_PASS"
)
```

Catatan: script contoh perlu review lokal sebelum dijalankan. Bila terjadi SIGKILL/power loss, trap mungkin tidak berjalan; periksa executable, state dan timer secara manual sebelum mencoba lagi. Bila automatic recovery gagal, jangan mengulang mutasi secara membabi buta; simpan bukti dan identifikasi versi aktif. Perintah verifikasi tidak mengandalkan file state backup.

## 5. Verifikasi sesudah rollback

```bash
sha256sum /usr/local/sbin/multitek-io-governor
cat /run/multitek-io-governor.json
systemctl is-active multitek-io-governor.timer
systemctl list-timers multitek-io-governor.timer --all --no-pager
cat /sys/fs/cgroup/multitekbatch.slice/io.max
cat /proc/pressure/io
curl -fsS --max-time 5 -o /dev/null \
  -w 'HTTP=%{http_code} TTFB=%{time_starttransfer}s\n' \
  http://127.0.0.1/status.php
```

Admission check dapat mengembalikan 75 (defer aman) ketika storage sibuk; itu bukan rollback failure. Jangan bypass gate.

Config PASS membutuhkan checksum V1.0.1, state baru, kernel cap sesuai mode dan timer active. Performance PASS adalah gate terpisah: coba buka folder, PDF/foto, upload/download kecil, save/reopen dan desktop sync secara normal. Catat durasi/error dengan workload sebanding dan PSI host/guest. HTTP status lokal saja tidak membuktikan respons pengguna pulih.

## 6. Membatalkan rollback

Jika perlu kembali ke 20/30, gunakan salinan `governor.v1.0.2` yang benar dari direktori rollback terverifikasi. Ulangi prinsip yang sama: cocokkan versi source aktif, backup versi aktif, pause timer, drain oneshot, replace atomik, jalankan governor, pastikan state 1.0.2 dan kernel cap/timer. Jangan restore state-current.json, jangan menyalin seluruh direktori backup ke sistem. Perubahan kembali harus disetujui operator dan dicatat.

## 7. Evidence

Catat tanggal, baseline, checksum, backup reference privat, versi hasil, timer, mode, limits, health dan latency pengguna. Update handbook hanya setelah hasil aktual diterima. Jika rollback belum dijalankan, status tetap PENDING. Lihat [template handoff](../handbook/04-roadmap-acceptance.md#6-template-checkpoint-dan-handoff).
