# Runbook — pemulihan Nextcloud / Proxmox

Dokumentasi operator. Jalankan perintah pada mesin yang disebutkan, dengan otorisasi admin. Placeholder seperti VMID dan JOB wajib diganti sesuai inventory internal. Tidak ada perintah yang dijalankan otomatis oleh repository.

## 1. Triage (read-only)

Pada host Proxmox:
```bash
date; uptime
qm list
free -h
cat /proc/pressure/{cpu,memory,io}
df -h /
pvesm status
lvs -o lv_name,lv_size,data_percent,metadata_percent
iostat -xz -y 5 12
vmstat -w 1 5
systemctl --failed --no-pager
```

Pada guest Ubuntu:
```bash
date; uptime; free -h
cat /proc/pressure/{cpu,memory,io}
vmstat -w 1 5
ps -eo pid,stat,wchan:32,comm | awk 'NR==1 || $2 ~ /^D/'
pidstat -d 2 5
systemctl --failed --no-pager
systemctl list-timers ncitms-sync.timer --all
systemctl show ncitms-sync.service -p Result -p ExecMainStatus
curl -sS --max-time 5 -o /dev/null -w 'HTTP=%{http_code} TTFB=%{time_starttransfer}s TOTAL=%{time_total}s\n' http://127.0.0.1/status.php
```

Jika Console tidak responsif, gunakan shell host dan jalur manajemen yang sudah diotorisasi. Jangan reboot secara refleks. PSI full mengukur waktu seluruh task non-idle pada scope tersebut mengalami stall; load average juga mencakup task uninterruptible. Swap terpakai tidak identik dengan swapping aktif. Abaikan baris pertama vmstat (rata-rata sejak boot) saat menilai interval.

## 2. QEMU Guest Agent

Preflight host: cek konfigurasi agent pada VM yang benar. Guest: cek perangkat VirtIO dan paket. Jika perangkat tidak ada, evaluasi konfigurasi Proxmox dan kebutuhan maintenance window; jangan memaksa hotplug.

```bash
# Guest Ubuntu — lakukan ketika workload memungkinkan.
test "$(id -u)" -eq 0
test -e /dev/virtio-ports/org.qemu.guest_agent.0
apt-get update
apt-get install -y --no-install-recommends qemu-guest-agent
systemctl start qemu-guest-agent.service
systemctl is-active qemu-guest-agent.service
systemctl is-enabled qemu-guest-agent.service || true
systemctl status qemu-guest-agent.service --no-pager
```

Jangan menjalankan apt upgrade massal. Jika needrestart menunjukkan kernel/service pending restart, catat untuk maintenance setelah backup terverifikasi. Unit static dapat normal; verifikasi dependencies perangkat/aktivasi boot, jangan memaksakan enable unit static.

```bash
# Host — isi VMID sesuai inventory.
qm config "$VMID" | grep '^agent:'
timeout 15 qm guest cmd "$VMID" ping
timeout 15 qm guest cmd "$VMID" get-osinfo
timeout 15 qm guest exec "$VMID" -- /usr/bin/uptime
```

Untuk guest exec panjang yang mengembalikan PID, ambil hasil dengan `qm guest exec-status "$VMID" "$GUEST_PID"`; jangan langsung mengulang proses. Jika masih berjalan, periksa lagi kemudian. Agent harus tetap berada pada trust boundary admin host karena dapat mengeksekusi perintah di guest. Rollback bila agent baru menyebabkan gangguan yang terverifikasi: hentikan service agent saja setelah memastikan tidak ada operasi backup/freeze aktif; evaluasi paket dengan change control. Jangan menghentikan VM.

## 3. NCITMS runtime test

Tindakan historis: interval 30 detik diubah menjadi 120 detik setelah service inactive. Gunakan hanya jika keterlambatan bisnis dapat diterima dan timer asli sesuai. Tidak diterapkan permanen; pengaturan runtime hilang setelah reboot.

```bash
# Guest — cek terlebih dahulu.
systemctl cat ncitms-sync.timer
systemctl show ncitms-sync.timer -p TimersMonotonic
systemctl list-timers ncitms-sync.timer --all
systemctl show ncitms-sync.service -p Result -p ExecMainStatus
```

Drop-in yang digunakan:
```ini
# /run/systemd/system/ncitms-sync.timer.d/90-multitek-performance-test.conf
[Timer]
OnUnitInactiveSec=
OnBootSec=30s
OnUnitInactiveSec=120s
AccuracySec=1s
```

Jika mengulang eksperimen, pastikan file drop-in belum ada, simpan baseline, buat hanya file ini, daemon-reload dan restart timer (bukan service Nextcloud). Restart timer dapat memicu jadwal langsung; periksa sync aktif dan hindari saat proses kritis. Ukur minimal beberapa siklus dengan workload sebanding. Jangan menilai keberhasilan dari dua sampel 10 detik.

Rollback hanya untuk drop-in eksperimen tersebut:
```bash
rm -f /run/systemd/system/ncitms-sync.timer.d/90-multitek-performance-test.conf
systemctl daemon-reload
systemctl restart ncitms-sync.timer
systemctl list-timers ncitms-sync.timer --all
```

## 4. Workload WebDAV dan PHP-FPM

Baca hanya bagian akhir log, agregasikan jenis request, method, status, User-Agent dan ukuran respons. Jangan mempublikasikan raw URL, IP, cookie, token, nama akun atau dokumen. HTTP 207 PROPFIND normal untuk metadata; alamat proxy tunggal bukan bukti client tunggal. GET besar bukan bukti pencurian tanpa konteks otorisasi.

Periksa `snap changes`, `snap refresh --time`, `losetup -l`, `pgrep -c -x php-fpm`. Pada revisi yang diperiksa, startup script Snap menghitung batas worker otomatis dari total RAM. Environment override systemd belum terbukti akan bertahan karena startup script menimpa variabel; jangan mengedit image Snap read-only. Kandidat limit 24–32 pernah dibahas, tetapi tidak diterapkan atau dibuktikan optimal.

Koordinasikan restore dan sync client; bila aman, lakukan pause/resume client yang disetujui pemilik data, bukan menghentikan service server. Bandingkan PSI dan latensi di kondisi beban sebanding.

## 5. Backup safety

Jika backup lokal berisiko memenuhi root atau mengganggu recovery data, hentikan melalui tombol Stop **di task backup**, bukan Stop VM. Tunggu task berakhir dan verifikasi status VM, kapasitas, serta lock. Jangan gunakan kill -9 atau qm unlock paksa.

Preflight host:
```bash
pvesh get /cluster/backup --output-format json-pretty
pvesm status
df -h / /var/lib/vz/dump
pvesm list local --content backup
pgrep -a vzdump || true
```

Prosedur historis penonaktifan job: pilih JOB dari inventory; periksa identitas node, target dan VM; cadangkan konfigurasi sebelum perubahan. Tindakan ini menghilangkan jadwal dari job terkait dan harus diikuti backup pengganti.

```bash
# Host; lakukan setelah pemilihan JOB dan persetujuan operator.
(
set -Eeuo pipefail
umask 077
test "$(id -u)" -eq 0
: "${JOB:?Isi ID job yang sudah diverifikasi}"
pvesh get "/cluster/backup/$JOB" --output-format json-pretty
B="/root/multitek-backup-config-$(date +%Y%m%d-%H%M%S)"
install -d -m 0700 "$B"
cp -a /etc/pve/jobs.cfg /etc/pve/storage.cfg "$B/"
pvesh get "/cluster/backup/$JOB" --output-format json-pretty > "$B/backup-job.json"
pvesh set "/cluster/backup/$JOB" --enabled 0
pvesh get "/cluster/backup/$JOB" --output-format json | python3 -c 'import json,sys; assert int(json.load(sys.stdin)["enabled"])==0; print("PASS: disabled")'
qm list
pvesm list local --content backup
df -h /
printf 'Config backup: %s\n' "$B"
)
```

Jangan menyalin konfigurasi mentah ke Git. Rollback logis adalah `pvesh set "/cluster/backup/$JOB" --enabled 1`, **hanya** setelah storage tujuan, kapasitas, jadwal dan retention benar-benar diperbaiki; jangan gunakan ini untuk sekadar mengembalikan kegagalan lama. Jangan timpa seluruh jobs.cfg pada sistem berjalan.

## 6. Monitoring ringan

```bash
# Host. Ctrl+C untuk keluar.
watch -n 10 'date; uptime; cat /proc/pressure/io; free -h; df -h /; lvs --noheadings -o lv_name,data_percent,metadata_percent'
```

Ambang internal awal (bukan spesifikasi kerusakan perangkat): PSI full avg60 <5% target, 5–20% waspada, >=20% berkepanjangan investigasi; root/thin pool >=80% waspada, >=90% eskalasi segera. Periksa tren, absolute headroom dan workload. Jangan menunggu pool 100%.

## 7. Verification gates

- VM running dan agent ping; SSH/console responsif.
- Nextcloud HTTP 200 pada beberapa pengujian, ditambah login/file kecil/WebDAV yang diotorisasi.
- NCITMS beberapa siklus sukses, tidak ada backlog yang tidak wajar.
- Sampling host dan guest setelah restore/sync selesai, minimum 15–30 menit monitoring; catat iostat, PSI, D-state dan active swap.
- Backup pengganti berhasil dan diuji restore pada VM ID terpisah/jaringan terisolasi.
- Baru rencanakan reboot maintenance, periksa aktivasi agent dan timer setelah boot.

Jangan menganggap satu health check sebagai jaminan stabilitas, atau SMART OK sebagai jaminan drive tidak akan gagal.
