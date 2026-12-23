#!/usr/bin/env python3
"""cs408-muse CLI：408 统考与清华 826 考点检索、趋势、排期、真题定位与间隔重复错题本（纯标准库）。"""
import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
PROGRESS_FILE = Path(os.environ.get("CS408_PROGRESS_FILE", str(Path.home() / ".cs408-muse" / "progress.json")))

SUBJECT_NAMES = {
    "ds": "数据结构",
    "co": "计算机组成原理",
    "os": "操作系统",
    "cn": "计算机网络",
}

SUBJECT_CARDS = {
    "ds": "references/ds.md",
    "co": "references/co.md",
    "os": "references/os.md",
    "cn": "references/cn.md",
}

# 间隔重复天数阶梯
SR_INTERVALS = [1, 3, 7, 14, 30]


def load_json(name: str):
    with open(DATA_DIR / name, encoding="utf-8") as f:
        return json.load(f)


def load_progress():
    if not PROGRESS_FILE.exists():
        return {"items": {}}
    try:
        return json.loads(PROGRESS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {"items": {}}


def save_progress(prog):
    PROGRESS_FILE.parent.mkdir(parents=True, exist_ok=True)
    PROGRESS_FILE.write_text(json.dumps(prog, ensure_ascii=False, indent=2), encoding="utf-8")


def emit(data, as_json: bool, text_lines: list[str]):
    if as_json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print("\n".join(text_lines))


def match_kw(kw: str, *fields) -> bool:
    k = kw.strip().lower()
    if not k:
        return True
    return any(k in str(v).lower() for v in fields if v)


def cmd_topic(args):
    idx = load_json("real_exam_index.json")
    freq = load_json("topic_frequency.json")
    kw = args.keyword

    hits = [
        it for it in idx["items"]
        if match_kw(kw, it.get("topic"), it.get("wangdao_chapter"), it.get("wangdao_section"), it.get("pattern", ""))
    ]
    freq_hits = []
    for subj, rows in freq["subjects"].items():
        for r in rows:
            if match_kw(kw, r["topic"], " ".join(r["chapters"]), " ".join(r["sections"])):
                freq_hits.append({**r, "subject": subj})
    freq_hits.sort(key=lambda r: (-r["count"], -r["total_score"]))

    subjects = sorted({h["subject"] for h in hits})
    cards = [SUBJECT_CARDS[s] for s in subjects]
    if hits:
        cards.append("references/formulas.md")
        cards.append("references/traps.md")

    payload = {
        "keyword": kw,
        "match_count": len(hits),
        "subjects": subjects,
        "knowledge_cards": cards,
        "years": sorted({h["year"] for h in hits}),
        "refs": [f"{h['year']}-Q{h['no']}" for h in sorted(hits, key=lambda x: (x["year"], x["no"]))],
        "topic_summary": freq_hits[:15],
        "items": hits[:30],
    }

    lines = [f"关键词「{kw}」共命中 {len(hits)} 道 408 真题记录（2018–2025 + 2027）："]
    if cards:
        lines.append("推荐知识卡：" + "、".join(cards))
    if payload["refs"]:
        lines.append("真题定位：" + ", ".join(payload["refs"][:25]) + (" ..." if len(payload["refs"]) > 25 else ""))
    if freq_hits:
        lines.append("高频归并：")
        for r in freq_hits[:10]:
            yrs = ",".join(str(y) for y in r["years"])
            lines.append(f"- [{SUBJECT_NAMES[r['subject']]}] {r['topic']}：{r['count']} 题 / {r['total_score']} 分（{yrs}）")
    if not hits:
        lines.append("未命中 408 正式索引，可尝试更短关键词或运行 `thu826 topics` 查询清华 826。")
    emit(payload, args.json, lines)


def cmd_trend(args):
    freq = load_json("topic_frequency.json")
    subjects = [args.subject] if args.subject else ["ds", "co", "os", "cn"]
    rows = []
    for s in subjects:
        for r in freq["subjects"][s]:
            rows.append({**r, "subject": s})
    if args.sort == "score":
        rows.sort(key=lambda r: (-r["total_score"], -r["count"], r["topic"]))
    else:
        rows.sort(key=lambda r: (-r["count"], -r["total_score"], r["topic"]))
    top = rows[: args.top]

    payload = {
        "subject": args.subject or "all",
        "sort": args.sort,
        "top": args.top,
        "note": freq["note"],
        "results": top,
    }
    lines = [f"408 真题高频考点 Top {len(top)}（范围：{payload['subject']}，排序：{args.sort}）"]
    lines.append(f"口径：{freq['note']}")
    for i, r in enumerate(top, 1):
        yrs = ",".join(str(y) for y in r["years"])
        lines.append(f"{i:2d}. [{r['subject'].upper()}] {r['topic']} — {r['count']} 题 / {r['total_score']} 分 ({yrs})")
    emit(payload, args.json, lines)


def cmd_year(args):
    idx = load_json("real_exam_index.json")
    y = str(args.year)
    if y in idx.get("missing_or_partial_years", {}):
        info = idx["missing_or_partial_years"][y]
        payload = {"year": args.year, **info, "items": []}
        lines = [f"{y} 年 408 真题状态：{info['status']}", info["note"]]
        for c in info.get("unverified_clues", []):
            lines.append(f"- 待核线索 Q{c['no']} [{c['subject'].upper()}]：{c['topic']}")
        emit(payload, args.json, lines)
        return

    items = [it for it in idx["items"] if it["year"] == args.year]
    if not items:
        payload = {"year": args.year, "status": "out_of_scope", "items": [], "available_years": idx["complete_years"]}
        emit(payload, args.json, [f"未收录 {y} 年数据。已收录完整年：{idx['complete_years']}"])
        return

    items.sort(key=lambda x: x["no"])
    by_subj = {}
    for it in items:
        b = by_subj.setdefault(it["subject"], {"count": 0, "score": 0})
        b["count"] += 1
        b["score"] += it["score"]
    ys = idx["year_summary"].get(y, {})
    payload = {
        "year": args.year,
        "status": "complete",
        "count": len(items),
        "total_score": sum(it["score"] for it in items),
        "note": ys.get("note", ""),
        "by_subject": by_subj,
        "items": items,
    }
    lines = [f"{y} 年 408 真题考点分布（{payload['count']} 题 / {payload['total_score']} 分）"]
    if payload["note"]:
        lines.append(f"说明：{payload['note']}")
    lines.append("分科统计：" + "，".join(f"{SUBJECT_NAMES[s]} {v['count']}题/{v['score']}分" for s, v in by_subj.items()))
    for it in items:
        extra = f" | 考法：{it['pattern']}" if it.get("pattern") else ""
        lines.append(f"Q{it['no']:02d} [{it['subject'].upper()}/{it['score']}分] {it['topic']} ({it['wangdao_section']}){extra}")
    emit(payload, args.json, lines)


def cmd_plan(args):
    days = max(1, args.days)
    level = min(3, max(0, args.level))
    freq = load_json("topic_frequency.json")
    # 收集并按“综合权重 = 累计分值 + 题次*4”排序
    pool = []
    for s in ("ds", "co", "os", "cn"):
        for r in freq["subjects"][s]:
            weight = r["total_score"] + r["count"] * 4
            pool.append({
                "subject": s,
                "topic": r["topic"],
                "chapter": r["chapters"][0] if r["chapters"] else "",
                "weight": weight,
                "count": r["count"],
                "total_score": r["total_score"],
                "refs": r["refs"][:4],
            })
    pool.sort(key=lambda x: (-x["weight"], -x["count"], x["topic"]))

    # 按基础水平确定任务密度与收尾模考占比
    per_day = {0: 2, 1: 3, 2: 3, 3: 4}[level]
    mock_days = max(1, round(days * {0: 0.10, 1: 0.15, 2: 0.25, 3: 0.35}[level]))
    study_days = max(1, days - mock_days)

    # 选出能排进 study_days 的核心考点
    needed = min(len(pool), study_days * per_day)
    selected = pool[:needed]
    schedule = []
    idx_p = 0
    for d in range(1, study_days + 1):
        day_items = selected[idx_p : idx_p + per_day]
        idx_p += per_day
        if not day_items:
            phase = "错题回炉与知识卡复盘"
        else:
            phase = "基础理解与章节选择" if level <= 1 and d <= study_days * 0.6 else "综合大题与真题强化"
        schedule.append({
            "day": d,
            "phase": phase,
            "tasks": day_items,
        })
    years_for_mock = [2027, 2025, 2024, 2023, 2022, 2021, 2020, 2019, 2018]
    for k in range(mock_days):
        y = years_for_mock[k % len(years_for_mock)]
        schedule.append({
            "day": study_days + k + 1,
            "phase": "闭卷模考与复盘",
            "tasks": [{"subject": "all", "topic": f"{y} 年 408 真题限时 180 分钟模考与错题登记", "chapter": "整卷", "weight": 0, "refs": [f"{y}-ALL"]}],
        })

    payload = {
        "days": days,
        "level": level,
        "level_desc": {0: "零基础", 1: "一轮在读", 2: "强化阶段", 3: "冲刺拔高"}[level],
        "study_days": study_days,
        "mock_days": mock_days,
        "topics_per_day": per_day,
        "schedule": schedule,
    }
    lines = [f"408 动态复习日程（共 {days} 天 · 基础等级 {level}-{payload['level_desc']} · 每日 {per_day} 考点 · 尾段 {mock_days} 天模考）"]
    for row in schedule[: min(len(schedule), 30)]:
        ts = "；".join(f"[{t['subject'].upper()}] {t['topic']}" for t in row["tasks"])
        lines.append(f"Day {row['day']:02d} ({row['phase']})：{ts}")
    if len(schedule) > 30:
        lines.append(f"... 其余 {len(schedule)-30} 天请加 --json 查看完整计划")
    emit(payload, args.json, lines)


def cmd_drill(args):
    idx = load_json("real_exam_index.json")
    t826 = load_json("thu826_index.json")
    kw = args.keyword

    hits = [
        it for it in idx["items"]
        if match_kw(kw, it.get("topic"), it.get("wangdao_chapter"), it.get("wangdao_section"), it.get("pattern", ""))
    ]
    hits.sort(key=lambda x: (-x["year"], x["no"]))

    wd_locs = sorted({(h["subject"], h["wangdao_chapter"], h["wangdao_section"]) for h in hits})
    t_hits = []
    for y, meta in t826["years"].items():
        if meta["status"] == "missing":
            continue
        for it in meta["items"]:
            if match_kw(kw, it.get("topic"), it.get("pattern", "")):
                t_hits.append({"year": int(y), "exam_code": meta["exam_code"], "label": it["label"], "subject": it["subject"], "topic": it["topic"]})

    payload = {
        "keyword": kw,
        "policy": "仅定位真实真题年份/题号与王道章节，绝不生成模拟题。",
        "real_408_refs": [
            {
                "ref": f"{h['year']}-Q{h['no']}",
                "subject": h["subject"],
                "type": h["type"],
                "score": h["score"],
                "topic": h["topic"],
                "wangdao_section": h["wangdao_section"],
            }
            for h in hits[:25]
        ],
        "wangdao_locations": [{"subject": s, "chapter": c, "section": sec} for s, c, sec in wd_locs[:15]],
        "thu826_related": t_hits[:10],
    }

    lines = [f"定向训练指引「{kw}」（零假题模式：仅列真实出处）"]
    lines.append(f"1. 408 真题（命中 {len(hits)} 题）：")
    for r in payload["real_408_refs"][:15]:
        lines.append(f"   - {r['ref']} [{r['subject'].upper()}/{r['score']}分] {r['topic']}")
    lines.append("2. 王道 2027 对应章节：")
    for w in payload["wangdao_locations"][:10]:
        lines.append(f"   - {SUBJECT_NAMES[w['subject']]} {w['chapter']} / {w['section']}")
    if t_hits:
        lines.append("3. 清华 912/826 拔高关联：")
        for t in t_hits[:6]:
            lines.append(f"   - {t['year']}({t['exam_code']}) {t['label']}：{t['topic']}")
    lines.append("提示：请翻阅正版真题/王道对应页独立作答，再把答案思路发来复盘。")
    emit(payload, args.json, lines)


def cmd_log(args):
    prog = load_progress()
    today = dt.date.today()
    topic = args.topic.strip()
    rec = prog["items"].get(topic, {
        "topic": topic,
        "box": 0,
        "right": 0,
        "wrong": 0,
        "last_result": None,
        "last_date": None,
        "next_review": today.isoformat(),
    })
    if args.result == "right":
        rec["right"] += 1
        rec["box"] = min(len(SR_INTERVALS) - 1, rec["box"] + 1)
    else:
        rec["wrong"] += 1
        rec["box"] = 0
    interval = SR_INTERVALS[rec["box"]]
    rec["last_result"] = args.result
    rec["last_date"] = today.isoformat()
    rec["next_review"] = (today + dt.timedelta(days=interval)).isoformat()
    prog["items"][topic] = rec
    save_progress(prog)

    payload = {"saved_to": str(PROGRESS_FILE), "record": rec, "next_interval_days": interval}
    emit(payload, args.json, [
        f"已记录：{topic} → {args.result}（累计 对{rec['right']}/错{rec['wrong']}，盒子 {rec['box']}，下次复习 {rec['next_review']}，间隔 {interval} 天）"
    ])


def cmd_review(args):
    prog = load_progress()
    today = dt.date.today().isoformat()
    all_items = list(prog["items"].values())
    due = [r for r in all_items if r.get("next_review", "9999-99-99") <= today]
    due.sort(key=lambda r: (r["next_review"], -r["wrong"]))
    upcoming = [r for r in all_items if r.get("next_review", "9999-99-99") > today]
    upcoming.sort(key=lambda r: r["next_review"])

    payload = {
        "today": today,
        "total_logged": len(all_items),
        "due_count": len(due),
        "due": due,
        "upcoming": upcoming[:10],
    }
    lines = [f"间隔重复复盘清单（{today}，已登记 {len(all_items)} 项，到期 {len(due)} 项）"]
    if due:
        for r in due:
            lines.append(f"- [到期] {r['topic']}（错{r['wrong']}/对{r['right']}，上次 {r['last_date']}）")
    else:
        lines.append("今天没有到期错题。")
    if upcoming:
        lines.append("即将到期：")
        for r in upcoming[:5]:
            lines.append(f"- {r['next_review']}：{r['topic']}")
    emit(payload, args.json, lines)


def cmd_thu826(args):
    t = load_json("thu826_index.json")
    sub = args.subcommand

    if sub == "status":
        yr_stat = {y: {"exam_code": v["exam_code"], "status": v["status"], "item_count": v["item_count"]} for y, v in t["years"].items()}
        payload = {
            "official_status": t["official_status"],
            "exam_code_history": t["exam_code_history"],
            "years": yr_stat,
            "sources": t["sources"],
        }
        lines = [
            "清华 826（原 912）官方现状与代码历史：",
            f"- 2027 招生年度最新代码：{t['official_status']['latest_code_2027']}（原 {t['official_status']['adjusted_from']}）",
            f"- 公告时间窗口：{t['official_status']['announced_around']}",
            "- 涉及院系：" + "；".join(t["official_status"]["affected_units"]),
            f"- 2028 状态：{t['official_status']['status_2028']}",
            "- 核验说明：" + t["official_status"]["verification_note"],
            "代码演进：",
        ]
        for h in t["exam_code_history"]:
            lines.append(f"  * {h['period']}：{h['code']} — {h['name']}")
        lines.append("真题元数据覆盖：" + ", ".join(f"{y}({v['exam_code']}:{v['status']})" for y, v in sorted(yr_stat.items())))
        emit(payload, args.json, lines)

    elif sub == "year":
        y = str(args.year)
        if y not in t["years"]:
            emit({"year": args.year, "status": "out_of_scope", "items": []}, args.json, [f"未收录清华 {y} 年数据（收录范围 2017–2026）。"])
            return
        meta = t["years"][y]
        payload = {"year": args.year, **meta}
        lines = [f"清华 {y} 年（代码 {meta['exam_code']} · 状态 {meta['status']} · {meta['item_count']} 条）"]
        lines.append(f"说明：{meta['note']}")
        for it in meta["items"]:
            sc = f"/{it['score']}分" if "score" in it else ""
            lines.append(f"- {it['label']} [{it['subject'].upper()}{sc}/{it['confidence']}] {it['topic']}：{it['pattern']}")
        emit(payload, args.json, lines)

    elif sub == "topics":
        counts = {}
        for y, meta in t["years"].items():
            if meta["status"] == "missing":
                continue
            for it in meta["items"]:
                if args.subject and it["subject"] != args.subject:
                    continue
                if it["confidence"] == "unverified":
                    continue
                k = (it["subject"], it["topic"])
                b = counts.setdefault(k, {"subject": it["subject"], "topic": it["topic"], "count": 0, "years": []})
                b["count"] += 1
                b["years"].append(int(y))
        rows = sorted(counts.values(), key=lambda r: (-r["count"], r["subject"], r["topic"]))
        # 同时提取跨年高频主题词
        kw_list = ["伸展树", "Splay", "左式堆", "红黑树", "AVL", "逆波兰", "KMP", "BM", "SkipList", "平方探测", "卡特兰", "流水线", "旁路", "转发", "Cache", "RAID", "海明", "IEEE", "分支预测", "uCore", "RISC-V", "页表", "Belady", "信号量", "PV", "银行家", "子网", "VLSM", "TCP", "HTTP", "QUIC", "BBR", "令牌桶", "ARP", "GBN", "SR"]
        theme_hits = []
        for kw in kw_list:
            yrs = set()
            subjs = set()
            for y, meta in t["years"].items():
                if meta["status"] == "missing":
                    continue
                for it in meta["items"]:
                    if args.subject and it["subject"] != args.subject:
                        continue
                    if it["confidence"] == "unverified":
                        continue
                    if kw.lower() in (it["topic"] + " " + it["pattern"]).lower():
                        yrs.add(int(y))
                        subjs.add(it["subject"])
            if yrs:
                theme_hits.append({"theme": kw, "year_count": len(yrs), "years": sorted(yrs), "subjects": sorted(subjs)})
        theme_hits.sort(key=lambda r: (-r["year_count"], r["theme"]))

        payload = {"subject": args.subject or "all", "recurring_themes": theme_hits[:20], "entries": rows[:25]}
        lines = [f"清华 912/826 高频主题（仅计已核验 2017–2025，范围：{payload['subject']}）"]
        for th in theme_hits[:15]:
            lines.append(f"- {th['theme']}：出现 {th['year_count']} 年 {th['years']}")
        emit(payload, args.json, lines)

    elif sub == "compare":
        freq408 = load_json("topic_frequency.json")
        s826 = t["official_status"]["subject_score_split_826"]
        s408 = t["official_status"]["subject_score_split_408"]
        common_kws = ["AVL", "红黑树", "哈夫曼", "KMP", "散列", "IEEE 754", "海明", "Cache", "流水线", "页表", "Belady", "信号量", "银行家", "死锁", "磁盘", "RAID", "CSMA/CD", "子网", "GBN", "SR", "ARP", "TCP", "DNS", "HTTP"]
        shared = []
        for kw in common_kws:
            y826 = sorted({
                int(y) for y, meta in t["years"].items() if meta["status"] != "missing"
                for it in meta["items"] if it["confidence"] != "unverified" and kw.lower() in (it["topic"] + " " + it["pattern"]).lower()
            })
            c408 = sum(
                r["count"] for rows in freq408["subjects"].values() for r in rows
                if kw.lower() in r["topic"].lower()
            )
            if y826 and c408:
                shared.append({"theme": kw, "thu_years": y826, "thu_year_count": len(y826), "cs408_item_count": c408})
        shared.sort(key=lambda r: (-(r["thu_year_count"] + r["cs408_item_count"]), r["theme"]))
        payload = {
            "score_split_826": s826,
            "score_split_408": s408,
            "diff": {k: s826[k] - s408[k] for k in ("ds", "co", "os", "cn")},
            "shared_high_freq_themes": shared,
            "thu_unique_extras": [
                "DS：Splay 伸展树、左式堆、SkipList、BM/KR 串匹配、算法正确性严格证明",
                "CO：MIPS/RISC-V 延迟锁存器核算、1/2 位饱和分支预测、FTL 闪存粒度",
                "OS：uCore/rCore 内核代码阅读、Stride 调度溢出、反置页表、Dekker 软件互斥",
                "CN：HTTP/2 多路复用、QUIC、TCP Cubic/BBR、令牌桶流量整形、OSPF/BGP 扩展性",
            ],
        }
        lines = [
            "清华 826（原 912）与统考 408 对比（满分均为 150）：",
            f"- DS：826 {s826['ds']} 分 vs 408 {s408['ds']} 分（差 {payload['diff']['ds']:+d}）",
            f"- CO：826 {s826['co']} 分 vs 408 {s408['co']} 分（差 {payload['diff']['co']:+d}）",
            f"- OS：826 {s826['os']} 分 vs 408 {s408['os']} 分（差 {payload['diff']['os']:+d}）",
            f"- CN：826 {s826['cn']} 分 vs 408 {s408['cn']} 分（差 {payload['diff']['cn']:+d}）",
            "双科共同高频：",
        ]
        for sh in shared[:12]:
            lines.append(f"- {sh['theme']}：408 命中 {sh['cs408_item_count']} 题 | 清华出现 {sh['thu_year_count']} 年")
        emit(payload, args.json, lines)


def build_parser():
    p = argparse.ArgumentParser(description="cs408-muse 考研 408 + 清华 826 CLI")
    sub = p.add_subparsers(dest="command", required=True)

    sp = sub.add_parser("topic", help="查询考点知识卡位置与历年题号")
    sp.add_argument("keyword")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_topic)

    sp = sub.add_parser("trend", help="查看 408 高频考点排行")
    sp.add_argument("--subject", choices=["ds", "co", "os", "cn"])
    sp.add_argument("--top", type=int, default=20)
    sp.add_argument("--sort", choices=["count", "score"], default="count")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_trend)

    sp = sub.add_parser("year", help="查看指定年份 408 考点分布")
    sp.add_argument("year", type=int)
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_year)

    sp = sub.add_parser("plan", help="按考点权重与剩余天数生成复习日程")
    sp.add_argument("--days", type=int, required=True)
    sp.add_argument("--level", type=int, default=1, choices=[0, 1, 2, 3])
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_plan)

    sp = sub.add_parser("drill", help="定位真实真题年份/题号与王道章节（不生成假题）")
    sp.add_argument("keyword")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_drill)

    sp = sub.add_parser("log", help="登记考点正误进度（写入 ~/.cs408-muse/progress.json）")
    sp.add_argument("topic")
    sp.add_argument("--result", choices=["right", "wrong"], required=True)
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_log)

    sp = sub.add_parser("review", help="查看今日间隔重复到期错题")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_review)

    sp = sub.add_parser("thu826", help="清华 826（原 912）专题查询")
    tsub = sp.add_subparsers(dest="subcommand", required=True)

    ts = tsub.add_parser("status", help="查看官方现状与代码历史")
    ts.add_argument("--json", action="store_true")
    ts.set_defaults(func=cmd_thu826)

    ts = tsub.add_parser("year", help="列出某年清华 912/826 考点")
    ts.add_argument("year", type=int)
    ts.add_argument("--json", action="store_true")
    ts.set_defaults(func=cmd_thu826)

    ts = tsub.add_parser("topics", help="统计清华 912/826 高频主题")
    ts.add_argument("--subject", choices=["ds", "co", "os", "cn"])
    ts.add_argument("--json", action="store_true")
    ts.set_defaults(func=cmd_thu826)

    ts = tsub.add_parser("compare", help="对比清华 826 与统考 408")
    ts.add_argument("--json", action="store_true")
    ts.set_defaults(func=cmd_thu826)

    return p


def main():
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
