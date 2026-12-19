#!/usr/bin/env python3
"""Collect local Muse memory, persona and skill files into an import bundle.

Read-only. The bundle contains the full text of the user's memory and
persona files, so keep it on this machine and feed it only to the
MUSE优化管理空间 importbundle action.

Usage:
  collect_bundle.py --summary        print counts only, write nothing
  collect_bundle.py [output.json]    write the bundle JSON (default:
                                     ./muse-manager-bundle.json)
"""
import base64
import json
import os
import sys

HOME = os.path.expanduser("~")
SYSTEM_SKILLS = "/opt/muse/skills"
CUSTOM_SKILLS = os.path.join(HOME, "workspace", "custom-skills")


def read_text(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return None


def collect_memory_files():
    files = []
    for name in ("MEMORY.md", "USER.md"):
        text = read_text(os.path.join(HOME, name))
        if text is not None:
            files.append({"path": name, "content": text})
    memory_dir = os.path.join(HOME, "memory")
    for root, _dirs, names in os.walk(memory_dir):
        for name in sorted(names):
            if name.endswith(".md"):
                full = os.path.join(root, name)
                text = read_text(full)
                if text is not None:
                    rel = os.path.relpath(full, HOME)
                    files.append({"path": rel, "content": text})
    return files


def collect_standing_files():
    files = []
    kinds = {"SOUL.md": "persona", "IDENTITY.md": "persona",
             "AGENTS.md": "working_agreement"}
    for name, kind in kinds.items():
        text = read_text(os.path.join(HOME, name))
        if text is not None:
            files.append({"path": name, "kind": kind, "content": text})
    return files


def collect_skills(base, source):
    skills = []
    if not os.path.isdir(base):
        return skills
    for name in sorted(os.listdir(base)):
        skill_md = os.path.join(base, name, "SKILL.md")
        text = read_text(skill_md)
        if text is None:
            continue
        entry = {"name": name, "source": source, "skill_md": text}
        yaml_text = read_text(os.path.join(base, name, "skill.yaml"))
        if yaml_text is not None:
            entry["skill_yaml"] = yaml_text
        skills.append(entry)
    return skills


def main():
    memory_files = collect_memory_files()
    standing_files = collect_standing_files()
    skills = (collect_skills(SYSTEM_SKILLS, "system")
              + collect_skills(CUSTOM_SKILLS, "custom"))
    summary = {
        "memory_files": len(memory_files),
        "standing_files": len(standing_files),
        "system_skills": sum(1 for s in skills if s["source"] == "system"),
        "custom_skills": sum(1 for s in skills if s["source"] == "custom"),
        "skills_total": len(skills),
    }
    if "--summary" in sys.argv:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return
    bundle = {
        "format": "muse-optimization-manager-bundle/v1",
        "summary": summary,
        "memory_files": memory_files,
        "standing_files": standing_files,
        "skills": skills,
    }
    raw = json.dumps(bundle, ensure_ascii=False).encode("utf-8")
    payload = {"bundle_base64": base64.b64encode(raw).decode("ascii"),
               "summary": summary}
    out = next((a for a in sys.argv[1:] if not a.startswith("-")),
               "muse-manager-bundle.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False)
    print(f"wrote {out}: {json.dumps(summary, ensure_ascii=False)}")
    print("This file contains full memory and persona text. "
          "Keep it local, delete it after import.")


if __name__ == "__main__":
    main()
