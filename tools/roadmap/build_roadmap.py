#!/usr/bin/env python3
"""
Build the loup-postgresql roadmap on the Link-AI board of project `loup-postgres` from
roadmap_data.py, and render it to specs/roadmap.md.

    python3 tools/roadmap/build_roadmap.py --markdown     # write specs/roadmap.md only
    python3 tools/roadmap/build_roadmap.py --board        # create goal, epics, segments, work items
    python3 tools/roadmap/build_roadmap.py --board --propose "why"   # then propose the draft
    python3 tools/roadmap/build_roadmap.py --link         # after a person accepts: items into segments

Resumable: every created object's Link-AI id is recorded under its key in roadmap_ids.json, and a
re-run skips keys already recorded. Runs linkai_bot.py as the current bot of the paired workspace.
"""
import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
import roadmap_data as data  # noqa: E402

IDS = HERE / "roadmap_ids.json"
BOT = os.environ.get("LINKAI_BOT_SCRIPT", str(Path.home() / ".claudex/skills/linkai-skill/linkai/scripts/linkai_bot.py"))


def segment_dates(epic):
    """Split the epic's span into consecutive, equal segment windows."""
    start = dt.date.fromisoformat(epic["start"])
    end = dt.date.fromisoformat(epic["end"])
    n = len(epic["segments"])
    span = (end - start).days + 1
    out = []
    for i in range(n):
        s = start + dt.timedelta(days=span * i // n)
        e = start + dt.timedelta(days=span * (i + 1) // n - 1)
        out.append((s.isoformat(), e.isoformat()))
    return out


PACE = float(os.environ.get("ROADMAP_PACE", "1.5"))  # seconds between calls: Link-AI allows 120 requests a minute per caller


def bot(*args):
    """Run linkai_bot.py --json; return the parsed JSON lines. Waits out rate limits; exits on any other failure."""
    for attempt in range(8):
        time.sleep(PACE)
        run = subprocess.run([sys.executable, BOT, "--json", *args], cwd=ROOT, capture_output=True, text=True)
        if run.returncode == 0:
            return [json.loads(line) for line in run.stdout.splitlines() if line.startswith("{")]
        said = (run.stderr or run.stdout).strip()
        if "rate_limit" not in said:
            break
        time.sleep(30 * (attempt + 1))
    sys.exit("linkai_bot {} failed (rc {}): {}".format(args[:2], run.returncode, said))


def load_ids():
    return json.loads(IDS.read_text()) if IDS.exists() else {}


def save_ids(ids):
    IDS.write_text(json.dumps(ids, indent=1, sort_keys=True) + "\n")


def build_board(propose_why):
    ids = load_ids()
    if "GOAL" not in ids:
        g = data.GOAL
        args = ["goal", "set", g["title"], "--due", g["due"], "--why", g["why"]]
        for d in g["done"]:
            args += ["--done", d]
        found = bot(*args)
        ids["GOAL"] = found[-1].get("id") if found else "set"
        save_ids(ids)
        print("goal set")
    for epic in data.EPICS:
        if epic["key"] not in ids:
            found = bot("epic", "create", epic["title"], "--start", epic["start"], "--end", epic["end"])
            ids[epic["key"]] = next(x["created"] for x in found if x.get("created"))
            save_ids(ids)
            print("epic", epic["key"], ids[epic["key"]])
        for seg, (s, e) in zip(epic["segments"], segment_dates(epic)):
            if seg["key"] not in ids:
                found = bot("segment", "add", ids[epic["key"]], seg["title"], "--start", s, "--end", e)
                ids[seg["key"]] = next(x["segment"] for x in found if x.get("segment"))
                save_ids(ids)
                print("  segment", seg["key"], ids[seg["key"]])
            for key, title, tag, prio, desc in seg["items"]:
                if key in ids:
                    continue
                text = "{}\n\nRoadmap key: {} (epic {}, segment {}). Source: tools/roadmap/roadmap_data.py, specs/roadmap.md.".format(
                    desc, key, epic["key"], seg["key"])
                found = bot("work", "new", title, "--tag", tag, "--priority", prio, "--description", text)
                ids[key] = next(x["created"] for x in found if x.get("created"))
                save_ids(ids)
                bot("epic", "add", ids[epic["key"]], ids[key])
                print("    item", key, ids[key])
    if propose_why:
        print(bot("roadmap", "propose", "--why", propose_why))


def link_segments():
    """After a person accepts the roadmap: put every item into its segment (Link-AI only links to a current roadmap)."""
    ids = load_ids()
    for epic in data.EPICS:
        for seg in epic["segments"]:
            for key, *_ in seg["items"]:
                mark = "link:" + key
                if mark in ids or key not in ids:
                    continue
                bot("segment", "link", ids[seg["key"]], ids[key])
                ids[mark] = ids[seg["key"]]
                save_ids(ids)
                print("linked", key, "->", seg["key"])


def render_markdown():
    ids = load_ids()
    out = ["# loup-postgresql roadmap", "",
           "Generated from `tools/roadmap/roadmap_data.py` by `tools/roadmap/build_roadmap.py --markdown`; do not edit by hand.",
           "The live board is project `loup-postgres` in Link-AI. Item ids appear once the board is built.", "",
           "Title markers: `[Fix A<n>]` built-in fix, `[Optional B<n>]` opt-in improvement (both from "
           "`specs/postgresql-improvements.md`; its class C items are intentionally absent), `[Decision]` maintainer decision.", "",
           "## Goal: " + data.GOAL["title"], "", "Due " + data.GOAL["due"] + ". Done when:", ""]
    out += ["{}. {}".format(i + 1, d) for i, d in enumerate(data.GOAL["done"])]
    out += ["", "## Epics", "", "| Epic | Start | End | Segments | Items |", "| --- | --- | --- | --- | --- |"]
    for epic in data.EPICS:
        n = sum(len(s["items"]) for s in epic["segments"])
        out.append("| {} | {} | {} | {} | {} |".format(epic["title"], epic["start"], epic["end"], len(epic["segments"]), n))
    for epic in data.EPICS:
        out += ["", "## " + epic["title"], "", "{} to {}{}".format(
            epic["start"], epic["end"], " · `{}`".format(ids[epic["key"]]) if epic["key"] in ids else "")]
        for seg, (s, e) in zip(epic["segments"], segment_dates(epic)):
            out += ["", "### {} · {} ({} to {})".format(seg["key"], seg["title"], s, e), "",
                    "| Key | Item | Tag | Priority | Board id |", "| --- | --- | --- | --- | --- |"]
            for key, title, tag, prio, desc in seg["items"]:
                out.append("| {} | {} | {} | {} | {} |".format(key, title.replace("|", "\\|"), tag, prio, ids.get(key, "")))
            for key, title, tag, prio, desc in seg["items"]:
                out.append("")
                out.append("- **{}** {}".format(key, desc))
    (ROOT / "specs" / "roadmap.md").write_text("\n".join(out) + "\n")
    print("wrote specs/roadmap.md")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--board", action="store_true", help="create what is missing on the Link-AI board")
    ap.add_argument("--propose", metavar="WHY", help="propose the draft roadmap after building")
    ap.add_argument("--markdown", action="store_true", help="render specs/roadmap.md")
    ap.add_argument("--link", action="store_true", help="after acceptance: link every item to its segment")
    a = ap.parse_args()
    if not (a.board or a.markdown or a.link):
        ap.error("give --board, --link and/or --markdown")
    if a.board:
        build_board(a.propose)
    if a.link:
        link_segments()
    if a.markdown:
        render_markdown()


if __name__ == "__main__":
    main()
