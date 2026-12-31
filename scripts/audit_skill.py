#!/usr/bin/env python3
"""Audit an Agent Skill package before publishing.

Checks the failure modes that actually kill skills in the wild:
missing/weak trigger description, no version, no license, persona-only
content with no workflow, oversized SKILL.md, leaked personal data,
and name collisions with sibling skills.

Usage:
    python3 audit_skill.py <skill-dir> [--siblings <dir-of-skills>] [--json]

Exit code 0 = no errors (warnings allowed), 1 = errors found.
Stdlib only.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ERROR, WARN, OK = "ERROR", "WARN", "OK"

PERSONAL_PATTERNS = [
    (r"[\w.+-]+@[\w-]+\.[\w.]+", "email address"),
    (r"/Users/[\w.-]+/", "macOS home path"),
    (r"/home/[\w.-]+/", "Linux home path"),
    (r"C:\\\\Users\\\\[\w.-]+", "Windows home path"),
    (r"(sk-|ghp_|github_pat_)[A-Za-z0-9_]{10,}", "possible API token"),
    (r"discord\.gg/[A-Za-z0-9]+", "Discord invite link"),
]

TRIGGER_HINTS = ["use when", "use for", "when the user", "when asked",
                 "trigger", "适用于", "当用户", "用于"]
PERSONA_HINTS = ["you are a", "you are an", "years of experience",
                 "senior expert", "world-class", "你是", "年经验"]


def parse_frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return None, text
    fields = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.startswith((" ", "-")):
            k, v = line.split(":", 1)
            fields[k.strip()] = v.strip().strip("\"'")
    return fields, text[m.end():]


def audit(skill_dir: Path, siblings: Path | None):
    findings = []  # (level, check, message)

    def add(level, check, msg):
        findings.append((level, check, msg))

    skill_md = skill_dir / "SKILL.md"
    if not skill_md.exists():
        add(ERROR, "structure", "SKILL.md missing at package root")
        return findings
    text = skill_md.read_text(encoding="utf-8", errors="replace")
    fm, body = parse_frontmatter(text)

    # --- frontmatter ---
    if fm is None:
        add(ERROR, "frontmatter", "no YAML frontmatter; agents cannot discover this skill")
        fm = {}
    name = fm.get("name", "")
    if not name:
        add(ERROR, "frontmatter", "name missing")
    elif not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name):
        add(WARN, "frontmatter", f"name '{name}' is not kebab-case")
    elif name != skill_dir.name:
        add(WARN, "frontmatter",
            f"name '{name}' != folder '{skill_dir.name}'; installers may rename it")

    desc = fm.get("description", "")
    if not desc:
        add(ERROR, "description", "description missing — the skill will never trigger")
    else:
        if len(desc) < 40:
            add(WARN, "description", f"description very short ({len(desc)} chars); "
                                     "agents match on this text")
        if len(desc) > 1024:
            add(WARN, "description", f"description {len(desc)} chars; keep under ~1024")
        if not any(h in desc.lower() for h in TRIGGER_HINTS):
            add(WARN, "description", "no trigger phrasing ('use when...'); "
                                     "say WHEN to use it, not only what it is")
    if "version" not in fm and not re.search(r"version[:\s]+\d+\.\d+", text, re.I):
        add(WARN, "version", "no version declared; copies in the wild can never "
                             "tell they are stale")
    else:
        add(OK, "version", "version declared")

    # --- body quality ---
    words = len(body.split())
    if words < 80:
        add(WARN, "body", f"SKILL.md body only ~{words} words; likely too thin to change behavior")
    if words > 6000:
        add(WARN, "body", f"SKILL.md body ~{words} words; move detail into references/")
    persona = sum(body.lower().count(h) for h in PERSONA_HINTS)
    steps = len(re.findall(r"(?m)^\s*(\d+\.|[-*])\s+\S", body))
    if persona >= 2 and steps < 5:
        add(WARN, "body", "reads like a persona template ('you are a senior expert...') "
                          "with few concrete steps; add a real workflow")
    if not re.search(r"(?i)do not|don't|never|avoid|不要|禁止|避免", body):
        add(WARN, "body", "no guardrails stated; say what the skill must NOT do")

    # --- package structure ---
    for sub, label in [("scripts", "scripts/ (executable workflow)"),
                       ("examples", "examples/ (worked example)"),
                       ("evals", "evals/ (test prompts)"),
                       ("references", "references/ (deep detail)")]:
        d = skill_dir / sub
        if d.is_dir() and any(d.iterdir()):
            add(OK, "structure", f"{label} present")
        else:
            add(WARN, "structure", f"no {label}")
    if not (skill_dir / "README.md").exists():
        add(WARN, "structure", "no README.md; humans landing on the repo get no pitch")
    lic = [p for p in skill_dir.iterdir() if p.name.upper().startswith("LICENSE")]
    if lic:
        add(OK, "license", f"{lic[0].name} present")
    else:
        add(WARN, "license", "no LICENSE; public visibility alone grants no reuse rights")

    # --- personal data leak scan ---
    leaks = []
    for p in skill_dir.rglob("*"):
        if p.is_file() and p.suffix.lower() in {".md", ".py", ".js", ".ts",
                                                ".json", ".yaml", ".yml", ".txt", ".sh"}:
            t = p.read_text(encoding="utf-8", errors="replace")
            for pat, label in PERSONAL_PATTERNS:
                for m in re.finditer(pat, t):
                    if "example" in m.group(0).lower():
                        continue
                    leaks.append(f"{p.relative_to(skill_dir)}: {label} '{m.group(0)[:40]}'")
    if leaks:
        for leak in leaks[:10]:
            add(ERROR, "privacy", f"possible personal data — {leak}")
    else:
        add(OK, "privacy", "no emails, home paths, tokens, or invite links found")

    # --- sibling name collisions ---
    if siblings and siblings.is_dir():
        for other in siblings.iterdir():
            om = other / "SKILL.md"
            if other.resolve() == skill_dir or not om.exists():
                continue
            ofm, _ = parse_frontmatter(om.read_text(encoding="utf-8", errors="replace"))
            if ofm and ofm.get("name") == name and name:
                add(ERROR, "collision", f"name '{name}' also used by {other.name}")
            elif ofm and desc and ofm.get("description"):
                a = set(re.findall(r"[a-z]{4,}", desc.lower()))
                b = set(re.findall(r"[a-z]{4,}", ofm["description"].lower()))
                if a and len(a & b) / len(a | b) > 0.5:
                    add(WARN, "collision",
                        f"description overlaps heavily with {other.name}; triggers may fight")
    return findings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("skill_dir")
    ap.add_argument("--siblings", help="directory containing other skill folders")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--fix", action="store_true",
                    help="apply mechanical fixes (version stub, LICENSE)")
    ap.add_argument("--stale-check", metavar="UPSTREAM_DIR",
                    help="compare this copy's version against an upstream dir")
    ap.add_argument("--trigger-sim", metavar="PHRASE", action="append", default=[],
                    help="sample user phrasing to score against the description (repeatable)")
    ap.add_argument("--registry", action="store_true",
                    help="best-effort duplicate lookup via GitHub search API")
    args = ap.parse_args()

    skill_dir = Path(args.skill_dir).expanduser().resolve()
    if args.fix:
        for line in apply_fixes(skill_dir):
            print(f"[FIX] {line}")
    if args.stale_check:
        print(stale_check(skill_dir, Path(args.stale_check).expanduser().resolve()))
        return
    if args.trigger_sim:
        for score, phrase, hits in trigger_sim(skill_dir, args.trigger_sim):
            print(f"{score:3}%  {phrase!r}  matched: {', '.join(hits) or '-'}")
        return
    if args.registry:
        fm, _ = parse_frontmatter((skill_dir / "SKILL.md").read_text(encoding="utf-8"))
        for line in registry_check((fm or {}).get("name", skill_dir.name)):
            print(line)
    findings = audit(skill_dir, Path(args.siblings).expanduser() if args.siblings else None)
    errors = [f for f in findings if f[0] == ERROR]
    warns = [f for f in findings if f[0] == WARN]

    if args.json:
        print(json.dumps([{"level": l, "check": c, "message": m}
                          for l, c, m in findings], indent=2, ensure_ascii=False))
    else:
        print(f"Auditing {skill_dir.name}\n")
        for level, check, msg in findings:
            print(f"[{level:5}] {check:12} {msg}")
        score = max(0, 100 - 25 * len(errors) - 5 * len(warns))
        print(f"\nScore: {score}/100  ({len(errors)} errors, {len(warns)} warnings)")
        if errors:
            print("Fix errors before publishing.")
        elif warns:
            print("Publishable; warnings are where quality is won.")
        else:
            print("Clean. Ship it.")
    sys.exit(1 if errors else 0)



# --- v1.1 additions: --fix, --stale-check, --trigger-sim, --registry ---

def apply_fixes(skill_dir: Path):
    """Mechanical fixes only: version stub, LICENSE, folder rename note."""
    done = []
    skill_md = skill_dir / "SKILL.md"
    if skill_md.exists():
        text = skill_md.read_text(encoding="utf-8")
        fm, _ = parse_frontmatter(text)
        if fm is not None and "version" not in fm:
            text = text.replace("---\n", "---\nversion: 0.1.0\n", 1)
            skill_md.write_text(text, encoding="utf-8")
            done.append("added version: 0.1.0 stub to SKILL.md frontmatter")
        if fm and fm.get("name") and fm["name"] != skill_dir.name:
            done.append(f"NOTE: rename folder '{skill_dir.name}' to "
                        f"'{fm['name']}' manually (not done automatically)")
    if not any(p.name.upper().startswith("LICENSE") for p in skill_dir.iterdir()):
        (skill_dir / "LICENSE").write_text(
            "MIT License\n\nCopyright (c) 2026 TODO-YOUR-NAME\n\n"
            "Permission is hereby granted, free of charge, to any person "
            "obtaining a copy of this software and associated documentation "
            "files (the \"Software\"), to deal in the Software without "
            "restriction, including without limitation the rights to use, "
            "copy, modify, merge, publish, distribute, sublicense, and/or "
            "sell copies of the Software, and to permit persons to whom the "
            "Software is furnished to do so, subject to the following "
            "conditions:\n\nThe above copyright notice and this permission "
            "notice shall be included in all copies or substantial portions "
            "of the Software.\n\nTHE SOFTWARE IS PROVIDED \"AS IS\", WITHOUT "
            "WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT "
            "LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A "
            "PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE "
            "AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES "
            "OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR "
            "OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE "
            "SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.\n",
            encoding="utf-8")
        done.append("created LICENSE (MIT) — replace TODO-YOUR-NAME")
    return done


def stale_check(installed: Path, upstream: Path):
    def version_of(d):
        md = d / "SKILL.md"
        if not md.exists():
            return None
        fm, _ = parse_frontmatter(md.read_text(encoding="utf-8", errors="replace"))
        return (fm or {}).get("version")
    vi, vu = version_of(installed), version_of(upstream)
    if vi is None or vu is None:
        return f"cannot compare: installed={vi} upstream={vu} (missing version)"
    def key(v):
        return tuple(int(x) for x in re.findall(r"\d+", v)[:3]) or (0,)
    if key(vi) < key(vu):
        return f"STALE: installed {vi} < upstream {vu} — update the copy"
    if key(vi) > key(vu):
        return f"installed {vi} is AHEAD of upstream {vu} (local changes?)"
    return f"up to date: {vi}"


def trigger_sim(skill_dir: Path, phrases):
    md = skill_dir / "SKILL.md"
    fm, _ = parse_frontmatter(md.read_text(encoding="utf-8", errors="replace"))
    desc = (fm or {}).get("description", "").lower()
    desc_words = set(re.findall(r"[a-z]{3,}", desc))
    rows = []
    for p in phrases:
        words = set(re.findall(r"[a-z]{3,}", p.lower()))
        hit = words & desc_words
        score = round(100 * len(hit) / len(words)) if words else 0
        rows.append((score, p, sorted(hit)))
    return rows


def registry_check(name):
    """Best-effort duplicate lookup via the public GitHub search API."""
    import urllib.parse
    import urllib.request
    q = urllib.parse.quote(f"{name} agent skill")
    url = f"https://api.github.com/search/repositories?q={q}&per_page=5"
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json",
                                               "User-Agent": "skill-audit"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.load(r)
    except Exception as e:  # offline / rate-limited: report, never guess
        return [f"registry lookup unavailable ({type(e).__name__}); "
                "check manually before publishing"]
    total = data.get("total_count", 0)
    lines = [f"GitHub search '{name} agent skill': {total} repositories"]
    for item in data.get("items", []):
        lines.append(f"  - {item['full_name']} ({item['stargazers_count']} stars)")
    if total == 0:
        lines.append("  no obvious duplicates; name looks available")
    return lines

if __name__ == "__main__":
    main()
