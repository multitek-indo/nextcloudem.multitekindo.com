"""Offline only. Run from repository root with python3 -B -m unittest discover -s docs/runbooks/office."""
import io
import json
import unittest
from unittest.mock import patch

import office_io as probe


def sample(second, data, us, reads, writes):
    return dict(at=str(second), tick=second, dev=probe.disk("8 0 sda " + data, "sda"),
                psi=probe.pressure(f"some avg10=9\nfull avg10=8 avg60=6 avg300=5 total={us}"),
                batch=probe.batch(f"8:1 rios=900 wios=900\n8:0 wios={writes} rios={reads}", (8, 0)),
                governor={"mode": "NORMAL", "version": "1.0.2", "age_s": 3})


class TestProbe(unittest.TestCase):
    def setUp(self):
        self.a = sample(0, "1 0 0 1 2 0 0 10 4 0 100", 100, 3, 4)
        self.b = sample(5, "3 0 0 21 12 0 0 410 1 0 10100", 500100, 5, 12)

    def test_aligned_deltas(self):
        row = probe.interval("guest", self.a, self.b)
        self.assertEqual(row["missing"], [])
        self.assertEqual(row["full_pct"], dict(avg10=8, avg60=6, interval=10))
        self.assertEqual(row["batch_ops"], dict(read=2, write=8))
        self.assertEqual(row["disk"], dict(read_iops=0.4, write_iops=2, r_await_ms=10,
                                           w_await_ms=40, queue=2, inflight=1))

    def test_idle_await_is_unknown(self):
        row = probe.interval("host", self.a, dict(self.a, tick=4))
        self.assertIsNone(row["disk"]["w_await_ms"])
        self.assertIsNone(row["disk"]["r_await_ms"])
        self.assertEqual(row["disk"]["queue"], 0)
        self.assertNotIn("batch_ops", row)
        self.assertEqual(row["missing"], [])

    def test_discontinuities(self):
        row = probe.interval("guest", self.b, dict(self.a, tick=10))
        self.assertEqual(row["missing"], ["disk", "psi", "batch"])
        renamed = dict(self.b, dev=((8, 1), self.b["dev"][1]))
        self.assertIsNone(probe.interval("guest", self.a, renamed)["disk"])
        with self.assertRaises(ValueError):
            probe.interval("guest", self.b, self.a)

    def test_absent_and_malformed(self):
        for text in ("", "full avg10=-1 avg60=2 total=4", "full avg10=NaN avg60=0 total=4",
                     "some avg10=1 avg60=1 total=0", "full avg10=1 total=broken"):
            self.assertIsNone(probe.pressure(text))
        self.assertIsNone(probe.disk("8 0 sda 1", "sda"))
        self.assertIsNone(probe.batch("8:1 rios=0 wios=0", (8, 0)))
        row = probe.interval("guest", self.a, dict(self.b, batch=None, governor=None, psi=None))
        self.assertEqual(row["missing"], ["psi", "governor", "batch"])

    @patch.object(probe.time, "time", return_value=100)
    @patch.object(probe.Path, "stat")
    @patch.object(probe, "read")
    def test_state_age_and_redaction(self, read, stat, now):
        read.return_value = '{"mode":"PROTECT","version":"1.0.2","other":"private"}'
        stat.return_value.st_mtime = 80
        self.assertEqual(probe.governor(), dict(mode="PROTECT", version="1.0.2", age_s=20))
        for mtime in (0, 110):
            stat.return_value.st_mtime = mtime
            self.assertIsNone(probe.governor())
        stat.return_value.st_mtime = 80
        for read.return_value in ('{"mode":"UNKNOWN","version":"1.0.2"}', "invalid", "[]"):
            self.assertIsNone(probe.governor())

    @patch.object(probe.time, "sleep")
    def test_cli_bounded_partial_and_success(self, sleep):
        with patch("sys.argv", ["probe", "guest", "sda", "--samples", "1"]):
            for b, rc in ((self.b, 0), (dict(self.b, psi=None), 1)):
                with patch.object(probe, "capture", side_effect=[self.a, b]), \
                        patch("sys.stdout", new_callable=io.StringIO) as out:
                    self.assertEqual(probe.main(), rc)
                    self.assertEqual(json.loads(out.getvalue())["role"], "guest")
        self.assertEqual(sleep.call_count, 2)

    def test_reject_unbounded_or_missing_device(self):
        for args in (["--samples", "0"], ["--samples", "13"], []):
            with patch("sys.argv", ["probe", "host", "absent"] + args), \
                    patch("sys.stderr", new_callable=io.StringIO), \
                    patch.object(probe, "read", return_value=""), self.assertRaises(SystemExit) as error:
                probe.main()
            self.assertEqual(error.exception.code, 2)
