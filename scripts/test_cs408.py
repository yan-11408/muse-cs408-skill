#!/usr/bin/env python3
"""cs408-muse 数据完整性与 CLI 单元测试（纯标准库）。"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLI = ROOT / "scripts" / "cs408.py"
DATA = ROOT / "data"


def run_cli(*args, env=None):
    merged = os.environ.copy()
    if env:
        merged.update(env)
    proc = subprocess.run(
        [sys.executable, str(CLI), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=merged,
        check=True,
    )
    return proc.stdout


class TestDataIntegrity(unittest.TestCase):
    def test_real_exam_index_counts_and_no_verbatim_fields(self):
        idx = json.loads((DATA / "real_exam_index.json").read_text(encoding="utf-8"))
        forbidden = {"stem" + "_md", "solution" + "_md", "options", "answer"}
        self.assertEqual(len(idx["complete_years"]), 9)
        self.assertEqual(idx["total_items"], len(idx["items"]))
        by_year = {}
        for it in idx["items"]:
            self.assertFalse(forbidden & set(it.keys()), f"发现禁止字段: {it}")
            by_year[it["year"]] = by_year.get(it["year"], 0) + 1
        for y in (2018, 2019, 2020, 2022, 2023, 2025, 2027):
            self.assertEqual(by_year[y], 47, f"{y} 应为 47 题")
        self.assertEqual(by_year[2021], 48)
        self.assertEqual(by_year[2024], 46)
        self.assertEqual(idx["missing_or_partial_years"]["2026"]["status"], "partial_unverified")

    def test_topic_frequency_and_syllabus_tree(self):
        freq = json.loads((DATA / "topic_frequency.json").read_text(encoding="utf-8"))
        self.assertEqual(set(freq["subjects"].keys()), {"ds", "co", "os", "cn"})
        sy = json.loads((DATA / "syllabus_tree.json").read_text(encoding="utf-8"))
        self.assertEqual(sy["total_chapters"], 26)
        self.assertEqual(sy["total_sections"], 106)
        self.assertNotIn("bilibili", json.dumps(sy))

    def test_thu826_missing_years_have_no_items(self):
        t = json.loads((DATA / "thu826_index.json").read_text(encoding="utf-8"))
        complete = 0
        for y, meta in t["years"].items():
            if meta["status"] == "missing":
                self.assertEqual(meta["items"], [], f"{y} 为 missing 但包含 items")
                self.assertEqual(meta["item_count"], 0)
            else:
                self.assertGreater(len(meta["items"]), 0)
                complete += 1
        self.assertGreaterEqual(complete, 9)

    def test_muse_prompt_length(self):
        txt = (ROOT / "muse-prompt.md").read_text(encoding="utf-8")
        self.assertLessEqual(len(txt), 8000, f"muse-prompt.md 超过 8000 字符: {len(txt)}")


class TestCLI(unittest.TestCase):
    def test_all_json_subcommands(self):
        with tempfile.TemporaryDirectory() as td:
            env = {"CS408_PROGRESS_FILE": str(Path(td) / "progress.json")}
            cmds = [
                ("topic", "Cache", "--json"),
                ("trend", "--subject", "os", "--top", "10", "--json"),
                ("year", "2023", "--json"),
                ("year", "2026", "--json"),
                ("year", "2027", "--json"),
                ("plan", "--days", "30", "--level", "2", "--json"),
                ("drill", "PV", "--json"),
                ("log", "Cache 映射", "--result", "wrong", "--json"),
                ("review", "--json"),
                ("log", "Cache 映射", "--result", "right", "--json"),
                ("thu826", "status", "--json"),
                ("thu826", "year", "2025", "--json"),
                ("thu826", "year", "2026", "--json"),
                ("thu826", "topics", "--subject", "ds", "--json"),
                ("thu826", "compare", "--json"),
            ]
            for c in cmds:
                out = run_cli(*c, env=env)
                data = json.loads(out)
                self.assertIsInstance(data, dict, f"{c} 未返回 JSON 对象")
            # 断言 2026 年状态
            y2026 = json.loads(run_cli("year", "2026", "--json", env=env))
            self.assertEqual(y2026["status"], "partial_unverified")
            t2026 = json.loads(run_cli("thu826", "year", "2026", "--json", env=env))
            self.assertEqual(t2026["status"], "missing")
            self.assertEqual(t2026["items"], [])
            # 断言错题刚答错即出现在 review 到期清单前先测一次
            env2 = {"CS408_PROGRESS_FILE": str(Path(td) / "p2.json")}
            logged = json.loads(run_cli("log", "虚存 TLB", "--result", "wrong", "--json", env=env2))
            self.assertEqual(logged["next_interval_days"], 1)
            self.assertEqual(logged["record"]["box"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
