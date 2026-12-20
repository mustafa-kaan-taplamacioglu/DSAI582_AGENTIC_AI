# Plan: onboarding in the app, the README and the paper; the code on macOS, Linux and Windows

**Status: done 2026-12-20.** Kaan approved D-1 A, D-2, D-3 and D-4 before the first fix
(`b2b93fd`, 15:56), and that the exact-plan tests run on the reference platform only before
`d0af3ec` (16:14). CI passed on all three platforms at
`53574d4`, where the tag `submission` and the release now point. What was measured and what did
not work is in `.claude/updates.md` (Log, 2026-12-20 evening).

Kaan's request (2026-12-20, 14:26; the final submission is due tonight):

1. Onboarding in the app (the dashboard).
2. The code on GitHub reproducible on the instructor's computer, Mac or Windows, and onboarding
   on GitHub.
3. Onboarding in the paper.
4. Check that every change reached the paper and GitHub, and update what is stale.

The queue runtime files are in `.gitignore` already (`725da3b`, local).

## What was measured (2026-12-20, 14:25-14:55)

- **A fresh clone on this Mac works.** The public repo, cloned at the tag `submission`:
  - `uv sync --locked` exit 0;
  - the gate: 841 passed, mypy clean on 195 files, ruff clean, 787 files formatted;
  - `uv run medivade app` serves the app (health 200).
  - It needs no `.env` and no traces.
- **The README's app command fails on a fresh clone, on every OS.** `uv run --env-file .env
  medivade app` stops with "error: No environment file found at: `.env`" (exit 2) when there is
  no `.env`. The README gives no command that works without one.
- **Windows, from reading the code (not run on Windows):**
  1. **`import fcntl`.** It is a Unix-only module, imported at the top of
     `src/medivade/study/guard.py` and `tools/study_queue.py`. Three test files fail to import
     on Windows: `tests/study/test_study_run.py`, `test_study_improve.py` and
     `test_study_queue.py`. The app and `medivade paper` do not import either file.
  2. **197 text-file calls name no encoding:** 44 in `src`, 31 in `tools`, 122 in `tests`.
     Python 3.12 on Windows then reads and writes in the locale's code page, not UTF-8. The
     prereg files, the catalog and model replies hold non-ASCII text.
     - **Test on this Mac:** with `PYTHONUTF8=0 LC_ALL=en_US.ISO8859-1`, all 841 tests passed.
     - **Not covered:** Latin-1 decodes every byte. Windows' cp1252 has five undefined bytes,
       0x9D among them (the closing double quote `”` is E2 80 9D in UTF-8), so a real Windows
       run may still fail.
  3. **Line endings.** By default Git for Windows checks text files out with CRLF line endings.
     The freeze tests and the task-file tests compare bytes and sha256 hashes.
     - **CRLF checkout on this Mac** (`git -c core.autocrlf=true clone`): 996 files came out
       CRLF and 27 tests failed (freeze hashes, prompt hashes, task files, eval-v2 replays, the
       generated paper files).
     - **Fix, tested:** a `.gitattributes` of `* text=auto eol=lf`, then the same clone. No file
       came out CRLF and 841 tests passed; `git add --renormalize .` changed no file.
  4. **Shell syntax.** Some README commands are POSIX shell: `kill -INT -$(cat ...)`,
     `OLLAMA_CONTEXT_LENGTH=16384 ollama serve`, `brew install tectonic`.
  5. **No Windows-on-ARM install.** OR-Tools 9.15 has no Windows-on-ARM wheel (`uv.lock` lists
     `win_amd64` only), so on Windows only x64 can install.
- **The paper never gives the repository's URL,** and nothing in it says how to install or
  start the code.
- **`docs/rubric.md` is stale:** it says the app has six pages; it has seven.
- **A CI workflow conflicts with D1** ("configuration is TOML"). GitHub reads workflows only
  as YAML, and `tests/test_no_yaml.py` fails on any YAML file. The gate on the branch
  `ci-platforms` failed for that reason, so the branch was not pushed.

## Decisions for Kaan

- **D-1. How Windows is supported.**
  - **A (recommended): native Windows; fix what is shown broken; prove it with CI.**
    1. `.gitattributes`: tested above, it takes the 27 failures to none.
    2. The app starts Python in UTF-8 mode: `-X utf8` in `cli.py::viewer_command`. `cli.py` is
       already an allowed path. Replay then reads traces the same way on every OS.
    3. `fcntl`:
       - `study/guard.py` imports it inside the lock function, so the module imports on
         Windows.
       - The study's queue launcher uses POSIX process groups and stays POSIX-only, as
         documented.
       - Tests that take the study's locks or start its queues run only where `fcntl` exists,
         with that reason. This is a skip, and it is Kaan's call.
    4. If Windows CI shows an encoding failure, add explicit UTF-8 where it fails.
  - **B: the whole class.** A, plus `encoding="utf-8"` on all 197 calls and a test that rejects
    a new call without it.
    - It adds about 1.5 h.
    - It touches about 20 files under `src`; some are not yet in ALLOWED (`review.py`,
      `llm/budget.py`, `pi/proxy.py`).
    - It guards against the cp1252 gap, which the Latin-1 run cannot show.
  - **C: Windows through WSL2 (Ubuntu); CI on Linux and macOS only.** No code change. The
    instructor needs WSL (`wsl --install`, admin rights and a restart).
- **D-2. A CI workflow on GitHub Actions.**
  - What it does: runs the four-command gate on Linux, Windows and macOS for every push. Public
    repositories run it for free.
  - Why: it is the only way to run the code on Windows from here.
  - The exception it needs: `tests/test_no_yaml.py` allows YAML under `.github/workflows/` only.
    That is GitHub's format, not the project's configuration. Any other YAML file still fails,
    and the test is seen failing on such a file.
  - Without it, Windows stays unverified.
- **D-3. The paper.**
  - A short "Getting started" paragraph in Section VII (Reproducibility): the repository's URL
    and the tag, install with `uv sync`, start with `uv run medivade app` and the Start here
    page, which pages need a key, and the platforms the CI checks.
  - The URL also goes in a footnote on the first page.
  - The paper may grow to 16 pages.
- **D-4. The app.**
  - Start here gains a "Before you start" section at the top. It checks this computer live: which
    providers' keys are set (names only, never values), whether Ollama answers, and whether there
    are traces to replay. For each missing piece it gives the command, for macOS/Linux and for
    Windows. It also says what works with no key.
  - The Overview's link to Start here stays.

## Order of work

1. Settle D-2, then push `ci-platforms` and read the three jobs.
2. Make the platform fixes D-1 calls for, until all three jobs pass.
3. README:
   - a Quick start at the top: install uv, clone, `uv sync`, open the app with no key, run the
     gate;
   - the commands for macOS/Linux and for Windows PowerShell;
   - `.env` made from `.env.example` only for live runs;
   - the traces download for Replay;
   - the platforms, and the CI badge.
4. App: the "Before you start" section in `ui/screens/start.py`, with tests; look at it in a
   screenshot.
5. Paper: the paragraph and the URL; build with tectonic; check the page count and that no box
   is overfull.
6. Consistency pass:
   - `docs/rubric.md`: seven pages, Start here, the setup check, the CI;
   - the app's docstring, the README and the paper;
   - `prereg-models.md` notes and `tests/test_freeze.py` ALLOWED for any file under `src` that
     changes.
7. Gate, then merge to `main` and push. Then:
   - wait for CI to pass on `main`;
   - move the tag `submission` to the final commit;
   - in the release, replace the PDF and update the commit its notes name;
   - read everything back: the tag, a signed-out download, sha256.
8. `.claude/updates.md`.

## Risks

- **Windows CI may show more failures than the code reading found.** One candidate:
  `tests/groundtruth/test_generate.py::test_the_cli_regenerates_the_committed_files`
  regenerates the task files byte for byte. The paper (Section VII, Platform) says this holds
  only on macOS on Apple silicon, because CP-SAT may break ties between plans of equal cost
  differently elsewhere.
  - If it fails on Linux or Windows, the honest choice is to run it only on the reference
    platform, with the paper's reason.
  - That is Kaan's call when it is seen. No test is skipped without it.
- **The freeze.** Every changed file under `src` needs an ALLOWED entry and a dated note in
  `prereg-models.md`. None of the planned changes alters behaviour on macOS, where the study
  ran.
- **The paper may reach 16 pages.** The page limit is unknown (Open questions).
- **Time.** If Windows CI does not pass by 19:00, the README sends Windows users through WSL2
  and says native Windows is unverified, and the rest of the plan goes on.
- **The riskiest step** is the tag and release move at the end: it changes what the instructor
  downloads. It is read back signed out, as before.

## Proof

- **CI:** all three jobs pass on the final commit (`gh run view`, read back).
- **Fresh clone:** at the tag on this Mac, the gate passes and `uv run medivade app` serves
  without `.env`.
- **Windows simulations on this Mac:** the Latin-1 locale run and the CRLF checkout pass.
- **YAML rule:** `tests/test_no_yaml.py` is seen failing on a YAML file outside
  `.github/workflows/`.
- **Start here:** a screenshot; the section's tests are seen failing on a known-bad input.
- **PDF:**
  - tectonic exit 0; the page count; no overfull box;
  - the release asset is downloaded signed out and its sha256 is compared.
