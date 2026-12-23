#!/usr/bin/env bash
set -euo pipefail

REPO_URL="${CS408_REPO_URL:-https://github.com/yan-11408/muse-cs408-skill.git}"
SKILL_DIR="${CS408_SKILL_DIR:-$HOME/skills/cs408-muse}"
AGENTS_FILE="${CS408_AGENTS_FILE:-$HOME/AGENTS.md}"
BEGIN_MARK="<!-- cs408-muse:begin -->"
END_MARK="<!-- cs408-muse:end -->"
MODE="${1:-install}"

if [ "$MODE" = "--check" ]; then
  echo "[cs408-muse] 自检目录: $SKILL_DIR"
  python3 "$SKILL_DIR/scripts/test_cs408.py"
  python3 "$SKILL_DIR/scripts/cs408.py" daily --compact
  exit 0
fi

mkdir -p "$(dirname "$SKILL_DIR")"

if [ -d "$SKILL_DIR/.git" ]; then
  echo "[cs408-muse] 检测到已有仓库，执行更新: $SKILL_DIR"
  git -C "$SKILL_DIR" pull --ff-only
else
  echo "[cs408-muse] 克隆仓库到: $SKILL_DIR"
  git clone --depth 1 "$REPO_URL" "$SKILL_DIR"
fi

if ! command -v python3 >/dev/null 2>&1; then
  echo "[cs408-muse] 警告：未检测到 python3，请安装 Python 3 后再运行 scripts/cs408.py" >&2
  exit 0
fi

touch "$AGENTS_FILE"

python3 - "$AGENTS_FILE" "$SKILL_DIR" "$BEGIN_MARK" "$END_MARK" <<'PY'
import sys, re, pathlib

agents_path = pathlib.Path(sys.argv[1])
skill_dir = sys.argv[2]
begin_mark = sys.argv[3]
end_mark = sys.argv[4]

block = f"""{begin_mark}
## 考研 408 + 清华 826 专属技能（cs408-muse v2.0）
- 技能目录：`{skill_dir}`（入口 `{skill_dir}/SKILL.md`）
- 触发场景：用户提问 408 考点、四本经典教材、王道章节、十年真题趋势、清华 826/912、跨科串联、口径勘误、计算题验算、复习规划或错题复盘时，优先读取 `SKILL.md` 并调用 `python3 {skill_dir}/scripts/cs408.py`。
- 铁律：计算题必先调用 `cs408.py calc` 验算再讲；零假模拟题；零原书/真题原文；讲题遵循「题设 → 模型 → 推导 → 易错」，先提示用户作答再揭晓。
{end_mark}"""

content = agents_path.read_text(encoding="utf-8") if agents_path.exists() else ""
pattern = re.compile(re.escape(begin_mark) + r".*?" + re.escape(end_mark), re.S)
if pattern.search(content):
    new_content = pattern.sub(block, content)
    action = "已更新"
else:
    sep = "\n\n" if content and not content.endswith("\n\n") else ""
    new_content = content.rstrip() + sep + block + "\n"
    action = "已追加"

agents_path.write_text(new_content, encoding="utf-8")
print(f"[cs408-muse] {action}指引区块至 {agents_path}")
PY

chmod +x "$SKILL_DIR/muse-hooks/daily-408.sh" 2>/dev/null || true

echo "[cs408-muse] 运行自动化自检："
python3 "$SKILL_DIR/scripts/test_cs408.py"
echo "[cs408-muse] 示例输出："
python3 "$SKILL_DIR/scripts/cs408.py" trend --top 5
echo "[cs408-muse] 安装/更新完成！"
