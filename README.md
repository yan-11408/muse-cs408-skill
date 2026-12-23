# muse-cs408-skill（`cs408-muse`）

面向 **Meta Muse**（云端 Linux 虚拟机 `/home/hatch` 及消费级聊天/WhatsApp 端）打造的 **计算机考研 408（统考）+ 清华大学 826（原 912）** 专属原创辅导技能包。

- **零依赖 CLI**：`scripts/cs408.py` 仅使用 Python 3 标准库，离线即可秒查考点、历年分布、动态排计划、定向指引真题与管理间隔重复错题本。
- **全覆盖双轨道**：主线服务全国统考 408（四本经典教材 × 王道 2027 四科 26 章 106 节 × 2018–2025 及 2027 真题趋势），同时内置 **清华 826（原 912）专题模块**（912→826→408 政策演进 + 2017–2025 考点元数据 + 408/826 差异对照）。
- **三种 Muse 安装方式**：一键 `install.sh`、`git clone`，或零文件直接粘贴 [muse-prompt.md](muse-prompt.md)（≤8000 字符）。详见 [MUSE_INSTALL.md](MUSE_INSTALL.md)。

## 目录结构

```text
muse-cs408-skill/
├── SKILL.md                   # Muse 技能入口、输出协议与路由表
├── muse-prompt.md             # ≤8000 字符单文件精简版 Prompt
├── MUSE_INSTALL.md            # 三种安装与卸载指南
├── install.sh                 # 幂等安装脚本（更新 ~/AGENTS.md 标记区块）
├── references/
│   ├── textbooks.md           # 四本经典教材版次、必读/可跳章与分工
│   ├── wangdao-guide.md       # 王道 2027 各章权重、三轮刷题与避坑
│   ├── syllabus-map.md        # 考纲 ↔ 四本教材 ↔ 王道 三栏对照
│   ├── ds.md / co.md / os.md / cn.md  # 四科原创知识卡（含清华拓展）
│   ├── formulas.md / traps.md # 纯文本友好公式速查与高频易错警示
│   ├── exam-trends.md         # 近十年 408 分值、41–47 总表与趋势
│   ├── answer-templates.md    # 综合应用题（41–47）标准得分模板
│   ├── study-plan.md          # 基础 / 强化 / 冲刺三阶段复习规划
│   └── thu-826.md             # 清华 826/912 专题、演进与备考取舍
├── data/
│   ├── real_exam_index.json   # 408 近十年结构化考点元数据（无原文）
│   ├── topic_frequency.json   # 408 科目→考点频次与累计分值统计
│   ├── syllabus_tree.json     # 精简章节树（26 章 106 节，无视频链）
│   └── thu826_index.json      # 清华 912/826 近十年考点元数据（无原文）
└── scripts/
    ├── cs408.py               # 检索/趋势/计划/真题指引/错题本/thu826 CLI
    └── test_cs408.py          # 自动化单元测试
```

## 快速上手

```bash
curl -fsSL https://raw.githubusercontent.com/yan-11408/muse-cs408-skill/main/install.sh | bash

python3 ~/skills/cs408-muse/scripts/cs408.py topic "Cache"
python3 ~/skills/cs408-muse/scripts/cs408.py trend --subject os --top 10
python3 ~/skills/cs408-muse/scripts/cs408.py year 2027
python3 ~/skills/cs408-muse/scripts/cs408.py plan --days 90 --level 1
python3 ~/skills/cs408-muse/scripts/cs408.py drill "PV"
python3 ~/skills/cs408-muse/scripts/cs408.py thu826 status
python3 ~/skills/cs408-muse/scripts/cs408.py thu826 compare
```

所有子命令均支持 `--json`。

## 数据口径与缺失说明（诚实声明）

1. **408 统考数据**：
   - 收录 **2018–2025**（共 376 条，源自王道 2027 语料元数据标注；注：2021 年语料标 48 条因 CO 选择多 1 条，2024 年标 46 条因 CO 选择缺 1 条）与 **2027 年卷**（2026-12-20 开考，47 条，多源回忆校订版元数据），合计 **9 个完整年度 / 423 题**。
   - **2026 年卷（2025-12-21 开考）**：本仓库未收录完整逐题映射，状态标为 `partial_unverified`（仅记录 1 条多源一致的 Q41「BST 差值最小结点」待核线索），**未计入** `topic_frequency.json` 正式频次统计。
2. **清华 826（原 912）数据**：
   - 收录 **2017–2025 招生年度**共 9 个回忆年（125 条题型/大题级考点元数据，依据 `stellarkey/912_project`、`Wsky51/THU-CS912-kaoyan` 等开源公开回忆卷提炼，部分年份标 `single_source`，不保证绝对完整）。
   - **2026 招生年度（2025-12 开考）**：暂未获可交叉核验的完整免费原件，标为 `missing` 且不含虚构条目。
   - **代码演进说明**：至 2024 年代码为 `912`，2025–2026 年为 `826`；多篇清华院系域名（`cs`/`insc`/`gix`/`sigs.tsinghua.edu.cn`）公告检索摘要显示自 **2027 招生年度起改考全国统考 408**（精确公告直链与 2028 细则请以 [清华大学研究生招生网](https://yz.tsinghua.edu.cn/) 正式目录为准）。

## 版权与开源许可

- **严禁侵权与零假题**：本仓库**不包含**任何教材正文、王道题库/解析、真题题干/选项/答案、OCR 语料或图片；也不编造 AI 假模拟题。请通过正规渠道购买正版教材与辅导书，配合本技能的考点定位与方法论使用。
- **双协议授权**（见 [LICENSE](LICENSE)）：
  - 代码与脚本（`scripts/`、`install.sh`）：**MIT License**
  - 原创文档与结构化元数据（`references/`、`data/`、`*.md`）：**CC BY-NC-SA 4.0**
