"""Test the emergency Markdown example with an isolated systemctl double."""
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).with_name("README.md").read_text(encoding="utf-8")
BLOCK, = [s for s in re.findall(r"```bash\n(.*?)\n```", SCRIPT, re.S)
          if "TIMER_INACTIVE_VERIFY_WRITER" in s]

MOCK = """
systemctl() {
    case "$*" in
        "show --all monitoringanggota-index.timer "*)
            if [ "$CASE" = read_failed ]; then return 1; fi
            echo Id=monitoringanggota-index.timer
            echo LoadState=loaded
            echo "ActiveState=$BEFORE"
            echo "Triggers=$TARGET"
            for key in PropagatesStopTo ConsistsOf BoundBy RequiredBy RequisiteOf UpheldBy OnSuccess OnFailure; do
                if [ "$CASE" = missing ] && [ "$key" = BoundBy ]; then continue; fi
                if [ "$CASE" = "$key" ]; then echo "$key=other.service"; else echo "$key="; fi
            done ;;
        "--job-mode=fail stop monitoringanggota-index.timer")
            echo STOP_TIMER
            test "$CASE" != stop_failed ;;
        "show monitoringanggota-index.timer -p ActiveState --value")
            echo "$AFTER" ;;
        *) echo "UNEXPECTED $*" >&2; return 99 ;;
    esac
}
"""


class EmergencyTest(unittest.TestCase):
    def check(self, case, expected_rc, calls=0, before="active", after="inactive",
              target="monitoringanggota-index.service"):
        # The sandbox has grep only. Never run a real systemctl in tests.
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "grep").symlink_to("/usr/bin/grep")
            result = subprocess.run(
                ["/bin/bash", "--noprofile", "--norc"], text=True, timeout=5,
                env=dict(PATH=tmp, CASE=case, BEFORE=before, AFTER=after, TARGET=target),
                input=MOCK + BLOCK, capture_output=True, cwd=tmp)
        self.assertNotIn("UNEXPECTED", result.stderr)
        self.assertEqual(result.returncode, expected_rc, result)
        self.assertEqual(result.stdout.count("STOP_TIMER"), calls, result)
        self.assertEqual("TIMER_INACTIVE_VERIFY_WRITER" in result.stdout,
                         calls == 1 and expected_rc == 0)

    def test_stop_only_timer(self):
        self.check("active", 0, 1)

    def test_already_inactive(self):
        self.check("inactive", 0, before="inactive")

    def test_block_uncertain_or_coupled_state(self):
        for case in ("missing", "read_failed", "PropagatesStopTo", "ConsistsOf", "BoundBy",
                     "RequiredBy", "RequisiteOf", "UpheldBy", "OnSuccess", "OnFailure"):
            with self.subTest(case=case):
                self.check(case, 1)
        self.check("transition", 1, before="activating")
        self.check("wrong_target", 1, target="other.service")

    def test_stop_and_recheck_failures(self):
        self.check("stop_failed", 1, 1)
        self.check("still_active", 1, 1, after="active")
