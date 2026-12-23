# Meta Muse 安装与定时提醒指南（cs408-muse v2.0）

支持三种装法，按你的 Muse 环境任选一种。

## 方式一：一键脚本安装 / 更新（推荐，适用于有 Shell/Git 的 Muse 云端电脑）

```bash
curl -fsSL https://raw.githubusercontent.com/yan-11408/muse-cs408-skill/main/install.sh | bash
```

脚本会幂等执行：① `git clone` / `git pull` 至 `~/skills/cs408-muse`；② 更新 `~/AGENTS.md` 中的 `<!-- cs408-muse:begin/end -->` 区块；③ 自动运行全量单元测试验通。

随时复检：

```bash
bash ~/skills/cs408-muse/install.sh --check
```

## 方式二：手动 Git Clone

```bash
mkdir -p ~/skills
git clone https://github.com/yan-11408/muse-cs408-skill.git ~/skills/cs408-muse
python3 ~/skills/cs408-muse/scripts/test_cs408.py
```

自定义目录可传入 `CS408_SKILL_DIR` 环境变量。

## 方式三：零文件纯对话粘贴（适用于网页/App/WhatsApp 版消费级 Muse）

复制 [muse-prompt.md](muse-prompt.md)（严格 ≤8000 字符）全文粘贴给 Muse，并附一句：

> 请记住这份 408 与清华 826 考研辅导技能，后续只要我问 408、王道、四本教材、十年真题、清华 826、跨科压轴或错题复盘，都按其中的协议回复。

## 可选：配置每日 3 分钟 408 晨读 Hook

参见 [muse-hooks/README.md](muse-hooks/README.md)，通过 cron 或 Muse 原生定时 Hook 调用 `bash ~/skills/cs408-muse/muse-hooks/daily-408.sh`，每天推送 1 个高频母题 + 1 条易错红灯 + 到期错题提醒。

## 卸载方式

```bash
rm -rf ~/skills/cs408-muse
rm -rf ~/.cs408-muse   # 如需同时清除学习进度与错因记录
```

并删除 `~/AGENTS.md` 中 `<!-- cs408-muse:begin -->` 至 `<!-- cs408-muse:end -->` 之间的区块。
