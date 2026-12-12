# The project video

`build.py` turns `script.md` into the 4:59 video:
- the narration is spoken by macOS `say`, with each scene fitted to its seconds;
- the captions are burned in;
- the app's scenes are recorded from a headless Chrome over the DevTools protocol;
- the paper's figure and tables are rendered from `paper/`.

Nothing opens on screen, and no screen-recording permission is needed.

```
uv run --env-file .env python tools/video/build.py all
```

Each stage can be run alone: `speech`, `stills`, `footage` and `assemble`. The output goes to
`~/Desktop/Medivade-video-4m59s.mp4`, with its captions in a `.srt` beside it.

- **`--paper`:** names the paper folder to render. The model study's tables live on
  `feat/paper-models` until it is merged.
- **`--scenes`:** records only some of the app's scenes, for example `--scenes trace,review`.

**Cost.** Only the `live` scene costs money. It runs P once on Claude Haiku 5.5 through
`budget.live.toml`, at about half a cent, and allows at most six attempts.

**When the narration must change.** The narration of scene 4 describes the recorded run. If a
new live run takes another path, rewrite that paragraph to match it.
