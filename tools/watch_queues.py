"""Night watcher for the model study's queues: prints one line per event worth acting on.

Events: launcher lines that end a step badly or end a model, a dev run ending, a new spike,
child stop lines, a queue's process group gone, new commits on main, a change of power source,
and a heartbeat every 45 minutes. State (log offsets, last HEAD, last power, groups already
reported) persists in runs/models/queues/watch_state.json, so a re-armed watcher continues where
the last one stopped instead of repeating old events.

Run it under Claude Code's Monitor tool: `python3 -I tools/watch_queues.py`, re-armed every 30
minutes. Standard library only.
"""

import json
import re
import subprocess
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
QUEUES = REPO / "runs" / "models" / "queues"
STATE = QUEUES / "watch_state.json"
NAMES = ("local", "anthropic", "openai", "openrouter")
LAUNCHER = re.compile(
    r"\] (STOPPED|.*COMMIT FAILED|.*: ended \(|.*no edit was kept|.*skipped\.json records|"
    r"queue done|provider unreachable|.*on instructions |.*runs and reports |stopped by SIGINT|"
    r"END .* exit \[[^\]]*[1-9-][^\]]*\]|END \S+ off dev exit|START \S+ spike)"
)
CHILD = re.compile(r"^(stopped \(|refused:|Traceback|Error)")
HEARTBEAT_S = 45 * 60
LOW_BATTERY = 30
"""On battery at or below this percent, a BATTERY LOW event every 5 points: stop the queues
cleanly before the Mac hibernates (prereg deviation 3)."""
CHARGE = re.compile(r"(\d+)%; discharging")


def run(*args: str) -> str:
    return subprocess.run(args, capture_output=True, text=True, check=False).stdout


def main() -> None:
    state = json.loads(STATE.read_text()) if STATE.is_file() else {}
    offsets: dict[str, int] = state.get("offsets", {})
    fresh = not offsets
    head = state.get("head") or run("git", "-C", str(REPO), "rev-parse", "HEAD").strip()
    power = state.get("power", "")
    gone: list[str] = state.get("gone", [])
    low: int = state.get("low", 101)
    beat = time.time()
    while True:
        events: list[str] = []
        for path in sorted(QUEUES.glob("*.log")):
            size = path.stat().st_size
            start = offsets.get(path.name, size if fresh else 0)
            if size > start:
                with path.open("rb") as handle:
                    handle.seek(start)
                    chunk = handle.read(size - start).decode("utf-8", "replace")
                for line in chunk.splitlines():
                    if LAUNCHER.search(line) or CHILD.match(line):
                        events.append(f"{path.stem}: {line.strip()[:220]}")
            offsets[path.name] = size
        fresh = False
        for name in NAMES:
            pgid_file = QUEUES / f"{name}.pgid"
            if pgid_file.is_file():
                pgid = pgid_file.read_text().strip()
                if pgid not in gone and not run("ps", "-o", "pid=", "-g", pgid).strip():
                    events.append(f"QUEUE GONE: {name} (process group {pgid})")
                    gone.append(pgid)
        now_head = run("git", "-C", str(REPO), "rev-parse", "HEAD").strip()
        if now_head and now_head != head:
            log = run("git", "-C", str(REPO), "log", "--format=%h %s", f"{head}..{now_head}")
            events += [f"COMMIT {line}" for line in log.splitlines()]
            head = now_head
        source = run("pmset", "-g", "batt").splitlines()[:1]
        now_power = source[0] if source else "unknown"
        if now_power != power:
            if power:
                events.append(f"POWER: {now_power}")
            power = now_power
        charge = CHARGE.search(run("pmset", "-g", "batt"))
        if charge is None:
            low = 101
        elif int(charge.group(1)) <= LOW_BATTERY and int(charge.group(1)) <= low - 5:
            low = int(charge.group(1))
            events.append(f"BATTERY LOW: {low}% and discharging")
        if time.time() - beat >= HEARTBEAT_S:
            events.append("HEARTBEAT")
            beat = time.time()
        STATE.write_text(
            json.dumps({"offsets": offsets, "head": head, "power": power, "gone": gone, "low": low})
        )
        for event in events:
            print(event, flush=True)
        time.sleep(30)


if __name__ == "__main__":
    main()
