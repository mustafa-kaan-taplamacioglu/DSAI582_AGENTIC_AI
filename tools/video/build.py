"""Build the project video from `tools/video/script.md`: 1920x1080, burned-in captions, and as
long as the script's seconds add up to (299 s, so 4:59).

Stages, each cached in the work folder:
- `speech`: each scene's narration with macOS `say`, fitted to the scene's seconds, and the
  captions (SRT);
- `stills`: the title, problem and closing cards (HTML, headless Chrome) and the paper's
  architecture figure and tables (standalone LaTeX, `tectonic`, `qlmanage`);
- `footage`: the app on port 8599, driven by Chrome's DevTools protocol and recorded frame by
  frame. Its New case scene runs P live, which makes paid calls through `budget.live.toml`;
- `assemble`: each scene cut to its exact seconds, the narration and the captions, with ffmpeg.

Run from the repo root: `uv run --env-file .env python tools/video/build.py all`."""

import argparse
import asyncio
import base64
import html
import itertools
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from websockets.asyncio.client import ClientConnection, connect

REPO = Path(__file__).resolve().parents[2]
SCRIPT = Path(__file__).resolve().parent / "script.md"
CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
APP_PORT = 8599
DEBUG_PORT = 9333
WIDTH, HEIGHT, FPS = 1920, 1080, 30
LEAD = 0.35
"""Seconds of silence before and after each scene's narration."""
FADE = 0.3
FONT = "/System/Library/Fonts/Helvetica.ttc"
ANSWER = "What matters most to me is that the down payment stays under 8,500 TL."
"""The patient's answer to P's question in the New case scene (README, the video outline)."""
MAX_LIVE_RUNS = 6
"""Paid live runs allowed for one build (the plan's cap, about $0.05 in all)."""

BRACES = re.compile(r"\{([^|}]*)\|([^}]*)\}")
SENTENCE = re.compile(r"(?<=[.!?])\s+")
HEADING = re.compile(r"^## (\d+) (\w+) \| (\d+)$")


@dataclass(frozen=True)
class Line:
    spoken: str
    shown: str


@dataclass(frozen=True)
class Scene:
    number: int
    name: str
    seconds: int
    lines: tuple[Line, ...]

    @property
    def spoken(self) -> str:
        return " ".join(line.spoken for line in self.lines)


@dataclass(frozen=True)
class Script:
    voice: str
    scenes: tuple[Scene, ...]


def parse_script(path: Path) -> Script:
    text = re.sub(r"<!--.*?-->", "", path.read_text(), flags=re.S)
    voice = re.search(r"^voice: (\S+)$", text, flags=re.M)
    if voice is None:
        raise ValueError(f"{path} names no voice")
    scenes: list[Scene] = []
    heading: tuple[int, str, int] | None = None
    body: list[str] = []

    def close() -> None:
        if heading is None:
            return
        raw = " ".join(" ".join(body).split())
        lines = tuple(
            Line(spoken=BRACES.sub(r"\1", s), shown=html.unescape(BRACES.sub(r"\2", s)))
            for s in SENTENCE.split(raw)
            if s
        )
        if not lines:
            raise ValueError(f"scene {heading[0]} has no narration")
        scenes.append(Scene(number=heading[0], name=heading[1], seconds=heading[2], lines=lines))

    for line in text.splitlines():
        found = HEADING.match(line)
        if found:
            close()
            heading = (int(found.group(1)), found.group(2), int(found.group(3)))
            body = []
        elif heading is not None:
            body.append(line)
    close()
    return Script(voice=voice.group(1), scenes=tuple(scenes))


def run(command: list[str], cwd: Path | None = None) -> str:
    done = subprocess.run(command, cwd=cwd, capture_output=True, text=True)
    if done.returncode != 0:
        raise RuntimeError(f"{command[0]} failed ({done.returncode}): {done.stderr[-2000:]}")
    return done.stdout


def duration(path: Path) -> float:
    out = run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]
    )
    return float(out.strip())


# --- speech and captions -------------------------------------------------------------------


def _say(voice: str, rate: float, text: str, out: Path) -> float:
    run(["say", "-v", voice, "-r", f"{rate:.0f}", "-o", str(out), text])
    return duration(out)


def _fit(voice: str, text: str, target: float, out: Path) -> tuple[float, float]:
    """The speaking rate whose speech lasts `target` seconds: `say`'s length falls as the rate
    rises, but not in proportion, so the rate is found by bisection."""
    low, high = 120.0, 420.0
    rate, spoken = high, 0.0
    for _ in range(12):
        rate = (low + high) / 2
        spoken = _say(voice, rate, text, out)
        if abs(spoken - target) < 0.2:
            break
        if spoken > target:
            low = rate
        else:
            high = rate
    return rate, spoken


def speech(script: Script, work: Path) -> None:
    """Each scene's narration as a WAV of exactly its seconds, and the captions."""
    folder = work / "speech"
    folder.mkdir(parents=True, exist_ok=True)
    captions: list[tuple[float, float, str]] = []
    start = 0.0
    for scene in script.scenes:
        target = scene.seconds - 2 * LEAD
        words = len(scene.spoken.split())
        raw = folder / f"{scene.number}.aiff"
        rate, spoken = _fit(script.voice, scene.spoken, target, raw)
        tempo = spoken / target
        if not 0.9 <= tempo <= 1.1:
            raise RuntimeError(f"scene {scene.number}: speech {spoken:.2f}s for {target:.2f}s")
        lead_ms = int(LEAD * 1000)
        run(
            [
                "ffmpeg", "-y", "-v", "error", "-i", str(raw),
                "-af", f"atempo={tempo:.5f},adelay={lead_ms}:all=1,apad",
                "-t", str(scene.seconds), "-ar", "48000", "-ac", "1",
                str(folder / f"{scene.number}.wav"),
            ]
        )  # fmt: skip
        print(f"speech {scene.number} {scene.name}: {words} words at {rate:.0f} wpm, x{tempo:.3f}")
        captions += _captions(scene, start + LEAD, target)
        start += scene.seconds
    _write_srt(captions, work / "captions.srt")


def _chunks(text: str, limit: int = 13) -> list[str]:
    """A caption line at a time: a sentence split at commas, then by words, at most `limit`."""
    pieces: list[str] = []
    for part in re.split(r"(?<=[,;])\s+", text):
        words = part.split()
        while len(words) > limit:
            pieces.append(" ".join(words[:limit]))
            words = words[limit:]
        if words:
            if pieces and len(pieces[-1].split()) + len(words) <= limit:
                pieces[-1] += " " + " ".join(words)
            else:
                pieces.append(" ".join(words))
    return pieces


def _captions(scene: Scene, start: float, length: float) -> list[tuple[float, float, str]]:
    """Captions timed by the spoken characters of each sentence, then of each piece."""
    total = sum(len(line.spoken) for line in scene.lines)
    found: list[tuple[float, float, str]] = []
    at = start
    for line in scene.lines:
        span = length * len(line.spoken) / total
        pieces = _chunks(line.shown)
        weight = sum(len(p) for p in pieces)
        for piece in pieces:
            step = span * len(piece) / weight
            found.append((at, at + step, piece))
            at += step
    return found


def _stamp(seconds: float) -> str:
    ms = round(seconds * 1000)
    return f"{ms // 3_600_000:02d}:{ms // 60_000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def _write_srt(captions: list[tuple[float, float, str]], path: Path) -> None:
    blocks = [
        f"{i}\n{_stamp(a)} --> {_stamp(b)}\n{text}\n"
        for i, (a, b, text) in enumerate(captions, start=1)
    ]
    path.write_text("\n".join(blocks))


# --- stills --------------------------------------------------------------------------------

CARD_STYLE = """
body{margin:0;width:1920px;height:1080px;background:linear-gradient(135deg,#0f2a44,#1f5f7a);
font-family:Helvetica,Arial,sans-serif;color:#fff;display:flex;flex-direction:column;
justify-content:center;padding:0 140px;box-sizing:border-box}
h1{font-size:92px;margin:0 0 18px}h2{font-size:44px;font-weight:400;margin:0 0 60px;color:#cfe6f2}
p{font-size:34px;margin:6px 0;color:#e8f3f8}.grid{display:grid;grid-template-columns:1fr 1fr;
gap:28px}.tile{background:rgba(255,255,255,.1);border-radius:18px;padding:30px 34px;font-size:34px;
line-height:1.35}.tile b{display:block;font-size:40px;margin-bottom:8px;color:#fff}
.small{font-size:28px;color:#b9d7e6}
"""
CARDS = {
    "title": """<h1>Medivade</h1>
<h2>A multi-agent planner for rule-compliant healthcare payment plans</h2>
<p>Mustafa Kaan Taplamac&#305;o&#287;lu</p>
<p class="small">DSAI 582 Agentic AI · Institute of Data Science and Artificial Intelligence ·
Bo&#287;azi&#231;i University</p>""",
    "problem": """<h2 style="margin-bottom:40px">The task</h2><div class="grid">
<div class="tile"><b>A short request</b>"I need physiotherapy after knee surgery; I can pay
at most 2,000 TL a month."</div>
<div class="tile"><b>A plan that fits</b>The budget, the clinic's financing products, the
consumer-credit rules, taxes and limits</div>
<div class="tile"><b>Hidden preferences</b>Some surface only when a plan breaks them: ask,
offer, take counters, revise</div>
<div class="tile"><b>Health data walled off</b>A health note may shape the treatment, never the
credit decision</div></div>""",
    "engines": """<h2 style="margin-bottom:24px">The seven models: hosts and prices</h2>
<style>.m td,.m th{padding:8px 18px}.m .r{text-align:right}</style>
<table class="m" style="font-size:26px;border-collapse:collapse;text-align:left">
<tr><th>Model</th><th>Served by</th><th class="r">US$ per M tokens, in / out</th></tr>
<tr><td>Claude Haiku 5.5</td>
<td>Anthropic Messages API</td>
<td class="r">0.10 / 0.50</td></tr>
<tr><td>GPT-6 Luna</td>
<td>OpenAI Responses API</td>
<td class="r">0.10 / 0.50</td></tr>
<tr><td>DeepSeek-V4.1-Flash-1017</td>
<td>OpenRouter, pinned to DeepInfra (FP8)</td>
<td class="r">0.15 / 0.60</td></tr>
<tr><td>MiMo-V2.6-Flash</td>
<td>OpenRouter, pinned to Xiaomi</td>
<td class="r">0.14 / 0.28</td></tr>
<tr><td>Qwen3.8-Flash</td>
<td>OpenRouter, pinned to Alibaba</td>
<td class="r">0.15 / 0.47</td></tr>
<tr><td>GLM-5.3-Flash</td>
<td>OpenRouter, pinned to Z.ai</td>
<td class="r">0.15 / 0.50</td></tr>
<tr><td>qwen3.5:4b, local</td>
<td>Ollama on the laptop: 4-bit, 16,384-token context</td>
<td class="r">0 / 0</td></tr>
</table>
<p class="small" style="margin-top:28px">Thinking off for every model but GLM (its lowest level) ·
OpenRouter: one pinned host, no fallback, data collection denied</p>""",
    "limits": """<h2 style="margin-bottom:40px">Limitations and Further Improvements
(paper, Section IX)</h2>
<div class="grid">
<div class="tile"><b>The tasks and the patient</b>Synthetic tasks, a rule-based patient · next: real
requests, a person in the patient's place</div>
<div class="tile"><b>The prompts and the models</b>Tuned on Haiku 5.5 alone; the local model's
token estimate · next: per-model prompts, its own tokenizer</div>
<div class="tile"><b>Measurement</b>Little power for P against S · next: harder tasks and an
equivalence test</div>
<div class="tile"><b>The design</b>A task graph written once; a keep rule measured once · next:
re-planning, a re-measured champion, a paired test</div></div>""",
    "close": """<h1 style="font-size:72px">Reproducible by construction</h1>
<p>Code frozen by git tags · two pre-registrations, every deviation listed</p>
<p>Every number in the paper generated from the result files, checked by a test</p>
<p>The results rebuild offline, with no API key and no local model</p>
<p class="small" style="margin-top:50px">Code, results and the IEEE paper are in the repository ·
Thank you</p>""",
}
LATEX = {
    "architecture": ("Fig. 1: the architecture of P", None),
    "main": ("The main evaluation: 200 test tasks, run 0", "table-main.tex"),
    "models": ("Seven models: P and S, self-improvement off and on", "table-models.tex"),
    "loops": ("Each self-improvement loop (held-out successes of 50)", "table-loops.tex"),
    "tests": ("The two confirmatory families (McNemar, Holm)", "table-tests.tex"),
}


def _card(name: str, out: Path, work: Path) -> None:
    page = work / f"card-{name}.html"
    page.write_text(
        f"<!doctype html><meta charset=utf-8><style>{CARD_STYLE}</style><body>{CARDS[name]}"
    )
    run(
        [
            str(CHROME), "--headless=new", "--disable-gpu", "--hide-scrollbars",
            f"--user-data-dir={work / 'chrome-cards'}", f"--window-size={WIDTH},{HEIGHT}",
            f"--screenshot={out}", page.as_uri(),
        ]
    )  # fmt: skip


def _latex(name: str, out: Path, work: Path, paper: Path) -> None:
    title, table = LATEX[name]
    if table is None:
        body = f"\\input{{{paper / 'figures' / 'architecture.tex'}}}"
        packages = "\\usepackage{tikz}\n\\usetikzlibrary{patterns,positioning,fit}"
    else:
        body = f"\\footnotesize\\input{{{paper / 'generated' / table}}}"
        packages = "\\usepackage{amsmath}"
    source = work / f"{name}.tex"
    source.write_text(
        "\\documentclass[border=14pt]{standalone}\n\\usepackage[T1]{fontenc}\n"
        "\\usepackage{mathptmx}\n\\usepackage{booktabs}\n"
        f"{packages}\n\\begin{{document}}\n{body}\n\\end{{document}}\n"
    )
    run(["tectonic", "-X", "compile", str(source)], cwd=work)
    run(["qlmanage", "-t", "-s", "3200", "-o", str(work), str(source.with_suffix(".pdf"))])
    rendered = work / f"{name}.pdf.png"
    _frame(Image.open(rendered), title, out)


def _frame(image: Image.Image, title: str, out: Path) -> None:
    """The image on a white 1920x1080 canvas under a title bar."""
    canvas = Image.new("RGB", (WIDTH, HEIGHT), "white")
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0, 0, WIDTH, 110), fill="#0f2a44")
    draw.text((60, 30), title, fill="white", font=ImageFont.truetype(FONT, 46))
    room_w, room_h = WIDTH - 120, HEIGHT - 110 - 120
    picture = image.convert("RGB")
    scale = min(room_w / picture.width, room_h / picture.height)
    size = (round(picture.width * scale), round(picture.height * scale))
    picture = picture.resize(size, Image.Resampling.LANCZOS)
    canvas.paste(picture, ((WIDTH - size[0]) // 2, 110 + (HEIGHT - 110 - 80 - size[1]) // 2))
    canvas.save(out)


def stills(work: Path, paper: Path) -> None:
    folder = work / "stills"
    folder.mkdir(parents=True, exist_ok=True)
    for name in CARDS:
        _card(name, folder / f"{name}.png", work)
    for name in LATEX:
        _latex(name, folder / f"{name}.png", work, paper)
    print(f"stills: {sorted(p.name for p in folder.glob('*.png'))}")


# --- footage -------------------------------------------------------------------------------


@dataclass
class Recorder:
    """Screencast frames with their timestamps and the driver's mode when they arrived."""

    folder: Path
    on: bool = False
    mode: str = "show"
    frames: list[tuple[float, str, str]] = field(default_factory=list)


class Cdp:
    """A minimal Chrome DevTools Protocol client on one page target."""

    def __init__(self, ws: ClientConnection, recorder: Recorder) -> None:
        self.ws = ws
        self.recorder = recorder
        self.next_id = 0
        self.waiting: dict[int, asyncio.Future[dict[str, object]]] = {}
        self.reader = asyncio.create_task(self._read())

    async def _read(self) -> None:
        async for raw in self.ws:
            message = json.loads(raw)
            if not isinstance(message, dict):
                continue
            ident = message.get("id")
            if isinstance(ident, int) and ident in self.waiting:
                self.waiting.pop(ident).set_result(message)
            elif message.get("method") == "Page.screencastFrame":
                params = message.get("params")
                if isinstance(params, dict):
                    await self._frame(params)

    async def _frame(self, params: dict[str, object]) -> None:
        session = params.get("sessionId")
        data, meta = params.get("data"), params.get("metadata")
        if self.recorder.on and isinstance(data, str) and isinstance(meta, dict):
            stamp = meta.get("timestamp")
            if isinstance(stamp, int | float):
                n = len(self.recorder.frames)
                path = self.recorder.folder / f"{n:05d}.jpg"
                path.write_bytes(base64.b64decode(data))
                self.recorder.frames.append((float(stamp), self.recorder.mode, path.name))
        await self.ws.send(
            json.dumps(
                {
                    "id": self._id(),
                    "method": "Page.screencastFrameAck",
                    "params": {"sessionId": session},
                }
            )
        )

    def _id(self) -> int:
        self.next_id += 1
        return self.next_id

    async def call(self, method: str, params: dict[str, object] | None = None) -> dict[str, object]:
        ident = self._id()
        future: asyncio.Future[dict[str, object]] = asyncio.get_running_loop().create_future()
        self.waiting[ident] = future
        await self.ws.send(json.dumps({"id": ident, "method": method, "params": params or {}}))
        reply = await asyncio.wait_for(future, timeout=60)
        if "error" in reply:
            raise RuntimeError(f"{method}: {reply['error']}")
        result = reply.get("result")
        return result if isinstance(result, dict) else {}

    async def js(self, expression: str) -> object:
        found = await self.call(
            "Runtime.evaluate",
            {"expression": expression, "returnByValue": True, "awaitPromise": True},
        )
        value = found.get("result")
        return value.get("value") if isinstance(value, dict) else None

    async def has_text(self, text: str) -> bool:
        return bool(await self.js(f"document.body.innerText.includes({json.dumps(text)})"))

    async def wait_text(self, text: str, timeout: float = 60) -> None:
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            if await self.has_text(text):
                return
            await asyncio.sleep(0.5)
        raise TimeoutError(f"no {text!r} on the page after {timeout:.0f}s")

    async def click(self, text: str, selector: str = "button, [role=tab], label, a") -> bool:
        expression = f"""(() => {{
          const want = {json.dumps(text)};
          const all = [...document.querySelectorAll({json.dumps(selector)})];
          const el = all.find(e => e.innerText && e.innerText.trim() === want)
                  || all.find(e => e.innerText && e.innerText.includes(want));
          if (!el) return false;
          el.scrollIntoView({{block: 'center'}});
          el.click();
          return true;
        }})()"""
        return bool(await self.js(expression))

    async def type_into(self, label: str, text: str) -> bool:
        expression = f"""(() => {{
          const el = document.querySelector({json.dumps(f'input[aria-label="{label}"]')});
          if (!el) return false;
          el.scrollIntoView({{block: 'center'}});
          el.focus();
          return true;
        }})()"""
        if not await self.js(expression):
            return False
        for word in text.split(" "):
            await self.call("Input.insertText", {"text": word + " "})
            await asyncio.sleep(0.08)
        return True

    async def choose(self, label: str, text: str) -> bool:
        """Pick a selectbox option: open the box labelled `label`, type, press Enter."""
        expression = f"""(() => {{
          const boxes = [...document.querySelectorAll('[data-testid="stSelectbox"]')];
          const box = boxes.find(b => b.innerText.trim().startsWith({json.dumps(label)}));
          if (!box) return false;
          const target = box.querySelector('input') || box.querySelector('[role=combobox]');
          target.scrollIntoView({{block: 'center'}});
          target.click();
          target.focus();
          return true;
        }})()"""
        if not await self.js(expression):
            return False
        await asyncio.sleep(0.4)
        await self.call("Input.insertText", {"text": text})
        await asyncio.sleep(0.6)
        for kind in ("keyDown", "keyUp"):
            await self.call(
                "Input.dispatchKeyEvent",
                {"type": kind, "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13},
            )
        await asyncio.sleep(0.5)
        await self.js("document.activeElement && document.activeElement.blur()")
        return True

    async def scroll(self, pixels: int, steps: int = 20, pause: float = 0.08) -> None:
        for _ in range(steps):
            await self.js(
                "(document.querySelector('[data-testid=\"stMain\"]') || document.scrollingElement)"
                f".scrollBy(0, {pixels / steps})"
            )
            await asyncio.sleep(pause)

    async def to_top(self) -> None:
        await self.js(
            "(document.querySelector('[data-testid=\"stMain\"]') || document.scrollingElement)"
            ".scrollTo(0, 0)"
        )

    async def goto(self, path: str, ready: str) -> None:
        await self.call("Page.navigate", {"url": f"http://localhost:{APP_PORT}/{path}"})
        await self.wait_text(ready, timeout=90)
        await asyncio.sleep(1.5)


async def _record(cdp: Cdp, recorder: Recorder, folder: Path) -> None:
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    recorder.folder, recorder.frames, recorder.mode = folder, [], "show"
    recorder.on = True
    await cdp.call(
        "Page.startScreencast",
        {"format": "jpeg", "quality": 85, "maxWidth": WIDTH, "maxHeight": HEIGHT},
    )


async def _stop(cdp: Cdp, recorder: Recorder) -> None:
    await asyncio.sleep(0.5)
    await cdp.call("Page.stopScreencast")
    recorder.on = False
    index = [{"t": t, "mode": m, "file": f} for t, m, f in recorder.frames]
    (recorder.folder / "frames.json").write_text(json.dumps(index))
    print(f"footage {recorder.folder.name}: {len(index)} frames")


async def _live(cdp: Cdp, recorder: Recorder, folder: Path) -> None:
    """New case: the example, sent to P; answer its question, accept its offer, show the trace."""
    for attempt in range(1, MAX_LIVE_RUNS + 1):
        await cdp.goto("new_case", "Fill in an example")
        await _record(cdp, recorder, folder)
        await asyncio.sleep(1.5)
        await cdp.click("Fill in an example")
        await asyncio.sleep(2.0)
        await cdp.scroll(500, steps=15)
        await asyncio.sleep(1.0)
        await cdp.click("Send to P")
        answered = 0
        end = time.monotonic() + 600
        outcome = "timeout"
        while time.monotonic() < end:
            await asyncio.sleep(1.0)
            if await cdp.has_text("Trace written to"):
                outcome = "done"
                break
            if await cdp.has_text("The live run failed") or await cdp.has_text(
                "P ended without a decision"
            ):
                outcome = "failed"
                break
            if await cdp.js("!!document.querySelector('input[aria-label^=\"Your words\"]')"):
                recorder.mode = "show"
                await asyncio.sleep(2.0)
                if await cdp.click("Accept"):
                    await asyncio.sleep(2.0)
                    continue
                if answered < 3 and await cdp.type_into("Your words", ANSWER):
                    answered += 1
                    await asyncio.sleep(0.8)
                    await cdp.click("Send")
                    await asyncio.sleep(2.0)
                continue
            recorder.mode = "wait"
        recorder.mode = "show"
        if outcome != "done":
            await _stop(cdp, recorder)
            print(f"live run {attempt}: {outcome}; retrying")
            continue
        trace = await cdp.js(
            "(document.body.innerText.match(/Trace written to (\\S+\\.jsonl)/) || [])[1] || ''"
        )
        if not isinstance(trace, str) or not trace:
            raise RuntimeError("the live run's trace path is not on the page")
        await asyncio.sleep(2.5)
        await cdp.scroll(700, steps=30, pause=0.12)
        await asyncio.sleep(2.0)
        await cdp.scroll(700, steps=30, pause=0.12)
        await asyncio.sleep(2.0)
        await _stop(cdp, recorder)
        (folder / "trace.txt").write_text(trace + "\n")
        return
    raise RuntimeError(f"no live run finished in {MAX_LIVE_RUNS} attempts")


async def _replay(cdp: Cdp, recorder: Recorder, folder: Path) -> None:
    await cdp.goto("replay", "Replay")
    await _record(cdp, recorder, folder)
    await asyncio.sleep(1.0)
    await cdp.choose("Case", "test-005-r0")
    await asyncio.sleep(3.0)
    await cdp.click("Feedback loop")
    await asyncio.sleep(2.5)
    await cdp.scroll(600, steps=30, pause=0.15)
    await asyncio.sleep(2.0)
    await cdp.scroll(600, steps=30, pause=0.15)
    await asyncio.sleep(2.0)
    await _stop(cdp, recorder)


async def _trace(cdp: Cdp, recorder: Recorder, folder: Path) -> None:
    """The live run's trace in Replay: its task graph, its steps and its feedback loop."""
    trace = Path((folder.parent / "live" / "trace.txt").read_text().strip())
    await cdp.goto("replay", "Replay")
    await cdp.choose("Run", trace.parent.parent.name)
    await asyncio.sleep(3.0)
    shown = f"{trace.stem.rpartition('-r')[0]} · row P"
    if not await cdp.has_text(shown):
        await cdp.choose("Case", trace.stem)
        await asyncio.sleep(3.0)
    await cdp.wait_text(shown, timeout=30)
    await _record(cdp, recorder, folder)
    await asyncio.sleep(1.5)
    await cdp.scroll(500, steps=25, pause=0.12)
    await asyncio.sleep(2.0)
    for tab in ("Steps", "Feedback loop"):
        await cdp.click(tab)
        await asyncio.sleep(2.5)
        await cdp.scroll(400, steps=25, pause=0.12)
        await asyncio.sleep(1.5)
    await _stop(cdp, recorder)


async def _results(cdp: Cdp, recorder: Recorder, folder: Path) -> None:
    await cdp.goto("results", "Results")
    await _record(cdp, recorder, folder)
    await asyncio.sleep(2.0)
    for _ in range(5):
        await cdp.scroll(500, steps=30, pause=0.1)
        await asyncio.sleep(1.2)
    await _stop(cdp, recorder)


async def _review(cdp: Cdp, recorder: Recorder, folder: Path) -> None:
    await cdp.goto("review", "Review queue")
    await _record(cdp, recorder, folder)
    await asyncio.sleep(2.0)
    await cdp.scroll(500, steps=30, pause=0.12)
    await asyncio.sleep(2.0)
    await cdp.scroll(500, steps=30, pause=0.12)
    await asyncio.sleep(2.0)
    await _stop(cdp, recorder)


async def _start(cdp: Cdp, recorder: Recorder, folder: Path) -> None:
    await cdp.goto("start", "Start here")
    await _record(cdp, recorder, folder)
    await asyncio.sleep(2.0)
    for _ in range(4):
        await cdp.scroll(500, steps=30, pause=0.1)
        await asyncio.sleep(1.2)
    await _stop(cdp, recorder)


SCENES = {
    "start": _start,
    "live": _live,
    "trace": _trace,
    "replay": _replay,
    "results": _results,
    "review": _review,
}
"""Recorded in this order; `trace` opens the trace `live` wrote."""


def _wait_port(url: str, timeout: float) -> None:
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        try:
            with urllib.request.urlopen(url, timeout=2):
                return
        except OSError:
            time.sleep(0.5)
    raise TimeoutError(f"{url} did not answer in {timeout:.0f}s")


async def _drive(work: Path, which: list[str]) -> None:
    listing = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{DEBUG_PORT}/json/list").read())
    pages = [t for t in listing if isinstance(t, dict) and t.get("type") == "page"]
    url = pages[0].get("webSocketDebuggerUrl") if pages else None
    if not isinstance(url, str):
        raise RuntimeError("Chrome has no page to drive")
    recorder = Recorder(folder=work)
    async with connect(url, max_size=2**25) as ws:
        cdp = Cdp(ws, recorder)
        await cdp.call("Page.enable")
        await cdp.call(
            "Emulation.setDeviceMetricsOverride",
            {"width": WIDTH, "height": HEIGHT, "deviceScaleFactor": 1, "mobile": False},
        )
        for name in which:
            await SCENES[name](cdp, recorder, work / "footage" / name)
        cdp.reader.cancel()


def footage(work: Path, which: list[str]) -> None:
    """Start the app and Chrome, record the named scenes, stop both."""
    env = os.environ | {"STREAMLIT_SERVER_PORT": str(APP_PORT)}
    app = subprocess.Popen(
        [sys.executable, "-m", "medivade.cli", "app"],
        cwd=REPO,
        env=env,
        stdout=(work / "app.log").open("w"),
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    chrome = subprocess.Popen(
        [
            str(CHROME), "--headless=new", f"--remote-debugging-port={DEBUG_PORT}",
            f"--user-data-dir={work / 'chrome-drive'}", f"--window-size={WIDTH},{HEIGHT}",
            "--hide-scrollbars", "--mute-audio", "--no-first-run", "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )  # fmt: skip
    try:
        _wait_port(f"http://localhost:{APP_PORT}", 60)
        _wait_port(f"http://127.0.0.1:{DEBUG_PORT}/json/version", 30)
        asyncio.run(_drive(work, which))
    finally:
        for process in (chrome, app):
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            process.wait(timeout=30)


# --- assembly ------------------------------------------------------------------------------

LAYOUT: dict[str, list[tuple[str, float]]] = {
    "title": [("still:title", 1.0)],
    "problem": [("still:problem", 1.0)],
    "architecture": [("still:architecture", 1.0)],
    "start": [("footage:start", 1.0)],
    "live": [("footage:live", 0.7), ("footage:trace", 0.3)],
    "replay": [("footage:replay", 1.0)],
    "evaluation": [("footage:results", 0.45), ("still:main", 0.55)],
    "models": [
        ("still:engines", 0.2),
        ("still:models", 0.3),
        ("still:loops", 0.28),
        ("still:tests", 0.22),
    ],
    "limits": [("still:limits", 1.0)],
    "review": [("footage:review", 1.0)],
    "close": [("still:close", 1.0)],
}
"""What each scene shows, and the share of its seconds each part takes."""
ENCODE = [
    "-c:v",
    "libx264",
    "-pix_fmt",
    "yuv420p",
    "-r",
    str(FPS),
    "-preset",
    "medium",
    "-crf",
    "20",
]


def _still_clip(image: Path, seconds: float, out: Path) -> None:
    frames = round(seconds * FPS)
    zoom = f"zoompan=z='1+0.06*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
    run(
        [
            "ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", str(image),
            "-vf", f"scale={WIDTH * 2}:{HEIGHT * 2},{zoom}:d={frames}:s={WIDTH}x{HEIGHT}:fps={FPS}",
            "-frames:v", str(frames), *ENCODE, str(out),
        ]
    )  # fmt: skip


def _footage_clip(folder: Path, seconds: float, out: Path) -> None:
    """The frames retimed: waiting for P runs eight times faster, then all is scaled to fit."""
    index = json.loads((folder / "frames.json").read_text())
    stamps = [(float(f["t"]), str(f["mode"]), str(f["file"])) for f in index]
    if len(stamps) < 2:
        raise RuntimeError(f"{folder} holds too few frames")
    held = [(b[0] - a[0]) / (8 if a[1] == "wait" else 1) for a, b in itertools.pairwise(stamps)] + [
        1.0
    ]
    scale = seconds / sum(held)
    lines = []
    for (_, _, name), hold in zip(stamps, held, strict=True):
        lines += [f"file '{folder / name}'", f"duration {max(hold * scale, 1 / FPS):.4f}"]
    lines.append(f"file '{folder / stamps[-1][2]}'")
    listing = folder / "concat.txt"
    listing.write_text("\n".join(lines) + "\n")
    run(
        [
            "ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
            "-vf", f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=decrease,"
            f"pad={WIDTH}:{HEIGHT}:(ow-iw)/2:(oh-ih)/2:white,fps={FPS},"
            f"tpad=stop_mode=clone:stop_duration={seconds}",
            "-t", f"{seconds:.3f}", *ENCODE, str(out),
        ]
    )  # fmt: skip


def _concat(listing: Path, out: Path) -> None:
    command = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(listing)]
    run([*command, "-c", "copy", str(out)])


def assemble(script: Script, work: Path, out: Path) -> None:
    clips = work / "clips"
    clips.mkdir(parents=True, exist_ok=True)
    parts: list[Path] = []
    for scene in script.scenes:
        pieces = []
        for i, (source, share) in enumerate(LAYOUT[scene.name]):
            kind, name = source.split(":")
            piece = clips / f"{scene.number}-{i}.mp4"
            seconds = scene.seconds * share
            if kind == "still":
                _still_clip(work / "stills" / f"{name}.png", seconds, piece)
            else:
                _footage_clip(work / "footage" / name, seconds, piece)
            pieces.append(piece)
        joined = clips / f"{scene.number}.mp4"
        listing = clips / f"{scene.number}.txt"
        listing.write_text("".join(f"file '{p}'\n" for p in pieces))
        faded = f"fade=t=in:st=0:d={FADE},fade=t=out:st={scene.seconds - FADE}:d={FADE}"
        run(
            [
                "ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
                "-vf", faded, "-t", str(scene.seconds), *ENCODE, str(joined),
            ]
        )  # fmt: skip
        parts.append(joined)
    video = work / "video.mp4"
    (work / "video.txt").write_text("".join(f"file '{p}'\n" for p in parts))
    _concat(work / "video.txt", video)
    audio = work / "audio.wav"
    (work / "audio.txt").write_text(
        "".join(f"file '{work / 'speech' / f'{s.number}.wav'}'\n" for s in script.scenes)
    )
    _concat(work / "audio.txt", audio)
    total = sum(s.seconds for s in script.scenes)
    style = (
        "FontName=Helvetica,FontSize=11,PrimaryColour=&H00FFFFFF,BackColour=&H99000000,"
        "BorderStyle=3,Outline=6,Shadow=0,MarginV=14"
    )
    srt = work / "captions.srt"
    run(
        [
            "ffmpeg", "-y", "-v", "error", "-i", str(video), "-i", str(audio),
            "-vf", f"subtitles={srt}:force_style='{style}'",
            *ENCODE, "-c:a", "aac", "-b:a", "160k", "-t", str(total),
            "-movflags", "+faststart", str(out),
        ]
    )  # fmt: skip
    shutil.copy(srt, out.with_suffix(".srt"))
    print(f"wrote {out}: {duration(out):.3f}s")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("stage", choices=["speech", "stills", "footage", "assemble", "all"])
    parser.add_argument("--work", default="/tmp/medivade-video")
    parser.add_argument("--out", default=str(Path.home() / "Desktop" / "Medivade-video-4m59s.mp4"))
    parser.add_argument(
        "--paper",
        default=str(REPO / "paper"),
        help="the paper folder whose figure and generated tables are shown",
    )
    parser.add_argument("--scenes", default=",".join(SCENES), help="footage scenes to record")
    args = parser.parse_args(argv)
    work = Path(args.work)
    work.mkdir(parents=True, exist_ok=True)
    script = parse_script(SCRIPT)
    if args.stage in ("speech", "all"):
        speech(script, work)
    if args.stage in ("stills", "all"):
        stills(work, Path(args.paper).resolve())
    if args.stage in ("footage", "all"):
        footage(work, [s for s in args.scenes.split(",") if s])
    if args.stage in ("assemble", "all"):
        assemble(script, work, Path(args.out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
