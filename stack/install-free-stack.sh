#!/usr/bin/env bash
# Free stack helper: check tools, print install commands, sync skills, rebuild Q&A data.
# It never downloads keys, changes global settings, or installs anything silently.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODE="${1:---check}"

have() { command -v "$1" >/dev/null 2>&1; }

check_tools() {
  echo "Free stack readiness on this machine"
  echo "Workspace: $ROOT"
  local missing=0
  for tool in git node npm npx python3 pip3 ffmpeg ffprobe docker ollama n8n; do
    if have "$tool"; then
      local ver
      ver="$("$tool" --version 2>&1 | head -1 | cut -c1-60)"
      printf '  [ok]      %-10s %s\n' "$tool" "$ver"
    else
      printf '  [missing] %-10s\n' "$tool"
      missing=$((missing + 1))
    fi
  done
  echo
  echo "Core tools missing: $missing"
  echo "Run 'bash stack/install-free-stack.sh --print-install' for install commands."
}

print_install() {
  cat <<'EOF'
# ---- Coding agents (open source) ----
npm install -g opencode-ai
npm install -g @google/gemini-cli
python3 -m pip install --user aider-chat

# ---- Local models (pick one that fits your RAM or VRAM) ----
# https://ollama.com/download
ollama serve
ollama pull <model-name-that-fits-your-memory>

# ---- n8n Community, self-hosted with Docker ----
docker volume create n8n_data
docker run -d --name n8n --restart unless-stopped -p 5678:5678 \
  -v n8n_data:/home/node/.n8n docker.n8n.io/n8nio/n8n
# Open http://localhost:5678, then enable Settings -> Instance-level MCP (n8n >= 2.2.0).

# ---- n8n skills (already installed in this repo; refresh with) ----
npx skills add n8n-io/skills -y
npx skills add czlonkowski/n8n-skills -y

# ---- MCP example config ----
# Copy stack/mcp.example.json into your agent's MCP config and replace the placeholders.
# Keep real keys in environment variables, never in the file.

# ---- Optional free local tools ----
# FFmpeg: https://ffmpeg.org/download.html (or your OS package manager)
# Playwright: npx playwright install chromium
# Chroma: python3 -m pip install chromadb
EOF
}

sync_skills() {
  python3 - "$ROOT" <<'PY'
import pathlib, shutil, sys
root = pathlib.Path(sys.argv[1])
src = root / "skills"
dst = root / ".claude" / "skills"
dst.mkdir(parents=True, exist_ok=True)
used, count = set(), 0
for skill_md in sorted(src.rglob("SKILL.md")):
    folder = skill_md.parent
    name = folder.name
    rel = folder.relative_to(src)
    if name in used:
        alt = "-".join(filter(None, [rel.parts[-2] if len(rel.parts) > 1 else "", name]))
        name, i = alt, 2
        while name in used:
            name = f"{alt}-{i}"; i += 1
    used.add(name)
    target = dst / name
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(folder, target)
    count += 1
print(f"Installed {count} skills into {dst} (existing studio SKILL.md kept)")
PY
}

case "$MODE" in
  --check) check_tools ;;
  --print-install) print_install ;;
  --skills) sync_skills ;;
  --qa) cd "$ROOT" && python3 qa/qa.py build ;;
  --upstream) python3 "$ROOT/stack/track_upstream.py" ;;
  -h|--help)
    echo "Usage: bash stack/install-free-stack.sh [--check|--print-install|--skills|--qa|--upstream]"
    ;;
  *) echo "Unknown option: $MODE" >&2; exit 2 ;;
esac
