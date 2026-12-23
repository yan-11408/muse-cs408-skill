#!/usr/bin/env python3
"""cs408-muse v2.0 CLI：408 统考 + 清华 826 检索、母题趋势、零误差验算、四维定位、跨科串联、动态排期与错题复盘（纯 Python 3 标准库）。"""
import argparse
import datetime as dt
import ipaddress
import json
import math
import os
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
PROGRESS_FILE = Path(os.environ.get("CS408_PROGRESS_FILE", str(Path.home() / ".cs408-muse" / "progress.json")))

SUBJECT_NAMES = {"ds": "数据结构", "co": "计算机组成原理", "os": "操作系统", "cn": "计算机网络"}
SUBJECT_CARDS = {
    "ds": "references/ds.md",
    "co": "references/co.md",
    "os": "references/os.md",
    "cn": "references/cn.md",
}
REASON_NAMES = {
    "concept": "概念盲区",
    "unit": "单位/进制错",
    "boundary": "边界漏判",
    "careless": "审题/粗心",
}
SR_INTERVALS = [1, 3, 7, 14, 30]

# 四本经典教材章节映射（供 locate 一站式溯源）
TEXTBOOK_MAP = {
    ("ds", "1"): "严蔚敏第 3/2 版 第 1 章 绪论",
    ("ds", "2"): "严蔚敏第 3/2 版 第 2 章 线性表",
    ("ds", "3"): "严蔚敏第 3/2 版 第 3 章 栈和队列（数组矩阵见第 4 章 4.4）",
    ("ds", "4"): "严蔚敏第 3/2 版 第 4 章 4.1–4.3 串",
    ("ds", "5"): "严蔚敏第 3/2 版 第 5 章 树和二叉树（并查集以考纲/王道补）",
    ("ds", "6"): "严蔚敏第 3/2 版 第 6 章 图",
    ("ds", "7"): "严蔚敏第 3/2 版 第 7 章 查找（红黑树以考纲/王道补）",
    ("ds", "8"): "严蔚敏第 3/2 版 第 8 章 排序（外排/计数排序以考纲/王道补）",
    ("co", "1"): "唐朔飞第 3 版 第 1 章 计算机系统概论（第 2 章发展史可略）",
    ("co", "2"): "唐朔飞第 3 版 第 6 章 计算机的运算方法（校验码另补）",
    ("co", "3"): "唐朔飞第 3 版 第 4 章 存储器（虚存 TLB 联动建议补袁春风）",
    ("co", "4"): "唐朔飞第 3 版 第 7 章 指令系统（机器级代码/栈帧补袁春风）",
    ("co", "5"): "唐朔飞第 3 版 第 8–10 章 CPU/控制单元（中断硬件参见 5.4）",
    ("co", "6"): "唐朔飞第 3 版 第 3 章 系统总线",
    ("co", "7"): "唐朔飞第 3 版 第 5 章 输入输出系统",
    ("os", "1"): "汤小丹第 4 版 第 1 章 + 9.3 / 慕课版 第 1 章",
    ("os", "2"): "汤小丹第 4 版 第 2–3 章 / 慕课版 第 2–4 章",
    ("os", "3"): "汤小丹第 4 版 第 4–5 章 / 慕课版 第 5–6 章",
    ("os", "4"): "汤小丹第 4 版 第 7–8 章 / 慕课版 第 8–9 章",
    ("os", "5"): "汤小丹第 4 版 第 6、8 章 / 慕课版 第 7、9 章",
    ("cn", "1"): "谢希仁第 9/8 版 第 1 章 概述",
    ("cn", "2"): "谢希仁第 9/8 版 第 2 章 物理层",
    ("cn", "3"): "谢希仁第 9/8 版 第 3 章 数据链路层 + 第 9 章 9.1(802.11)",
    ("cn", "4"): "谢希仁第 9/8 版 第 4 章 网络层 + 6.6(DHCP) + 9.4(移动 IP)",
    ("cn", "5"): "谢希仁第 9/8 版 第 5 章 运输层",
    ("cn", "6"): "谢希仁第 9/8 版 第 6 章 应用层",
}

CROSS_CHAINS = [
    {
        "id": "vm-cache-tlb",
        "title": "虚拟地址 → TLB/页表 → 物理地址 → Cache → 磁盘",
        "subjects": ["co", "os"],
        "sections": ["CO 3.5/3.6", "OS 3.1/3.2"],
        "keywords": ["tlb", "页表", "cache", "虚存", "虚拟", "缺页", "mmu", "自映射", "抖动"],
        "refs": ["2018-Q43", "2018-Q46", "2019-Q44", "2020-Q44", "2020-Q45", "2021-Q44", "2023-Q43", "2023-Q44", "2024-Q45", "2025-Q43", "2026-Q19", "2026-Q28", "2027-Q43", "2027-Q45"],
        "flow": "CPU 发 VA → MMU 查 TLB → 缺失查 CR3/satp 多级页表 → P=0 缺页中断交 OS 调盘并重执原指令 → 得 PA 查硬件 Cache → 缺失访 DRAM",
        "pitfall": "不可能出现「TLB 命中但页表缺失」或「页表缺失但物理标签 Cache 命中」；切进程换 CR3，同进程切线程不换。",
    },
    {
        "id": "trap-interrupt",
        "title": "异常 / 中断 / 系统调用与双态切换",
        "subjects": ["co", "os"],
        "sections": ["CO 5.5/7.3", "OS 1.3/5.1–5.2"],
        "keywords": ["中断", "异常", "系统调用", "trap", "fault", "特权", "双态", "微内核", "驱动"],
        "refs": ["2018-Q44", "2021-Q45", "2023-Q45", "2026-Q21", "2026-Q22", "2026-Q24", "2026-Q32", "2027-Q21", "2027-Q24", "2027-Q25", "2027-Q32", "2027-Q44"],
        "flow": "用户陷入(非特权)/故障/外中断 → 硬件隐指令(关中断/保 PC+PSW/引向量切核心态) → 软件 ISR 存通用寄存器处理并唤醒 → iret/sret 返回用户态",
        "pitfall": "Fault 回到出错本指令重试；Trap 与外中断回下一条指令；微内核单次服务常 4 次模式切换。",
    },
    {
        "id": "c-lifecycle-stack",
        "title": "C 程序构建 → 进程地址空间 → 过程调用栈帧",
        "subjects": ["co", "os", "ds"],
        "sections": ["CO 1.2/2.1/4.3", "OS 2.1/3.1", "DS 3.1"],
        "keywords": ["编译", "汇编", "链接", "栈帧", "递归", "malloc", "地址空间", "小端", "标志位", "isa"],
        "refs": ["2019-Q43", "2020-Q43", "2023-Q43", "2024-Q43", "2024-Q44", "2025-Q44", "2025-Q45", "2027-Q12", "2027-Q14", "2027-Q15", "2027-Q18", "2027-Q19"],
        "flow": "预处理→编译→汇编(.o)→链接(可执行) → OS 映射 .text/.rodata/.data/.bss/堆(向上)/mmap/栈(向下)/内核 → call/ret 压弹返回地址",
        "pitfall": "递归空间复杂度别漏算栈帧 O(h)；区分无符号 CF 与带符号 OF/SF；小端反转字节不反转位。",
    },
    {
        "id": "url-full-stack",
        "title": "打开 URL 全栈逐跳封装与转发",
        "subjects": ["cn"],
        "sections": ["CN 3.6/3.8", "CN 4.2/4.4", "CN 5.3", "CN 6.2/6.5"],
        "keywords": ["url", "http", "dns", "dhcp", "arp", "nat", "mac", "802.11", "vlan", "tcp", "路由"],
        "refs": ["2019-Q47", "2020-Q47", "2021-Q47", "2022-Q47", "2023-Q47", "2026-Q47", "2027-Q35", "2027-Q40", "2027-Q47"],
        "flow": "DHCP 拿 IP/网关/DNS → ARP 析网关 MAC → DNS 解析域名 → TCP 三次握手 → HTTP 请求响应 → 路由器查最长前缀 TTL-1 重写 MAC(NAT 改 IP:端口) → 四次挥手",
        "pitfall": "跨网段主机只 ARP 默认网关；无 NAT 时 IP 全程不变而 MAC 逐跳变。",
    },
]

DAILY_TRAPS = [
    ("DS", "散列失败 ASL 分母", "除留余数 H(k)=k mod p 且 p<m 时，失败 ASL 分母取 p 而非总表长 m。"),
    ("DS", "AVL 删除 vs 插入旋转", "AVL 插入至多 1 次(单/双)旋转即复衡；删除可能沿祖先链连续失衡，最多 O(log n) 次旋转。"),
    ("CO", "IEEE 754 非规格化指数", "单精度 E=0 且 M!=0 时指数固定为 -126（不是 -127！），且无隐含前导 1。"),
    ("CO", "Load-Use 气泡", "经典五段流水即使实现全转发旁路，load 后紧跟使用该值的 ALU 指令仍必停 1 拍气泡。"),
    ("CO", "OF 与 CF 分工", "无符号比大小看 CF（x86 减法 CF=1 表借位）；有符号补码比大小看 SF xor OF 与 ZF。"),
    ("OS", "PV 锁序铁律", "同时申请同步资源信号量与互斥锁 mutex 时，务必先 P(同步) 再 P(mutex)，防死锁。"),
    ("OS", "不安全状态 ≠ 死锁", "银行家算法属于死锁避免而非预防；安全状态必无死锁，不安全状态只是可能死锁。"),
    ("OS", "同进程线程切换", "切换同进程内另一线程不换 CR3/页表、不刷 TLB，只切栈指针、PC 与通用寄存器。"),
    ("CN", "IPv4 DF=1 与非零片偏移", "RFC 791/6864：DF=1 只表示后续禁止再分片，不代表历史上未分过片，与 offset>0 不矛盾。"),
    ("CN", "香农公式 dB 陷阱", "题给 30 dB 须先换 S/N = 10^(30/10) = 1000 再代入 W*log2(1+S/N)，严禁直接代 30。"),
    ("CN", "TCP 序号消耗", "SYN 与 FIN 即使无数据也各占 1 个序号；纯 ACK 段不消耗序号。"),
    ("CN", "GBN vs SR 窗口上限", "GBN 发送窗 <= 2^n - 1；SR 通用条件 Wt + Wr <= 2^n（仅对称时取 <= 2^(n-1)）。"),
]


def load_json(name: str):
    with open(DATA_DIR / name, encoding="utf-8") as f:
        return json.load(f)


def load_progress():
    if not PROGRESS_FILE.exists():
        return {"items": {}}
    try:
        data = json.loads(PROGRESS_FILE.read_text(encoding="utf-8"))
        if "items" not in data:
            return {"items": {}}
        return data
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


# ======================== 检索 / 趋势 / 年份 / 排期 ========================

def cmd_topic(args):
    idx = load_json("real_exam_index.json")
    freq = load_json("topic_frequency.json")
    kw = args.keyword

    hits = [
        it for it in idx["items"]
        if match_kw(kw, it.get("canonical_topic", ""), it.get("topic"), it.get("wangdao_chapter"), it.get("wangdao_section"), it.get("pattern", ""))
    ]
    freq_hits = []
    for subj, rows in freq["subjects"].items():
        for r in rows:
            if match_kw(kw, r["topic"], " ".join(r.get("sub_topics", [])), " ".join(r["chapters"]), " ".join(r["sections"])):
                freq_hits.append({**r, "subject": subj})
    freq_hits.sort(key=lambda r: (-r["total_score"], -r["count"]))

    subjects = sorted({h["subject"] for h in hits})
    cards = [SUBJECT_CARDS[s] for s in subjects]
    if hits:
        cards += ["references/formulas.md", "references/traps.md", "references/textbook-canon-diff.md"]

    payload = {
        "keyword": kw,
        "match_count": len(hits),
        "subjects": subjects,
        "knowledge_cards": cards,
        "years": sorted({h["year"] for h in hits}),
        "refs": [f"{h['year']}-Q{h['no']}" for h in sorted(hits, key=lambda x: (x["year"], x["no"]))],
        "topic_summary": freq_hits[:12],
        "items": hits[:35],
    }

    lines = [f"关键词「{kw}」共命中 {len(hits)} 道 408 真题记录（2018–2027 整整十年）："]
    if cards:
        lines.append("推荐知识卡：" + "、".join(cards))
    if payload["refs"]:
        lines.append("真题定位：" + ", ".join(payload["refs"][:28]) + (" ..." if len(payload["refs"]) > 28 else ""))
    if freq_hits:
        lines.append("母题族归并：")
        for r in freq_hits[:8]:
            lines.append(f"- [{SUBJECT_NAMES[r['subject']]}] {r['topic']}：{r['count']} 题({r['choice_count']}选/{r['comp_count']}大) / {r['total_score']} 分 / {r.get('year_count', len(r['years']))} 年")
    if not hits:
        lines.append("未命中 408 索引，可尝试更短关键词或运行 `thu826 topics` / `locate`。")
    emit(payload, args.json, lines)


def cmd_trend(args):
    freq = load_json("topic_frequency.json")
    subjects = [args.subject] if args.subject else ["ds", "co", "os", "cn"]
    rows = [{**r, "subject": s} for s in subjects for r in freq["subjects"][s]]
    if args.sort == "count":
        rows.sort(key=lambda r: (-r["count"], -r["total_score"], r["topic"]))
    elif args.sort == "years":
        rows.sort(key=lambda r: (-r.get("year_count", len(r["years"])), -r["total_score"], -r["count"]))
    else:
        rows.sort(key=lambda r: (-r["total_score"], -r["count"], r["topic"]))
    top = rows[: args.top]

    payload = {"subject": args.subject or "all", "sort": args.sort, "top": args.top, "note": freq["note"], "results": top}
    lines = [f"408 十年高频母题族 Top {len(top)}（范围：{payload['subject']}，排序：{args.sort}）"]
    lines.append(f"口径：{freq['note']}")
    for i, r in enumerate(top, 1):
        yc = r.get("year_count", len(r["years"]))
        lines.append(f"{i:2d}. [{r['subject'].upper()}] {r['topic']} — {r['total_score']} 分 / {r['count']} 题({r['choice_count']}选/{r['comp_count']}大) / {yc} 年")
    emit(payload, args.json, lines)


def cmd_year(args):
    idx = load_json("real_exam_index.json")
    y = str(args.year)
    if y in idx.get("missing_or_partial_years", {}):
        info = idx["missing_or_partial_years"][y]
        emit({"year": args.year, **info, "items": []}, args.json, [f"{y} 年 408 状态：{info['status']}", info["note"]])
        return

    items = [it for it in idx["items"] if it["year"] == args.year]
    if not items:
        emit({"year": args.year, "status": "out_of_scope", "items": [], "available_years": idx["complete_years"]},
             args.json, [f"未收录 {y} 年数据。已收录完整年：{idx['complete_years']}"])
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
    pool = []
    for s in ("ds", "co", "os", "cn"):
        for r in freq["subjects"][s]:
            weight = r["total_score"] + r.get("year_count", len(r["years"])) * 6
            pool.append({
                "subject": s,
                "topic": r["topic"],
                "chapter": r["chapters"][0] if r["chapters"] else "",
                "weight": weight,
                "count": r["count"],
                "total_score": r["total_score"],
                "refs": r["refs"][:5],
            })
    pool.sort(key=lambda x: (-x["weight"], -x["total_score"], x["topic"]))

    per_day = {0: 1, 1: 2, 2: 2, 3: 3}[level]
    mock_days = min(10, max(1, round(days * {0: 0.12, 1: 0.18, 2: 0.28, 3: 0.35}[level])))
    study_days = max(1, days - mock_days)

    schedule = []
    idx_p = 0
    for d in range(1, study_days + 1):
        day_items = []
        for _ in range(per_day):
            if idx_p >= len(pool):
                # 轮转强化核心母题
                day_items.append(pool[idx_p % min(20, len(pool))])
            else:
                day_items.append(pool[idx_p])
            idx_p += 1
        phase = "基础筑基" if level <= 1 and d <= study_days * 0.55 else "母题攻坚与大题手写"
        schedule.append({"day": d, "phase": phase, "tasks": day_items})

    years_for_mock = list(range(2027, 2017, -1))
    for k in range(mock_days):
        y = years_for_mock[k % len(years_for_mock)]
        schedule.append({
            "day": study_days + k + 1,
            "phase": "闭卷模考与错因登记",
            "tasks": [{"subject": "all", "topic": f"{y} 年 408 真题限时 180 分钟整卷模考", "chapter": "整卷", "weight": 0, "refs": [f"{y}-ALL"]}],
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
    lines = [f"408 母题权重动态日程（共 {days} 天 · 基础 {level}-{payload['level_desc']} · 每日 {per_day} 母题 · 尾段 {mock_days} 套十年模考）"]
    for row in schedule[: min(len(schedule), 25)]:
        ts = "；".join(f"[{t['subject'].upper()}] {t['topic']}" for t in row["tasks"])
        lines.append(f"Day {row['day']:02d} ({row['phase']})：{ts}")
    if len(schedule) > 25:
        lines.append(f"... 其余 {len(schedule)-25} 天请加 --json 查看完整计划")
    emit(payload, args.json, lines)


def cmd_drill(args):
    idx = load_json("real_exam_index.json")
    t826 = load_json("thu826_index.json")
    kw = args.keyword

    hits = [
        it for it in idx["items"]
        if match_kw(kw, it.get("canonical_topic", ""), it.get("topic"), it.get("wangdao_chapter"), it.get("wangdao_section"), it.get("pattern", ""))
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
            {"ref": f"{h['year']}-Q{h['no']}", "subject": h["subject"], "type": h["type"], "score": h["score"], "canonical_topic": h.get("canonical_topic", ""), "topic": h["topic"], "wangdao_section": h["wangdao_section"]}
            for h in hits[:30]
        ],
        "wangdao_locations": [{"subject": s, "chapter": c, "section": sec} for s, c, sec in wd_locs[:15]],
        "thu826_related": t_hits[:10],
    }

    lines = [f"定向训练指引「{kw}」（零假题模式：仅列真实出处）"]
    lines.append(f"1. 408 真题（命中 {len(hits)} 题，最近优先）：")
    for r in payload["real_408_refs"][:15]:
        lines.append(f"   - {r['ref']} [{r['subject'].upper()}/{r['score']}分] {r['topic']}")
    lines.append("2. 王道 2027 对应章节：")
    for w in payload["wangdao_locations"][:10]:
        lines.append(f"   - {SUBJECT_NAMES[w['subject']]} {w['chapter']} / {w['section']}")
    if t_hits:
        lines.append("3. 清华 912/826 拔高关联：")
        for t in t_hits[:6]:
            lines.append(f"   - {t['year']}({t['exam_code']}) {t['label']}：{t['topic']}")
    emit(payload, args.json, lines)


# ======================== 四维定位 & 跨科串联 ========================

def cmd_locate(args):
    kw = args.keyword
    sy = load_json("syllabus_tree.json")
    idx = load_json("real_exam_index.json")
    t826 = load_json("thu826_index.json")

    sec_hits = []
    tb_hits = []
    seen_tb = set()
    for b in sy["books"]:
        s = b["code"]
        for c in b["chapters"]:
            ch_no = str(c["number"])
            for sec in c["sections"]:
                if match_kw(kw, sec["title"], " ".join(sec.get("topics", [])), c["title"]):
                    sec_hits.append({"subject": s, "chapter": f"第{ch_no}章 {c['title']}", "section": f"{sec['number']} {sec['title']}", "topics": sec.get("topics", [])[:6]})
                    tb = TEXTBOOK_MAP.get((s, ch_no))
                    if tb and tb not in seen_tb:
                        seen_tb.add(tb)
                        tb_hits.append({"subject": s, "textbook_ref": tb})

    r_hits = [
        it for it in idx["items"]
        if match_kw(kw, it.get("canonical_topic", ""), it.get("topic"), it.get("wangdao_section"), it.get("pattern", ""))
    ]
    r_hits.sort(key=lambda x: (-x["year"], x["no"]))

    for h in r_hits[:10]:
        m = re.search(r"第(\d+)章", h["wangdao_chapter"])
        if m:
            tb = TEXTBOOK_MAP.get((h["subject"], m.group(1)))
            if tb and tb not in seen_tb:
                seen_tb.add(tb)
                tb_hits.append({"subject": h["subject"], "textbook_ref": tb})

    t_hits = []
    for y, meta in t826["years"].items():
        if meta["status"] == "missing":
            continue
        for it in meta["items"]:
            if match_kw(kw, it.get("topic"), it.get("pattern", "")):
                t_hits.append({"year": int(y), "exam_code": meta["exam_code"], "label": it["label"], "subject": it["subject"], "topic": it["topic"]})

    subjs = sorted({h["subject"] for h in sec_hits} | {h["subject"] for h in r_hits})
    docs = [SUBJECT_CARDS[s] for s in subjs] + ["references/textbook-canon-diff.md", "references/formulas.md"]
    cross_hits = [c["id"] for c in CROSS_CHAINS if any(k in kw.lower() for k in c["keywords"]) or kw.lower() in c["title"].lower()]
    if cross_hits:
        docs.append("references/cross-subject.md")

    payload = {
        "keyword": kw,
        "wangdao_sections": sec_hits[:10],
        "textbooks": tb_hits[:8],
        "real_408_count": len(r_hits),
        "real_408_refs": [f"{h['year']}-Q{h['no']}" for h in r_hits[:20]],
        "thu826_hits": t_hits[:8],
        "cross_chains": cross_hits,
        "docs": docs,
    }
    lines = [f"四维一站式溯源「{kw}」"]
    lines.append("1. 王道 2027 章节：" + ("；".join(f"{s['subject'].upper()} {s['section']}" for s in sec_hits[:5]) if sec_hits else "无直接节名命中"))
    lines.append("2. 四本经典教材：" + ("；".join(t["textbook_ref"] for t in tb_hits[:4]) if tb_hits else "无"))
    lines.append(f"3. 408 真题（{len(r_hits)} 题）：" + (", ".join(payload["real_408_refs"][:12]) if r_hits else "无"))
    lines.append(f"4. 清华 912/826（{len(t_hits)} 条）：" + (", ".join(f"{x['year']}({x['label']})" for x in t_hits[:6]) if t_hits else "无"))
    lines.append("5. 推荐查阅：" + "、".join(docs))
    emit(payload, args.json, lines)


def cmd_cross(args):
    kw = (args.keyword or "").strip().lower()
    chains = CROSS_CHAINS
    if kw:
        chains = [c for c in CROSS_CHAINS if kw in c["title"].lower() or kw in c["flow"].lower() or any(kw in k for k in c["keywords"])]
    payload = {"keyword": kw or "all", "count": len(chains), "chains": chains, "doc": "references/cross-subject.md"}
    lines = [f"408 四大跨科压轴串联图谱（命中 {len(chains)} 条，详读 references/cross-subject.md）"]
    for c in chains:
        lines.append(f"\n[{c['id']}] {c['title']} ({' / '.join(c['sections'])})")
        lines.append(f"  数据流：{c['flow']}")
        lines.append(f"  易错点：{c['pitfall']}")
        lines.append(f"  真题：{', '.join(c['refs'])}")
    emit(payload, args.json, lines)


# ======================== 零误差计算验算引擎 ========================

def _calc_ieee754(val: str):
    if val.lower().startswith("0x"):
        u = int(val, 16)
        if not (0 <= u <= 0xFFFFFFFF):
            raise ValueError("请输入 32 位十六进制值（0x00000000–0xFFFFFFFF）")
        fval = struct.unpack(">f", struct.pack(">I", u))[0]
    else:
        fval = float(val)
        u = struct.unpack(">I", struct.pack(">f", fval))[0]
    b = f"{u:032b}"
    s = int(b[0], 2)
    e_raw = int(b[1:9], 2)
    m_raw = int(b[9:], 2)
    if e_raw == 0 and m_raw == 0:
        kind = "正零 (+0)" if s == 0 else "负零 (-0)"
        unbiased = None
    elif e_raw == 0:
        kind = "非规格化数 (Denormal)"
        unbiased = -126
    elif e_raw == 255 and m_raw == 0:
        kind = "+Infinity" if s == 0 else "-Infinity"
        unbiased = None
    elif e_raw == 255:
        kind = "qNaN" if (m_raw >> 22) else "sNaN"
        unbiased = None
    else:
        kind = "规格化数 (Normal)"
        unbiased = e_raw - 127
    return {
        "input": val,
        "decimal": str(fval),
        "hex": f"0x{u:08X}",
        "binary": f"{b[0]} {b[1:9]} {b[9:]}",
        "sign": s,
        "exp_biased": e_raw,
        "exp_bin": b[1:9],
        "exp_unbiased": unbiased,
        "mantissa_bin": b[9:],
        "mantissa_hex": f"0x{m_raw:06X}",
        "kind": kind,
    }


def _calc_complement(val: int, bits: int):
    lo, hi = -(1 << (bits - 1)), (1 << (bits - 1)) - 1
    if not (lo <= val <= hi):
        raise ValueError(f"{val} 超出 {bits} 位补码表示范围 [{lo}, {hi}]")
    mask = (1 << bits) - 1
    twos = val & mask
    if val >= 0:
        sign_mag = val
        ones = val
    else:
        mag = -val
        # 最小负数无原码/反码
        sign_mag = ((1 << (bits - 1)) | mag) if mag < (1 << (bits - 1)) else None
        ones = (twos - 1) & mask if mag < (1 << (bits - 1)) else None
    excess = (val + (1 << (bits - 1))) & mask
    hw = bits // 4
    return {
        "value": val,
        "bits": bits,
        "range": [lo, hi],
        "sign_mag": f"{sign_mag:0{bits}b}" if sign_mag is not None else "无对应表示",
        "ones": f"{ones:0{bits}b}" if ones is not None else "无对应表示",
        "twos_bin": f"{twos:0{bits}b}",
        "twos_hex": f"0x{twos:0{hw}X}",
        "excess_bin": f"{excess:0{bits}b}",
        "excess_hex": f"0x{excess:0{hw}X}",
        "excess_bias": 1 << (bits - 1),
    }


def _is_pow2(n: int) -> bool:
    return n > 0 and (n & (n - 1)) == 0


def _calc_cache(addr_bits: int, cache_kb: float, block_b: int, ways: int, write_back: bool, lru: bool):
    data_bytes = int(round(cache_kb * 1024))
    if not _is_pow2(block_b) or not _is_pow2(ways) or data_bytes % (block_b * ways) != 0:
        raise ValueError("块大小/路数须为 2 的幂，且 Cache 容量须整除 块大小×路数")
    lines_total = data_bytes // block_b
    sets = lines_total // ways
    if not _is_pow2(sets):
        raise ValueError("组数不是 2 的幂")
    offset_bits = int(math.log2(block_b))
    index_bits = int(math.log2(sets))
    tag_bits = addr_bits - index_bits - offset_bits
    if tag_bits < 0:
        raise ValueError("地址位宽不足以划分 Index 与 Offset")
    valid_bits = 1
    dirty_bits = 1 if write_back else 0
    lru_bits = (int(math.log2(ways)) if (lru and ways > 1) else 0)
    ctrl_bits_per_line = valid_bits + dirty_bits + lru_bits + tag_bits
    data_bits_per_line = block_b * 8
    total_bits = lines_total * (ctrl_bits_per_line + data_bits_per_line)
    return {
        "addr_bits": addr_bits,
        "data_bytes": data_bytes,
        "block_bytes": block_b,
        "ways": ways,
        "lines_total": lines_total,
        "sets": sets,
        "tag_bits": tag_bits,
        "index_bits": index_bits,
        "offset_bits": offset_bits,
        "valid_bits_per_line": valid_bits,
        "dirty_bits_per_line": dirty_bits,
        "lru_bits_per_line": lru_bits,
        "ctrl_bits_per_line": ctrl_bits_per_line,
        "total_bits": total_bits,
        "total_bytes": total_bits / 8,
        "overhead_bits": lines_total * ctrl_bits_per_line,
    }


def _calc_page(va_bits: int, pa_bits: int, page_kb: int, pte_b: int):
    page_b = page_kb * 1024
    if not _is_pow2(page_b) or not _is_pow2(pte_b):
        raise ValueError("页大小与表项字节须为 2 的幂")
    offset_bits = int(math.log2(page_b))
    vpn_bits = va_bits - offset_bits
    pfn_bits = pa_bits - offset_bits
    entries_per_page = page_b // pte_b
    bits_per_level = int(math.log2(entries_per_page))
    levels = math.ceil(vpn_bits / bits_per_level)
    split = []
    rem = vpn_bits
    while rem > 0:
        take = min(bits_per_level, rem)
        split.append(take)
        rem -= take
    split.reverse()
    single_table_bytes = (1 << vpn_bits) * pte_b
    return {
        "va_bits": va_bits,
        "pa_bits": pa_bits,
        "page_bytes": page_b,
        "pte_bytes": pte_b,
        "offset_bits": offset_bits,
        "vpn_bits": vpn_bits,
        "pfn_bits": pfn_bits,
        "entries_per_page": entries_per_page,
        "bits_per_level": bits_per_level,
        "recommended_levels": levels,
        "level_bit_split": split,
        "single_table_bytes": single_table_bytes,
        "single_table_mb": round(single_table_bytes / (1024 * 1024), 4),
    }


def _calc_subnet(cidr: str, hosts_list=None):
    net = ipaddress.ip_network(cidr, strict=False)
    total = net.num_addresses
    usable = max(0, total - 2) if net.prefixlen <= 30 else (2 if net.prefixlen == 31 else 1)
    first_h = str(net.network_address + 1) if net.prefixlen <= 30 else str(net.network_address)
    last_h = str(net.broadcast_address - 1) if net.prefixlen <= 30 else str(net.broadcast_address)
    res = {
        "input": cidr,
        "network": str(net.network_address),
        "prefixlen": net.prefixlen,
        "netmask": str(net.netmask),
        "broadcast": str(net.broadcast_address),
        "total_addresses": total,
        "usable_hosts": usable,
        "usable_range": f"{first_h} ~ {last_h}",
    }
    if hosts_list:
        reqs = sorted([int(x) for x in hosts_list], reverse=True)
        alloc = []
        cursor = int(net.network_address)
        end = int(net.broadcast_address) + 1
        for h in reqs:
            # 需求主机 + 网络/广播 2 个地址
            need = h + 2
            p = 32 - math.ceil(math.log2(max(2, need)))
            blk = 1 << (32 - p)
            # 对齐到块边界
            if cursor % blk != 0:
                cursor = ((cursor // blk) + 1) * blk
            if cursor + blk > end:
                raise ValueError(f"地址空间不足，无法分配需求 {h} 主机的子网")
            sn = ipaddress.ip_network((cursor, p))
            alloc.append({
                "required_hosts": h,
                "subnet": str(sn),
                "netmask": str(sn.netmask),
                "usable_hosts": sn.num_addresses - 2,
                "usable_range": f"{sn.network_address + 1} ~ {sn.broadcast_address - 1}",
                "broadcast": str(sn.broadcast_address),
            })
            cursor += blk
        res["vlsm_plan"] = alloc
    return res


def _calc_aggregate(cidrs: list[str]):
    nets = [ipaddress.ip_network(c, strict=False) for c in cidrs]
    min_ip = min(int(n.network_address) for n in nets)
    max_ip = max(int(n.broadcast_address) for n in nets)
    xor = min_ip ^ max_ip
    common_bits = 32 - xor.bit_length()
    agg = ipaddress.ip_network((min_ip & ((0xFFFFFFFF << (32 - common_bits)) & 0xFFFFFFFF), common_bits))
    covered = sum(n.num_addresses for n in nets)
    # 合并去重计算实际覆盖
    merged = list(ipaddress.collapse_addresses(nets))
    actual_covered = sum(n.num_addresses for n in merged)
    return {
        "inputs": [str(n) for n in nets],
        "supernet": str(agg),
        "netmask": str(agg.netmask),
        "supernet_addresses": agg.num_addresses,
        "covered_unique_addresses": actual_covered,
        "exact_fit": actual_covered == agg.num_addresses,
        "extra_unmatched_addresses": agg.num_addresses - actual_covered,
    }


def _calc_fragment(total_len: int, mtu: int, header: int = 20, base_offset: int = 0, orig_mf: int = 0):
    if total_len <= mtu:
        return {
            "fragmented": False,
            "fragments": [{"id": 1, "total_len": total_len, "payload": total_len - header, "mf": orig_mf, "offset_8b": base_offset // 8, "byte_range": [base_offset, base_offset + total_len - header - 1]}],
        }
    payload = total_len - header
    max_payload = ((mtu - header) // 8) * 8
    if max_payload <= 0:
        raise ValueError("MTU 过小，无法容纳首部与 8B 对齐载荷")
    frags = []
    pos = 0
    fid = 1
    while pos < payload:
        chunk = min(max_payload, payload - pos)
        is_last = (pos + chunk >= payload)
        mf = orig_mf if is_last else 1
        off_bytes = base_offset + pos
        if off_bytes % 8 != 0:
            raise ValueError("base_offset 必须是 8 的整数倍")
        frags.append({
            "id": fid,
            "total_len": header + chunk,
            "payload": chunk,
            "mf": mf,
            "offset_8b": off_bytes // 8,
            "byte_range": [off_bytes, off_bytes + chunk - 1],
        })
        pos += chunk
        fid += 1
    return {"fragmented": True, "header": header, "mtu": mtu, "max_payload_per_frag": max_payload, "count": len(frags), "fragments": frags}


def _mod2_div(dividend: str, divisor: str) -> str:
    arr = [int(c) for c in dividend]
    div = [int(c) for c in divisor]
    k = len(div)
    for i in range(len(arr) - k + 1):
        if arr[i] == 1:
            for j in range(k):
                arr[i + j] ^= div[j]
    return "".join(str(x) for x in arr[-(k - 1):])


def _calc_crc(data_bits: str, gen_bits: str):
    if not re.fullmatch(r"[01]+", data_bits) or not re.fullmatch(r"1[01]*", gen_bits) or len(gen_bits) < 2:
        raise ValueError("data_bits 须为 0/1 串，gen_bits 须以 1 开头且长度 >= 2")
    r = len(gen_bits) - 1
    fcs = _mod2_div(data_bits + "0" * r, gen_bits)
    frame = data_bits + fcs
    check = _mod2_div(frame, gen_bits)
    return {"data": data_bits, "gen": gen_bits, "r": r, "fcs": fcs, "frame": frame, "verify_remainder": check, "valid": set(check) == {"0"}}


def _calc_hamming(data_bits: str):
    if not re.fullmatch(r"[01]+", data_bits):
        raise ValueError("data_bits 须为 0/1 串")
    k = len(data_bits)
    r = 0
    while (1 << r) < k + r + 1:
        r += 1
    n = k + r
    arr = [0] * (n + 1)  # 1-based
    p_pos = {1 << i for i in range(r)}
    di = 0
    for pos in range(1, n + 1):
        if pos not in p_pos:
            arr[pos] = int(data_bits[di])
            di += 1
    parity = {}
    for i in range(r):
        pp = 1 << i
        xor = 0
        for pos in range(1, n + 1):
            if pos != pp and (pos & pp):
                xor ^= arr[pos]
        arr[pp] = xor
        parity[f"P{pp}(pos={pp})"] = xor
    encoded = "".join(str(arr[i]) for i in range(1, n + 1))
    return {"data": data_bits, "k": k, "r": r, "total_len": n, "parity_bits_even": parity, "encoded_1based": encoded}


def _calc_kmp(pattern: str, one_based: bool = False):
    m = len(pattern)
    if m == 0:
        raise ValueError("pattern 不能为空")
    # 0-based 标准 next
    nxt = [0] * m
    nxt[0] = -1
    j, k = 0, -1
    while j < m - 1:
        if k == -1 or pattern[j] == pattern[k]:
            j += 1
            k += 1
            nxt[j] = k
        else:
            k = nxt[k]
    # 0-based nextval
    nv = [0] * m
    nv[0] = -1
    for i in range(1, m):
        if pattern[i] == pattern[nxt[i]]:
            nv[i] = nv[nxt[i]]
        else:
            nv[i] = nxt[i]
    if one_based:
        return {
            "pattern": pattern,
            "base": "1-based",
            "index": list(range(1, m + 1)),
            "next": [x + 1 for x in nxt],
            "nextval": [x + 1 for x in nv],
            "next_0based": nxt,
            "nextval_0based": nv,
        }
    return {
        "pattern": pattern,
        "base": "0-based",
        "index": list(range(m)),
        "next": nxt,
        "nextval": nv,
        "next_1based": [x + 1 for x in nxt],
        "nextval_1based": [x + 1 for x in nv],
    }


def cmd_calc(args):
    c = args.calc_cmd
    if c == "ieee754":
        res = _calc_ieee754(args.value)
        lines = [
            f"IEEE 754 单精度转换：{res['input']} → {res['hex']}（{res['kind']}）",
            f"- 十进制：{res['decimal']}",
            f"- 二进制：{res['binary']}",
            f"- 符号 s={res['sign']} | 阶码 E={res['exp_biased']} ({res['exp_bin']}, 无偏={res['exp_unbiased']}) | 尾数={res['mantissa_hex']}",
        ]
    elif c == "complement":
        res = _calc_complement(args.value, args.bits)
        lines = [
            f"{res['bits']} 位定点数编码：{res['value']}（范围 {res['range'][0]}..{res['range'][1]}）",
            f"- 原码：{res['sign_mag']}",
            f"- 反码：{res['ones']}",
            f"- 补码：{res['twos_bin']} ({res['twos_hex']})",
            f"- 移码(偏置{res['excess_bias']})：{res['excess_bin']} ({res['excess_hex']})",
        ]
    elif c == "cache":
        res = _calc_cache(args.addr_bits, args.cache_kb, args.block_b, args.ways, args.write_back, args.lru)
        lines = [
            f"Cache 结构：{res['data_bytes']//1024}KB / {res['ways']}路 / 块{res['block_bytes']}B / 主存{res['addr_bits']}位",
            f"- 总行数 {res['lines_total']}，组数 {res['sets']}",
            f"- 地址切分：Tag {res['tag_bits']} 位 | Index {res['index_bits']} 位 | Offset {res['offset_bits']} 位",
            f"- 每行控制位 {res['ctrl_bits_per_line']} 位 (V={res['valid_bits_per_line']}, D={res['dirty_bits_per_line']}, LRU={res['lru_bits_per_line']}, Tag={res['tag_bits']})",
            f"- 总容量：{res['total_bits']} bit = {res['total_bytes']:.0f} B（其中开销 {res['overhead_bits']} bit）",
        ]
    elif c == "page":
        res = _calc_page(args.va_bits, args.pa_bits, args.page_kb, args.pte_b)
        lines = [
            f"页式虚存：VA={res['va_bits']}b, PA={res['pa_bits']}b, 页={res['page_bytes']}B, PTE={res['pte_bytes']}B",
            f"- 页内偏移 {res['offset_bits']} 位 | VPN {res['vpn_bits']} 位 | PFN {res['pfn_bits']} 位",
            f"- 单页装 {res['entries_per_page']} 项（每级索引 {res['bits_per_level']} 位）",
            f"- 单级页表最大：{res['single_table_bytes']} B ({res['single_table_mb']} MiB)",
            f"- 推荐 {res['recommended_levels']} 级切分：{res['level_bit_split']} + {res['offset_bits']}",
        ]
    elif c == "subnet":
        hosts = [x.strip() for x in args.hosts.split(",") if x.strip()] if args.hosts else None
        res = _calc_subnet(args.cidr, hosts)
        lines = [
            f"子网解析：{res['network']}/{res['prefixlen']} (掩码 {res['netmask']})",
            f"- 广播：{res['broadcast']} | 总地址 {res['total_addresses']} | 可用 {res['usable_hosts']} ({res['usable_range']})",
        ]
        for a in res.get("vlsm_plan", []):
            lines.append(f"  * 需 {a['required_hosts']} 台 → {a['subnet']} 掩码 {a['netmask']} 可用 {a['usable_range']} (广播 {a['broadcast']})")
    elif c == "aggregate":
        res = _calc_aggregate(args.cidrs)
        lines = [
            f"CIDR 聚合：{', '.join(res['inputs'])} → {res['supernet']} (掩码 {res['netmask']})",
            f"- 聚合块容量 {res['supernet_addresses']} | 实际覆盖 {res['covered_unique_addresses']} | 精确覆盖={'是' if res['exact_fit'] else '否（多出 ' + str(res['extra_unmatched_addresses']) + '）'}",
        ]
    elif c == "fragment":
        res = _calc_fragment(args.total_len, args.mtu, args.header, args.base_offset, args.orig_mf)
        lines = [f"IPv4 分片（总长={args.total_len}B, MTU={args.mtu}B, 首部={args.header}B, 片数={len(res['fragments'])}）："]
        for fr in res["fragments"]:
            lines.append(f"- 片{fr['id']}：总长 {fr['total_len']}B | 载荷 {fr['payload']}B | MF={fr['mf']} | offset={fr['offset_8b']} (字节 {fr['byte_range'][0]}..{fr['byte_range'][1]})")
    elif c == "crc":
        res = _calc_crc(args.data_bits, args.gen_bits)
        lines = [
            f"CRC 模 2 除法：数据={res['data']}，生成={res['gen']} (r={res['r']})",
            f"- FCS 余数：{res['fcs']} | 完整帧：{res['frame']} | 校验余数：{res['verify_remainder']} ({'通过' if res['valid'] else '失败'})",
        ]
    elif c == "hamming":
        res = _calc_hamming(args.data_bits)
        lines = [
            f"海明码（偶校验，1-based）：数据={res['data']} (k={res['k']}, r={res['r']}, 总长={res['total_len']})",
            f"- 校验位：{res['parity_bits_even']}",
            f"- 编码结果：{res['encoded_1based']}",
        ]
    elif c == "kmp":
        res = _calc_kmp(args.pattern, args.one_based)
        lines = [
            f"KMP 数组（{res['base']}）：模式串 = {res['pattern']}",
            f"- 下标：{res['index']}",
            f"- next：{res['next']}",
            f"- nextval：{res['nextval']}",
        ]
    else:
        raise ValueError(f"未知计算器: {c}")
    emit(res, args.json, lines)


# ======================== 进度记录 / 错因统计 / 每日晨读卡 ========================

def cmd_log(args):
    prog = load_progress()
    today = dt.date.today()
    topic = args.topic.strip()
    rec = prog["items"].get(topic, {
        "topic": topic,
        "subject": args.subject,
        "box": 0,
        "right": 0,
        "wrong": 0,
        "reasons": {},
        "last_result": None,
        "last_date": None,
        "next_review": today.isoformat(),
    })
    if args.subject:
        rec["subject"] = args.subject
    if args.result == "right":
        rec["right"] += 1
        rec["box"] = min(len(SR_INTERVALS) - 1, rec["box"] + 1)
    else:
        rec["wrong"] += 1
        rec["box"] = 0
        if args.reason:
            rec.setdefault("reasons", {})
            rec["reasons"][args.reason] = rec["reasons"].get(args.reason, 0) + 1
    interval = SR_INTERVALS[rec["box"]]
    rec["last_result"] = args.result
    rec["last_date"] = today.isoformat()
    rec["next_review"] = (today + dt.timedelta(days=interval)).isoformat()
    prog["items"][topic] = rec
    save_progress(prog)

    payload = {"saved_to": str(PROGRESS_FILE), "record": rec, "next_interval_days": interval}
    extra = f" | 错因={REASON_NAMES.get(args.reason, args.reason)}" if args.reason else ""
    emit(payload, args.json, [
        f"已记录：{topic} → {args.result}{extra}（对{rec['right']}/错{rec['wrong']}，盒子 {rec['box']}，下次 {rec['next_review']}）"
    ])


def cmd_review(args):
    prog = load_progress()
    today = dt.date.today().isoformat()
    all_items = list(prog["items"].values())
    due = sorted([r for r in all_items if r.get("next_review", "9999-99-99") <= today], key=lambda r: (r["next_review"], -r["wrong"]))
    upcoming = sorted([r for r in all_items if r.get("next_review", "9999-99-99") > today], key=lambda r: r["next_review"])
    payload = {"today": today, "total_logged": len(all_items), "due_count": len(due), "due": due, "upcoming": upcoming[:10]}
    lines = [f"间隔重复复盘清单（{today}，已登记 {len(all_items)} 项，到期 {len(due)} 项）"]
    for r in due:
        lines.append(f"- [到期] {r['topic']}（错{r['wrong']}/对{r['right']}，上次 {r['last_date']}）")
    if not due:
        lines.append("今天没有到期错题。")
    emit(payload, args.json, lines)


def cmd_stats(args):
    prog = load_progress()
    all_items = list(prog["items"].values())
    total_r = sum(r.get("right", 0) for r in all_items)
    total_w = sum(r.get("wrong", 0) for r in all_items)
    by_subj = {}
    reasons = {}
    for r in all_items:
        s = r.get("subject") or "unknown"
        b = by_subj.setdefault(s, {"right": 0, "wrong": 0, "topics": 0})
        b["right"] += r.get("right", 0)
        b["wrong"] += r.get("wrong", 0)
        b["topics"] += 1
        for k, v in r.get("reasons", {}).items():
            reasons[k] = reasons.get(k, 0) + v
    weakest = sorted(
        [r for r in all_items if r.get("wrong", 0) > 0],
        key=lambda r: (-(r["wrong"] / max(1, r["right"] + r["wrong"])), -r["wrong"]),
    )[:5]
    acc = round(total_r / max(1, total_r + total_w) * 100, 1) if (total_r + total_w) else 0.0
    payload = {
        "total_topics": len(all_items),
        "total_right": total_r,
        "total_wrong": total_w,
        "accuracy_pct": acc,
        "by_subject": by_subj,
        "reasons": reasons,
        "weakest_top5": weakest,
    }
    lines = [f"408 学习统计：已追踪 {len(all_items)} 考点 | 对 {total_r} / 错 {total_w}（正确率 {acc}%）"]
    if by_subj:
        lines.append("分科：" + "，".join(f"{SUBJECT_NAMES.get(s, '未标')} {v['right']}/{v['right']+v['wrong']}" for s, v in by_subj.items()))
    if reasons:
        lines.append("错因：" + "，".join(f"{REASON_NAMES.get(k, k)} {v}次" for k, v in sorted(reasons.items(), key=lambda x: -x[1])))
    if weakest:
        lines.append("最薄弱 Top 5：")
        for w in weakest:
            lines.append(f"- {w['topic']}（错{w['wrong']}/对{w['right']}）")
    emit(payload, args.json, lines)


def cmd_daily(args):
    freq = load_json("topic_frequency.json")
    prog = load_progress()
    today = dt.date.today()
    seed = today.toordinal()
    pool = [{**r, "subject": s} for s in ("ds", "co", "os", "cn") for r in freq["subjects"][s][:8]]
    pick = pool[seed % len(pool)]
    trap = DAILY_TRAPS[seed % len(DAILY_TRAPS)]
    due = [r["topic"] for r in prog["items"].values() if r.get("next_review", "9999-99-99") <= today.isoformat()]
    payload = {
        "date": today.isoformat(),
        "focus_topic": {"subject": pick["subject"], "topic": pick["topic"], "total_score": pick["total_score"], "year_count": pick.get("year_count", len(pick["years"])), "sample_refs": pick["refs"][-4:]},
        "daily_trap": {"subject": trap[0], "title": trap[1], "tip": trap[2]},
        "due_review_count": len(due),
        "due_review_sample": due[:3],
    }
    if args.compact:
        lines = [
            f"[{today.isoformat()} 408 晨读] 今日母题：{SUBJECT_NAMES[pick['subject']]}·{pick['topic']}（十年 {pick['total_score']}分/{pick.get('year_count', len(pick['years']))}年，近题：{', '.join(pick['refs'][-3:])}）",
            f"防坑：{trap[0]}·{trap[1]} — {trap[2]}",
            f"到期错题：{len(due)} 项" + (f"（先看：{', '.join(due[:3])}）" if due else "（清空！）"),
        ]
    else:
        lines = [
            f"=== {today.isoformat()} · 今日 3 分钟 408 晨读卡 ===",
            f"1. 今日高频母题：[{pick['subject'].upper()}] {pick['topic']}（十年累计 {pick['total_score']} 分，出现 {pick.get('year_count', len(pick['years']))} 年）",
            f"   对应真题（请翻正版自测）：{', '.join(pick['refs'][-4:])}",
            f"   建议知识卡：{SUBJECT_CARDS[pick['subject']]}",
            f"2. 今日易错红灯：[{trap[0]}] {trap[1]} — {trap[2]}",
            f"3. 到期错题提醒：{len(due)} 项" + (f" → {', '.join(due[:3])}" if due else "（今日无积压，干得漂亮！）"),
        ]
    emit(payload, args.json, lines)


# ======================== 清华 826（原 912） ========================

def cmd_thu826(args):
    t = load_json("thu826_index.json")
    sub = args.subcommand

    if sub == "status":
        yr_stat = {y: {"exam_code": v["exam_code"], "status": v["status"], "item_count": v["item_count"]} for y, v in t["years"].items()}
        payload = {"official_status": t["official_status"], "exam_code_history": t["exam_code_history"], "years": yr_stat, "sources": t["sources"]}
        lines = [
            "清华 826（原 912）官方现状与代码历史：",
            f"- 2027 招生年度最新代码：{t['official_status']['latest_code_2027']}（原 {t['official_status']['adjusted_from']}）",
            f"- 官宣窗口：{t['official_status']['announced_around']}",
            "已直链核验公告：",
        ]
        for a in t["official_status"].get("official_announcements", []):
            lines.append(f"  * {a['unit']} ({a['date']})：{a['url']}")
        lines.append(f"- 2028 状态：{t['official_status']['status_2028']}")
        lines.append("真题元数据覆盖：" + ", ".join(f"{y}({v['exam_code']}:{v['status']})" for y, v in sorted(yr_stat.items())))
        emit(payload, args.json, lines)

    elif sub == "year":
        y = str(args.year)
        if y not in t["years"]:
            emit({"year": args.year, "status": "out_of_scope", "items": []}, args.json, [f"未收录清华 {y} 年数据（范围 2017–2026）。"])
            return
        meta = t["years"][y]
        lines = [f"清华 {y} 年（代码 {meta['exam_code']} · 状态 {meta['status']} · {meta['item_count']} 条）", f"说明：{meta['note']}"]
        for it in meta["items"]:
            sc = f"/{it['score']}分" if "score" in it else ""
            lines.append(f"- {it['label']} [{it['subject'].upper()}{sc}/{it['confidence']}] {it['topic']}：{it['pattern']}")
        emit({"year": args.year, **meta}, args.json, lines)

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
        kw_list = ["伸展树", "Splay", "左式堆", "红黑树", "AVL", "逆波兰", "KMP", "BM", "SkipList", "平方探测", "卡特兰", "流水线", "旁路", "转发", "Cache", "RAID", "海明", "IEEE", "分支预测", "uCore", "RISC-V", "页表", "Belady", "信号量", "PV", "银行家", "子网", "VLSM", "TCP", "HTTP", "QUIC", "BBR", "令牌桶", "ARP", "GBN", "SR"]
        theme_hits = []
        for kw in kw_list:
            yrs, subjs = set(), set()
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
        lines = [f"清华 912/826 高频主题（2017–2025，范围：{args.subject or 'all'}）"]
        for th in theme_hits[:15]:
            lines.append(f"- {th['theme']}：出现 {th['year_count']} 年 {th['years']}")
        emit({"subject": args.subject or "all", "recurring_themes": theme_hits[:20], "entries": sorted(counts.values(), key=lambda r: -r["count"])[:25]}, args.json, lines)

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
                if kw.lower() in (r["topic"] + " " + " ".join(r.get("sub_topics", []))).lower()
            )
            if y826 and c408:
                shared.append({"theme": kw, "thu_years": y826, "thu_year_count": len(y826), "cs408_item_count": c408})
        shared.sort(key=lambda r: (-(r["thu_year_count"] + r["cs408_item_count"]), r["theme"]))
        payload = {
            "score_split_826": s826,
            "score_split_408": s408,
            "diff": {k: s826[k] - s408[k] for k in ("ds", "co", "os", "cn")},
            "shared_high_freq_themes": shared,
        }
        lines = [
            "清华 826（原 912）与统考 408 对比（满分均为 150）：",
            f"- DS：826 {s826['ds']} vs 408 {s408['ds']}（{payload['diff']['ds']:+d}）| CO：{s826['co']} vs {s408['co']}（{payload['diff']['co']:+d}）| OS：{s826['os']} vs {s408['os']}（{payload['diff']['os']:+d}）| CN：{s826['cn']} vs {s408['cn']}（{payload['diff']['cn']:+d}）",
            "双科共同高频：",
        ]
        for sh in shared[:12]:
            lines.append(f"- {sh['theme']}：408 {sh['cs408_item_count']} 题 | 清华 {sh['thu_year_count']} 年")
        emit(payload, args.json, lines)


# ======================== Argparse ========================

def build_parser():
    p = argparse.ArgumentParser(description="cs408-muse v2.0 CLI（408 统考 + 清华 826）")
    sub = p.add_subparsers(dest="command", required=True)

    sp = sub.add_parser("topic", help="查询考点知识卡位置与历年题号")
    sp.add_argument("keyword")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_topic)

    sp = sub.add_parser("trend", help="查看 408 十年高频母题族排行")
    sp.add_argument("--subject", choices=["ds", "co", "os", "cn"])
    sp.add_argument("--top", type=int, default=20)
    sp.add_argument("--sort", choices=["score", "count", "years"], default="score")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_trend)

    sp = sub.add_parser("year", help="查看指定年份 408 全部 47 题考点分布")
    sp.add_argument("year", type=int)
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_year)

    sp = sub.add_parser("plan", help="按母题权重与剩余天数生成复习日程")
    sp.add_argument("--days", type=int, required=True)
    sp.add_argument("--level", type=int, default=1, choices=[0, 1, 2, 3])
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_plan)

    sp = sub.add_parser("drill", help="定位真实真题年份/题号与王道章节（零假题）")
    sp.add_argument("keyword")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_drill)

    sp = sub.add_parser("locate", help="四维一站式溯源（王道/教材/408/清华826）")
    sp.add_argument("keyword")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_locate)

    sp = sub.add_parser("cross", help="查看四大跨科综合串联图谱")
    sp.add_argument("keyword", nargs="?", default="")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_cross)

    sp = sub.add_parser("log", help="登记考点正误与错因（~/.cs408-muse/progress.json）")
    sp.add_argument("topic")
    sp.add_argument("--result", choices=["right", "wrong"], required=True)
    sp.add_argument("--subject", choices=["ds", "co", "os", "cn"])
    sp.add_argument("--reason", choices=["concept", "unit", "boundary", "careless"])
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_log)

    sp = sub.add_parser("review", help="查看今日间隔重复到期错题")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_review)

    sp = sub.add_parser("stats", help="输出四科正确率、错因分布与最薄弱 Top 5")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_stats)

    sp = sub.add_parser("daily", help="生成适合 WhatsApp/Hook 的今日 3 分钟晨读卡")
    sp.add_argument("--compact", action="store_true")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_daily)

    # calc 零误差计算器
    sp = sub.add_parser("calc", help="408 高频计算题零误差验算引擎")
    csub = sp.add_subparsers(dest="calc_cmd", required=True)

    cs = csub.add_parser("ieee754", help="十进制 ↔ IEEE 754 单精度 32 位")
    cs.add_argument("value")
    cs.add_argument("--json", action="store_true")
    cs.set_defaults(func=cmd_calc)

    cs = csub.add_parser("complement", help="原码/反码/补码/移码转换")
    cs.add_argument("value", type=int)
    cs.add_argument("--bits", type=int, default=8, choices=[8, 16, 32])
    cs.add_argument("--json", action="store_true")
    cs.set_defaults(func=cmd_calc)

    cs = csub.add_parser("cache", help="Cache 地址切分与总容量计算")
    cs.add_argument("--addr-bits", type=int, default=32)
    cs.add_argument("--cache-kb", type=float, required=True)
    cs.add_argument("--block-b", type=int, required=True)
    cs.add_argument("--ways", type=int, default=1)
    cs.add_argument("--write-back", action="store_true")
    cs.add_argument("--lru", action="store_true")
    cs.add_argument("--json", action="store_true")
    cs.set_defaults(func=cmd_calc)

    cs = csub.add_parser("page", help="页式虚存与多级页表切分")
    cs.add_argument("--va-bits", type=int, default=32)
    cs.add_argument("--pa-bits", type=int, default=32)
    cs.add_argument("--page-kb", type=int, default=4)
    cs.add_argument("--pte-b", type=int, default=4)
    cs.add_argument("--json", action="store_true")
    cs.set_defaults(func=cmd_calc)

    cs = csub.add_parser("subnet", help="CIDR 子网解析与 VLSM 分配")
    cs.add_argument("cidr")
    cs.add_argument("--hosts", help="逗号分隔需求主机数，如 100,50,20")
    cs.add_argument("--json", action="store_true")
    cs.set_defaults(func=cmd_calc)

    cs = csub.add_parser("aggregate", help="CIDR 最短公共前缀路由聚合")
    cs.add_argument("cidrs", nargs="+")
    cs.add_argument("--json", action="store_true")
    cs.set_defaults(func=cmd_calc)

    cs = csub.add_parser("fragment", help="IPv4 分片与二次分片计算")
    cs.add_argument("--total-len", type=int, required=True)
    cs.add_argument("--mtu", type=int, required=True)
    cs.add_argument("--header", type=int, default=20)
    cs.add_argument("--base-offset", type=int, default=0)
    cs.add_argument("--orig-mf", type=int, default=0, choices=[0, 1])
    cs.add_argument("--json", action="store_true")
    cs.set_defaults(func=cmd_calc)

    cs = csub.add_parser("crc", help="CRC 模 2 除法与校验")
    cs.add_argument("data_bits")
    cs.add_argument("gen_bits")
    cs.add_argument("--json", action="store_true")
    cs.set_defaults(func=cmd_calc)

    cs = csub.add_parser("hamming", help="海明码（偶校验 1-based）")
    cs.add_argument("data_bits")
    cs.add_argument("--json", action="store_true")
    cs.set_defaults(func=cmd_calc)

    cs = csub.add_parser("kmp", help="KMP next 与 nextval 数组（0/1-based 双口径）")
    cs.add_argument("pattern")
    cs.add_argument("--one-based", action="store_true")
    cs.add_argument("--json", action="store_true")
    cs.set_defaults(func=cmd_calc)

    # 清华 826
    sp = sub.add_parser("thu826", help="清华 826（原 912）专题查询")
    tsub = sp.add_subparsers(dest="subcommand", required=True)
    for name, hlp in [("status", "查看官方现状与四院系直链"), ("year", "列出某年清华考点"), ("topics", "统计清华高频主题"), ("compare", "对比 826 与 408")]:
        ts = tsub.add_parser(name, help=hlp)
        if name == "year":
            ts.add_argument("year", type=int)
        if name == "topics":
            ts.add_argument("--subject", choices=["ds", "co", "os", "cn"])
        ts.add_argument("--json", action="store_true")
        ts.set_defaults(func=cmd_thu826)

    return p


def main():
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
