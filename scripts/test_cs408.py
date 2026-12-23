#!/usr/bin/env python3
"""cs408-muse v2.0 数据完整性、10 大 calc 黄金用例与全 CLI 单元测试（纯标准库）。"""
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
    def test_ten_year_408_complete_470_and_no_verbatim(self):
        idx = json.loads((DATA / "real_exam_index.json").read_text(encoding="utf-8"))
        forbidden = {"stem" + "_md", "solution" + "_md", "options", "answer"}
        self.assertEqual(idx["complete_years"], list(range(2018, 2028)))
        self.assertEqual(idx["total_items"], 470)
        self.assertEqual(len(idx["items"]), 470)
        self.assertEqual(idx["total_score"], 1500)
        self.assertEqual(idx["missing_or_partial_years"], {})

        by_year = {}
        by_year_score = {}
        for it in idx["items"]:
            self.assertFalse(forbidden & set(it.keys()), f"发现禁止字段: {it}")
            self.assertTrue(it.get("canonical_topic"), f"缺少母题族: {it}")
            y = it["year"]
            by_year[y] = by_year.get(y, 0) + 1
            by_year_score[y] = by_year_score.get(y, 0) + it["score"]
        for y in range(2018, 2028):
            self.assertEqual(by_year[y], 47, f"{y} 题数应为 47")
            self.assertEqual(by_year_score[y], 150, f"{y} 总分应为 150")

    def test_canonical_topic_frequency_aggregated(self):
        freq = json.loads((DATA / "topic_frequency.json").read_text(encoding="utf-8"))
        self.assertEqual(set(freq["subjects"].keys()), {"ds", "co", "os", "cn"})
        # 综合大题已聚合进母题族，各科最高频母题题次均应 >= 10
        for s in ("ds", "co", "os", "cn"):
            top = freq["subjects"][s][0]
            self.assertGreaterEqual(top["count"], 10, f"{s} 母题族未有效聚合: {top}")
            self.assertGreaterEqual(top["comp_count"], 1, f"{s} Top1 应包含综合大题: {top}")

    def test_syllabus_tree_clean(self):
        sy = json.loads((DATA / "syllabus_tree.json").read_text(encoding="utf-8"))
        self.assertEqual(sy["total_chapters"], 26)
        self.assertEqual(sy["total_sections"], 106)
        self.assertNotIn("bilibili", json.dumps(sy))

    def test_thu826_announcements_and_missing_empty(self):
        t = json.loads((DATA / "thu826_index.json").read_text(encoding="utf-8"))
        anns = t["official_status"]["official_announcements"]
        self.assertEqual(len(anns), 4)
        for a in anns:
            self.assertTrue(a["url"].startswith("https://"))
            self.assertRegex(a["date"], r"^2026-\d{2}-\d{2}$")
        complete = 0
        for y, meta in t["years"].items():
            if meta["status"] == "missing":
                self.assertEqual(meta["items"], [], f"{y} 为 missing 但包含 items")
                self.assertEqual(meta["item_count"], 0)
            else:
                self.assertGreater(len(meta["items"]), 0)
                complete += 1
        self.assertEqual(complete, 9)

    def test_muse_prompt_length(self):
        txt = (ROOT / "muse-prompt.md").read_text(encoding="utf-8")
        self.assertLessEqual(len(txt), 8000, f"muse-prompt.md 超过 8000 字符: {len(txt)}")


class TestCalcGolden(unittest.TestCase):
    def test_ieee754_both_directions(self):
        d1 = json.loads(run_cli("calc", "ieee754", "-27.625", "--json"))
        self.assertEqual(d1["hex"], "0xC1DD0000")
        d2 = json.loads(run_cli("calc", "ieee754", "0xC1DD0000", "--json"))
        self.assertEqual(float(d2["decimal"]), -27.625)
        d3 = json.loads(run_cli("calc", "ieee754", "0x00000001", "--json"))
        self.assertIn("非规格化", d3["kind"])
        self.assertEqual(d3["exp_unbiased"], -126)

    def test_complement(self):
        c = json.loads(run_cli("calc", "complement", "-5", "--bits", "8", "--json"))
        self.assertEqual(c["twos_bin"], "11111011")
        self.assertEqual(c["twos_hex"], "0xFB")
        self.assertEqual(c["sign_mag"], "10000101")
        self.assertEqual(c["excess_hex"], "0x7B")

    def test_cache(self):
        c = json.loads(run_cli("calc", "cache", "--addr-bits", "32", "--cache-kb", "32", "--block-b", "64", "--ways", "8", "--write-back", "--lru", "--json"))
        self.assertEqual(c["lines_total"], 512)
        self.assertEqual(c["sets"], 64)
        self.assertEqual((c["tag_bits"], c["index_bits"], c["offset_bits"]), (20, 6, 6))
        self.assertEqual(c["ctrl_bits_per_line"], 1 + 1 + 3 + 20)

    def test_page(self):
        p = json.loads(run_cli("calc", "page", "--va-bits", "32", "--pa-bits", "32", "--page-kb", "4", "--pte-b", "4", "--json"))
        self.assertEqual(p["offset_bits"], 12)
        self.assertEqual(p["recommended_levels"], 2)
        self.assertEqual(p["level_bit_split"], [10, 10])
        self.assertEqual(p["single_table_mb"], 4.0)

    def test_subnet_vlsm_and_aggregate(self):
        s = json.loads(run_cli("calc", "subnet", "192.168.1.0/24", "--hosts", "100,50,20", "--json"))
        self.assertEqual(s["vlsm_plan"][0]["subnet"], "192.168.1.0/25")
        self.assertEqual(s["vlsm_plan"][1]["subnet"], "192.168.1.128/26")
        self.assertEqual(s["vlsm_plan"][2]["subnet"], "192.168.1.192/27")
        a = json.loads(run_cli("calc", "aggregate", "192.168.0.0/24", "192.168.1.0/24", "--json"))
        self.assertEqual(a["supernet"], "192.168.0.0/23")
        self.assertTrue(a["exact_fit"])

    def test_fragment_and_nested_fragment(self):
        f = json.loads(run_cli("calc", "fragment", "--total-len", "3820", "--mtu", "1420", "--json"))
        self.assertEqual(f["count"], 3)
        self.assertEqual([x["offset_8b"] for x in f["fragments"]], [0, 175, 350])
        self.assertEqual([x["mf"] for x in f["fragments"]], [1, 1, 0])
        # 二次分片 orig_mf=1
        f2 = json.loads(run_cli("calc", "fragment", "--total-len", "1420", "--mtu", "800", "--base-offset", "1400", "--orig-mf", "1", "--json"))
        self.assertTrue(all(x["mf"] == 1 for x in f2["fragments"]))

    def test_crc_hamming_kmp(self):
        cr = json.loads(run_cli("calc", "crc", "1011001", "1101", "--json"))
        self.assertTrue(cr["valid"])
        self.assertEqual(len(cr["fcs"]), 3)
        hm = json.loads(run_cli("calc", "hamming", "1011", "--json"))
        self.assertEqual((hm["k"], hm["r"], hm["total_len"]), (4, 3, 7))
        k0 = json.loads(run_cli("calc", "kmp", "ababa", "--json"))
        self.assertEqual(k0["next"], [-1, 0, 0, 1, 2])
        k1 = json.loads(run_cli("calc", "kmp", "ababa", "--one-based", "--json"))
        self.assertEqual(k1["next"], [0, 1, 1, 2, 3])


class TestCLI(unittest.TestCase):
    def test_all_json_subcommands(self):
        with tempfile.TemporaryDirectory() as td:
            env = {"CS408_PROGRESS_FILE": str(Path(td) / "progress.json")}
            cmds = [
                ("topic", "Cache", "--json"),
                ("trend", "--subject", "os", "--sort", "score", "--top", "10", "--json"),
                ("trend", "--sort", "years", "--top", "5", "--json"),
                ("year", "2021", "--json"),
                ("year", "2024", "--json"),
                ("year", "2026", "--json"),
                ("year", "2027", "--json"),
                ("plan", "--days", "30", "--level", "2", "--json"),
                ("drill", "PV", "--json"),
                ("locate", "TLB", "--json"),
                ("cross", "虚存", "--json"),
                ("log", "Cache 映射", "--result", "wrong", "--subject", "co", "--reason", "unit", "--json"),
                ("log", "PV 同步", "--result", "right", "--subject", "os", "--json"),
                ("stats", "--json"),
                ("review", "--json"),
                ("daily", "--compact", "--json"),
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
            y2026 = json.loads(run_cli("year", "2026", "--json", env=env))
            self.assertEqual((y2026["status"], y2026["count"], y2026["total_score"]), ("complete", 47, 150))
            st = json.loads(run_cli("stats", "--json", env=env))
            self.assertEqual(st["reasons"]["unit"], 1)
            self.assertEqual(st["total_topics"], 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
