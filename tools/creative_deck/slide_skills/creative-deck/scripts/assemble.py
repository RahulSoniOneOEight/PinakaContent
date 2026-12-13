#!/usr/bin/env python3
"""Join slides/<id>.md files into one Slidev slides.md, in the order of plan.yaml.

Usage:  python assemble.py PROJECT_DIR

PROJECT_DIR holds plan.yaml and slides/<id>.md. Each slide file is a frontmatter block
(between --- lines) followed by the slide body, then an optional <!-- notes --> comment.

What it does:
  * writes the deck headmatter (canvas 1280, fonts, title) merged with the first slide;
  * sets pg: "N / M" on main slides only (annexes get no number);
  * replaces {{slide:ID}} with that slide's position in the deck (1-based), {{main_total}} with M;
  * fails if a slide file is missing, a token names an unknown id, or a main slide is not a main layout.
"""
import re, sys, pathlib, yaml

HEAD = {
    "theme": "default", "canvasWidth": 1280, "aspectRatio": "16/9", "colorSchema": "light",
    "transition": "fade", "fonts": {"provider": "none"}, "highlighter": "shiki",
    "drawings": {"enabled": False}, "download": True,
}


def split(text, path):
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
    if not m:
        sys.exit(f"{path}: must start with a --- frontmatter block")
    return yaml.safe_load(m.group(1)) or {}, m.group(2).strip()


def main():
    root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    plan = yaml.safe_load((root / "plan.yaml").read_text())
    order = [s["id"] for s in plan["slides"]]
    pos = {sid: i + 1 for i, sid in enumerate(order)}
    mains = [s["id"] for s in plan["slides"] if s.get("kind", "main") == "main"]
    errors, out = [], []
    for i, s in enumerate(plan["slides"]):
        sid = s["id"]; p = root / "slides" / f"{sid}.md"
        if not p.exists():
            errors.append(f"missing slides/{sid}.md (skill: {s.get('skill')})"); continue
        fm, body = split(p.read_text(), p)
        if s.get("kind", "main") == "main":
            fm["pg"] = f"{mains.index(sid) + 1} / {len(mains)}"
            if fm.get("layout") not in ("main", "cover"):
                errors.append(f"{sid}: main slides use layout main or cover")
        else:
            fm.pop("pg", None)
            if fm.get("layout") != "annex":
                errors.append(f"{sid}: annex slides use layout annex")
        def sub(m):
            ref = m.group(1)
            if ref not in pos:
                errors.append(f"{sid}: unknown slide id in {{{{slide:{ref}}}}}"); return "?"
            return str(pos[ref])
        dump = yaml.safe_dump(fm, sort_keys=False, allow_unicode=True, width=1000).strip()
        txt = f"{dump}\n---\n\n{body}"
        txt = re.sub(r"\{\{slide:([\w-]+)\}\}", sub, txt).replace("{{main_total}}", str(len(mains)))
        if i == 0:
            head = {**HEAD, "title": plan.get("title", "Creative deck"), **plan.get("headmatter", {})}
            head_dump = yaml.safe_dump(head, sort_keys=False, allow_unicode=True, width=1000).strip()
            out.append(f"---\n{head_dump}\n{txt}")
        else:
            out.append(f"---\n{txt}")
    if errors:
        print("\n".join("ERROR " + e for e in errors)); sys.exit(1)
    (root / "slides.md").write_text("\n\n".join(out) + "\n")
    print(f"slides.md written: {len(order)} slides, {len(mains)} numbered")


if __name__ == "__main__":
    main()
