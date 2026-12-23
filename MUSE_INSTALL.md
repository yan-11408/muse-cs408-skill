# Meta Muse 安装指南（cs408-muse）

本技能提供三种安装方式，按你的 Muse 运行环境任选一种即可。

## 方式一：一键脚本安装（推荐，适用于有 Shell/Git 的 Muse 云端电脑）

直接把下面这句话发给 Muse，或在 Muse 终端里执行：

```bash
curl -fsSL https://raw.githubusercontent.com/yan-11408/muse-cs408-skill/main/install.sh | bash
```

脚本会幂等执行两步：
1. `git clone`（或已存在时 `git pull`）仓库到 `~/skills/cs408-muse`；
2. 使用 `<!-- cs408-muse:begin -->` / `<!-- cs408-muse:end -->` 标记往 `~/AGENTS.md` 写入简洁路由指引（重复执行不会堆叠重复段落）。

安装后验证：

```bash
python3 ~/skills/cs408-muse/scripts/cs408.py trend --top 5
python3 ~/skills/cs408-muse/scripts/cs408.py thu826 status
```

## 方式二：手动 Git Clone

```bash
mkdir -p ~/skills
git clone https://github.com/yan-11408/muse-cs408-skill.git ~/skills/cs408-muse
python3 ~/skills/cs408-muse/scripts/test_cs408.py
```

如需自定义安装路径，向 `install.sh` 传入环境变量 `CS408_SKILL_DIR`：

```bash
CS408_SKILL_DIR="$HOME/workspace/skills/cs408-muse" bash install.sh
```

## 方式三：零文件纯对话粘贴（适用于网页/WhatsApp 等无目录版消费级 Muse）

打开仓库内的 [muse-prompt.md](muse-prompt.md)（严格控制在 8000 字符内），复制全文粘贴给 Muse，并附一句：

> 请记住这份 408 与清华 826 考研辅导技能，后续只要我问 408、王道、四本教材、近十年真题、清华 826 或制定复习计划，都严格按其中的协议与检索口径回复。

## 卸载方式

```bash
rm -rf ~/skills/cs408-muse
rm -rf ~/.cs408-muse   # 如需同时清除学习进度记录
```

并手动删掉 `~/AGENTS.md` 中 `<!-- cs408-muse:begin -->` 至 `<!-- cs408-muse:end -->` 之间的区块。
