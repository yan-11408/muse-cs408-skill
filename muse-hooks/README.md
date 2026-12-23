# Meta Muse 原生 Hook 模板（每日 3 分钟 408 晨读）

`daily-408.sh` 用于在 **Meta Muse** 云端电脑（`/home/hatch/hooks/` 或 `cron`）每天定时推送一条极简纯文本晨读提醒（完美适配 WhatsApp 窄屏）：
- 1 个十年高频母题（附最近真题题号定位）
- 1 条三方口径易错红灯
- 当前 `~/.cs408-muse/progress.json` 的到期错题提醒

## 使用示例

```bash
chmod +x ~/skills/cs408-muse/muse-hooks/daily-408.sh
# 手动预览
bash ~/skills/cs408-muse/muse-hooks/daily-408.sh
```

在 Muse 定时任务 / cron（例如每天早上 08:30）中调用：

```text
30 8 * * * bash $HOME/skills/cs408-muse/muse-hooks/daily-408.sh
```

也可直接让 Muse 执行：`python3 ~/skills/cs408-muse/scripts/cs408.py daily --compact` 获取并发送消息。
