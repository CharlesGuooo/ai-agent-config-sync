"""Tests for assemble.py's run-record input (--runs).

Offline: every fixture is written to a temporary directory by the test itself.
Run with:  python -B -m unittest discover -s scripts/tests -p "check_*.py"
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SCRIPTS)

import assemble  # noqa: E402


def write_jsonl(path, records):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for rec in records:
            fh.write((rec if isinstance(rec, str) else json.dumps(rec)) + "\n")


STARTED = {
    "ev": "run.started", "id": "R01", "where": "cloud:examplecloud",
    "host": "alice-workstation", "device": "1x A100-80GB",
    "command": "python train.py --config configs/main.yaml --seed 0",
    "code": {"repo": "github.com/example/proj", "commit": "a" * 40, "dirty": False},
    "config": "configs/main.yaml", "outputs": "/home/alice/ckpt/R01",
}
FINISHED = {
    "ev": "run.finished", "id": "R01", "status": "ok", "exit_code": 0,
    "cost": {"gpu_hours": 3.1, "usd": 5.27},
}


class LoadRuns(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "runs.jsonl")

    def tearDown(self):
        self.tmp.cleanup()

    def test_merges_events_that_share_an_id(self):
        write_jsonl(self.path, [STARTED, FINISHED])
        runs = assemble.load_runs(self.path)
        self.assertEqual(len(runs), 1)
        run = runs[0]
        self.assertEqual(run["id"], "R01")
        self.assertEqual(run["command"], STARTED["command"])
        self.assertEqual(run["commit"], "a" * 40)
        self.assertIs(run["dirty"], False)
        self.assertEqual(run["device"], "1x A100-80GB")
        self.assertEqual(run["status"], "ok")
        self.assertEqual(run["gpu_hours"], 3.1)

    def test_reads_flat_records_and_common_field_aliases(self):
        write_jsonl(self.path, [{
            "run_id": "exp-7", "cmd": "bash run.sh", "commit": "b" * 7,
            "hardware": "8x H100", "gpu_hours": 12, "status": "failed",
        }])
        run = assemble.load_runs(self.path)[0]
        self.assertEqual(run["id"], "exp-7")
        self.assertEqual(run["command"], "bash run.sh")
        self.assertEqual(run["commit"], "b" * 7)
        self.assertEqual(run["device"], "8x H100")
        self.assertEqual(run["gpu_hours"], 12)
        self.assertEqual(run["status"], "failed")

    def test_keeps_first_seen_order_and_skips_blank_lines(self):
        write_jsonl(self.path, [{"id": "R2", "command": "b"}, "", {"id": "R1", "command": "a"}])
        self.assertEqual([r["id"] for r in assemble.load_runs(self.path)], ["R2", "R1"])

    def test_a_line_that_is_not_json_is_an_error_naming_the_line(self):
        write_jsonl(self.path, [STARTED, "{not json"])
        with self.assertRaises(ValueError) as ctx:
            assemble.load_runs(self.path)
        self.assertIn("line 2", str(ctx.exception))


class Sections(unittest.TestCase):
    def runs(self):
        return [
            {"id": "R01", "command": "python train.py --seed 0", "commit": "a" * 40,
             "repo": "github.com/example/proj", "dirty": False, "device": "1x A100-80GB",
             "where": "local", "config": "configs/main.yaml", "image": None,
             "status": "ok", "gpu_hours": 3.1},
            {"id": "R02", "command": "python train.py --seed 1", "commit": None,
             "repo": None, "dirty": None, "device": "1x A100-80GB", "where": "local",
             "config": None, "image": None, "status": "failed", "gpu_hours": 0.4},
            {"id": "R03", "command": None, "commit": "c" * 40, "repo": None, "dirty": True,
             "device": None, "where": None, "config": None, "image": None,
             "status": "ok", "gpu_hours": None},
        ]

    def test_reproduce_section_gives_each_run_its_command_commit_and_device(self):
        text = assemble.runs_markdown(self.runs())
        self.assertIn("## Runs", text)
        self.assertIn("### R01", text)
        self.assertIn("python train.py --seed 0", text)
        self.assertIn("a" * 40, text)
        self.assertIn("1x A100-80GB", text)
        self.assertIn("3.1 GPU-hours", text)

    def test_reproduce_section_marks_what_a_run_record_lacks(self):
        text = assemble.runs_markdown(self.runs())
        r02 = text.split("### R02", 1)[1].split("###", 1)[0]
        self.assertIn("no commit recorded", r02)
        r03 = text.split("### R03", 1)[1]
        self.assertIn("uncommitted changes", r03)
        self.assertIn("no command recorded", r03)

    def test_reproduce_section_never_copies_host_or_output_paths(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = os.path.join(tmp.name, "runs.jsonl")
        write_jsonl(path, [STARTED, FINISHED])
        text = assemble.runs_markdown(assemble.load_runs(path))
        self.assertNotIn("alice-workstation", text)
        self.assertNotIn("/home/alice", text)

    def test_checklist_counts_each_gap_and_names_the_runs(self):
        text = assemble.runs_checklist(self.runs())
        self.assertIn("## From run records", text)
        self.assertRegex(text, r"\[ \] .*exact command.*2/3.*R03")
        self.assertRegex(text, r"\[ \] .*commit.*1/3.*R02.*R03")
        self.assertRegex(text, r"\[ \] .*device.*2/3.*R03")

    def test_checklist_ticks_an_item_every_run_satisfies(self):
        runs = self.runs()[:1]
        text = assemble.runs_checklist(runs)
        self.assertRegex(text, r"\[x\] .*exact command.*1/1")
        self.assertRegex(text, r"\[x\] .*commit.*1/1")

    def test_compute_total_includes_failed_runs_and_states_the_ok_share(self):
        text = assemble.runs_checklist(self.runs())
        self.assertRegex(text, r"\[ \] .*GPU-hours.*2/3.*R03")   # the run with no figure is named
        self.assertIn("3.5 GPU-hours", text)          # 3.1 + 0.4, every recorded run
        self.assertIn("3.1 GPU-hours", text)          # runs that finished ok


class Cli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.proj = os.path.join(self.tmp.name, "proj")
        os.makedirs(self.proj)
        with open(os.path.join(self.proj, "train.py"), "w", encoding="utf-8") as fh:
            fh.write("import random\nrandom.seed(0)\n")
        self.out = os.path.join(self.tmp.name, "repro")

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *extra):
        return subprocess.run(
            [sys.executable, "-B", os.path.join(SCRIPTS, "assemble.py"),
             "--project", self.proj, "--out", self.out, *extra],
            capture_output=True, text=True, encoding="utf-8", timeout=300)

    def read(self, name):
        with open(os.path.join(self.out, name), encoding="utf-8") as fh:
            return fh.read()

    def test_runs_fill_reproduce_and_checklist(self):
        runs = os.path.join(self.tmp.name, "runs.jsonl")
        write_jsonl(runs, [STARTED, FINISHED])
        result = self.run_cli("--runs", runs)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("### R01", self.read("REPRODUCE.md"))
        self.assertIn("## From run records", self.read("reproducibility-checklist.md"))

    def test_without_runs_the_templates_are_unchanged(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("## Runs", self.read("REPRODUCE.md"))
        self.assertNotIn("## From run records", self.read("reproducibility-checklist.md"))

    def test_a_malformed_runs_file_stops_before_writing(self):
        runs = os.path.join(self.tmp.name, "runs.jsonl")
        write_jsonl(runs, ["{not json"])
        result = self.run_cli("--runs", runs)
        self.assertEqual(result.returncode, 2)
        self.assertIn("line 1", result.stderr)
        self.assertFalse(os.path.exists(self.out))


if __name__ == "__main__":
    unittest.main()
