# muse-cs408-skill（`cs408-muse` v2.0）

面向 **Meta Muse**（云端 Linux 虚拟机 `/home/hatch` 及消费级对话/WhatsApp 端）打造的 **计算机考研 408（统考）+ 清华大学 826（原 912）** 专属原创辅导技能包。

- **408 十年真题大满贯**：完整覆盖 **2018–2027 整整 10 年 / 每年精确 47 题 150 分 / 合计 470 题 1500 分**，并按规范化母题族 `canonical_topic` 科学聚合统计。
- **清华 826（原 912）全周期核验**：收录 2017–2025 共 9 年回忆卷考点元数据（125 条），并已**直链核验四院系 2027 招生年度改考 408 官方公告**。
- **零误差计算验算超级工具箱**：`scripts/cs408.py`（纯 Python 3 标准库）内置 **10 合 1 `calc` 验算引擎**、四维一键溯源 `locate`、四大跨科串联 `cross`、错因统计 `stats` 与每日晨读卡片 `daily`。
- **深度教研参考库**：四科原创知识卡（含清华拓展）厚度齐平、16 条「四本经典教材 × 王道 × 真题」三方口径对齐与勘误表、四大跨科压轴串联图谱、答题模板与三阶段规划。
- **三种 Muse 装法 + 原生 Hook**：一键 `install.sh`、`git clone`、或粘贴 ≤8000 字符 [muse-prompt.md](muse-prompt.md)；附每日 3 分钟晨读 Hook 模板 [muse-hooks/daily-408.sh](muse-hooks/daily-408.sh)。

## 目录结构

```text
muse-cs408-skill/
├── SKILL.md                      # Muse 技能入口、先算后讲铁律与路由表
├── muse-prompt.md                # ≤8000 字符单文件精简版 Prompt
├── MUSE_INSTALL.md               # 三种安装、Hook 配置与卸载指南
├── install.sh                    # 幂等安装/更新脚本（支持 --check 与自动单测）
├── muse-hooks/                   # 每日 3 分钟 408 晨读 Hook 模板
├── references/
│   ├── textbooks.md              # 四本教材权威版次、必读/可跳与分工
│   ├── wangdao-guide.md          # 王道 2027 各章权重、三轮刷题与避坑
│   ├── syllabus-map.md           # 考纲 ↔ 四本教材 ↔ 王道 三栏对照
│   ├── textbook-canon-diff.md    # 16 条三方口径差异/勘误 + 课后母题索引
│   ├── cross-subject.md          # 四大跨科压轴串联图谱
│   ├── ds.md / co.md / os.md / cn.md  # 四科原创知识卡（厚度齐平，含清华拓展）
│   ├── formulas.md / traps.md    # 纯文本公式速查与高频易错警示
│   ├── exam-trends.md            # 十年无缺 41–47 总表与母题族 Top 10
│   ├── answer-templates.md       # 综合应用题（41–47）标准得分模板
│   ├── study-plan.md             # 基础 / 强化 / 冲刺三阶段规划
│   └── thu-826.md                # 清华 826/912 专题与四院系官宣直链
├── data/
│   ├── real_exam_index.json      # 2018–2027 共 470 题纯元数据（零原文）
│   ├── topic_frequency.json      # 按母题族 canonical_topic 聚合频次/分值
│   ├── syllabus_tree.json        # 精简章节树（26 章 106 节，无视频链）
│   └── thu826_index.json         # 清华 912/826 考点元数据 + 官方公告直链
└── scripts/
    ├── cs408.py                  # v2.0 超级 CLI（纯标准库，全支持 --json）
    └── test_cs408.py             # 数据完整性 + 10 大 calc 黄金用例单测
```

## 快速上手

```bash
curl -fsSL https://raw.githubusercontent.com/yan-11408/muse-cs408-skill/main/install.sh | bash

python3 ~/skills/cs408-muse/scripts/cs408.py locate "TLB"
python3 ~/skills/cs408-muse/scripts/cs408.py cross "虚存"
python3 ~/skills/cs408-muse/scripts/cs408.py trend --sort score --top 10
python3 ~/skills/cs408-muse/scripts/cs408.py calc ieee754 -27.625
python3 ~/skills/cs408-muse/scripts/cs408.py calc fragment --total-len 3820 --mtu 1420
python3 ~/skills/cs408-muse/scripts/cs408.py calc kmp ababa --one-based
python3 ~/skills/cs408-muse/scripts/cs408.py daily --compact
python3 ~/skills/cs408-muse/scripts/cs408.py thu826 status
```

## 数据口径与清华官方直链

1. **408 统考（2018–2027 十年完整 470 题 / 1500 分）**：
   - `2018–2025`：王道 2027 语料元数据标注，并对照 `neville-studio/408-exam-paper` 校平 2021 与 2024 的 1 题错标及大题题号顺序（2021 年第 44 题按 CO 45 分总权重校准为 10 分，重构版误印 8 分）。
   - `2026`（2025-12-21 开考）：提炼自 `neville-studio/408-exam-paper` 开源文字重构版元数据（零原文）。
   - `2027`（2026-12-20 开考）：提炼自多源公开回忆校订版元数据（零原文）。
2. **清华 826（原 912）**：
   - `2017–2025` 共 9 个回忆年 / 125 条元数据（源自 `stellarkey/912_project`、`Wsky51/THU-CS912-kaoyan` 等开源合集，注明置信度）。
   - `2026` 招生年度（2025-12 开考）：未获免费可靠逐题原件，标 `missing` 且留空不编造。
   - **已直链核验的四院系 2027 改考 408 官方公告**：
     - 计算机系 `085400`（2026-06-23）：[cs.tsinghua.edu.cn/info/1048/7195.htm](https://www.cs.tsinghua.edu.cn/info/1048/7195.htm)
     - 网研院 `085400`（2026-06-30）：[insc.tsinghua.edu.cn/info/1179/4402.htm](https://www.insc.tsinghua.edu.cn/info/1179/4402.htm)
     - 全球创新学院 GIX `0812J3`（2026-07-03）：[gix.tsinghua.edu.cn/info/1043/1418.htm](https://gix.tsinghua.edu.cn/info/1043/1418.htm)
     - 深圳国际研究生院 SIGS（2026-06-30 / 07-01）：[sigs.tsinghua.edu.cn/.../c7770a291822/page.psp](https://www.sigs.tsinghua.edu.cn/2026/0630/c7770a291822/page.psp)

## 版权与开源许可

- **零原文 / 零假题**：本仓库不含任何教材正文、王道题库/解析、真题题干/选项/答案、OCR 语料或图片，也不编造模拟题。请购买正版教材与辅导书配合使用。
- **双协议**（见 [LICENSE](LICENSE)）：代码与脚本（`scripts/`、`install.sh`、`muse-hooks/*.sh`）为 **MIT License**；原创文档与结构化元数据为 **CC BY-NC-SA 4.0**。
