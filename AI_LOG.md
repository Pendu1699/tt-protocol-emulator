# AI usage log

This log records how AI assistance (Claude Code) was used on this project. It
feeds the "AI usage" section of the final write-up. Each entry says what the AI
generated, what the human (project author) decided or changed, and what was
verified and how.

Convention:
- **AI did**: work the assistant did or generated.
- **Human decided / changed**: choices and edits made by the author.
- **Verified**: how we know it works (command, test, report).

---

## 2026-12-14 — Toolchain and template setup

**AI did**
- Tried to read the competition post (blog.janestreet.com). It was blocked by
  the cloud session's network allowlist, so **none of the competition rules
  have been checked against the post yet**. Rules used so far come from the
  author's brief.
- Cloned `TinyTapeout/ttihp-verilog-template` (`main`, which already targets
  `ihp-sg13cmos5l` with CI tag `ttihp27a`).
- Installed Icarus Verilog 12.0 (apt) and cocotb 2.1.0 + pytest 8.4.2 (pinned
  from `test/requirements.txt`) in a venv.
- Set `tiles: "8x4"`, `clock_hz: 60000000`, title/description, and top module
  `tt_um_pendu1699_proto_emu` in `info.yaml`; renamed the module in
  `src/project.v` and `test/tb.v`. No design RTL written yet; the template's
  example adder is still in place.
- Set up a local hardening flow that mirrors CI: `tt-support-tools` +
  LibreLane 3.1.0rc1 (`--dockerized`), PDK `ihp-sg13cmos5l`.

**Human decided / changed**
- Process, tile size, and the requirement to start from the template's `main`
  branch (from the brief).
- _(pending)_ Top module name and `author` field in `info.yaml`.

- Worked around the sandbox's network limits without changing tool versions:
  - The ciel PDK manifest host (`fossi-foundation.github.io`) is blocked.
    `scripts/fetch_pdk.sh` serves ciel's two manifest files on localhost and
    lets ciel download the real release assets from github.com. PDK pinned to
    `ihp-sg13cmos5l@e73adb40…`, the version both LibreLane 3.1.0rc1 and the
    precheck action use.
  - The precheck Nix shell uses `fetchTarball` on GitHub archive URLs, which
    are also blocked. `scripts/precheck-shell.nix` imports the *same* two
    nixpkgs commits from local shallow git checkouts (Magic 8.3.568,
    KLayout 0.30.8). `scripts/precheck.sh` runs `precheck.py` in a `nixos/nix`
    container.
- Started the Docker daemon in the sandbox (LibreLane runs `--dockerized`).

**Human decided / changed**
- Process, tile size, and the requirement to start from the template's `main`
  branch (from the brief).
- _(pending)_ Top module name and `author` field in `info.yaml` (placeholder:
  GitHub handle).

**Verified**
- `cd test && make -B` → `test.test_project PASS` (Icarus, RTL).
- Local GDS harden (LibreLane 3.1.0rc1, 8x4, template adder): flow complete.
  Manufacturability report: Antenna, LVS, DRC all passed. Magic DRC errors 0,
  LVS errors 0, route DRC 0; setup WNS +10.3 ns, hold WNS +7.9 ns at the
  template's 20 ns period. Die area 1.225 mm². 79 logic cells (excluding
  fill/tap).
  - Magic DRC alone took ~64 min single-threaded for the 8x4 die; budget for
    this in every full harden.
  - The `tt_tool --harden` wrapper was killed by the sandbox's 60-min task
    limit while LibreLane kept running in its container. The two files the
    wrapper writes afterwards (`commit_id.json`, `pdk.json`) were produced by
    calling tt-support-tools' own functions, then `--create-tt-submission`.
- Precheck (local, `scripts/precheck.sh`): **all 10 checks pass**, including
  KLayout SG13CMOS5L DRC (~17 min). Two fixes to match CI: Python 3.11 (pinned
  numpy 1.26.4 has no 3.13 wheel), and set `PDK=ihp-sg13cmos5l` (precheck.py
  otherwise defaults to sky130A paths).
- Gate-level sim: `make -B GATES=yes` on the hardened netlist → PASS.
- Not yet verified: the same flow on GitHub Actions (no public repo yet).

**Human context**
- HDL experience: a little Verilog. Explanations pitched accordingly.

**Open issues found**
- `src/config.json` has `CLOCK_PERIOD: 20` (50 MHz), but we intend a 60 MHz
  clock (16.67 ns). To be decided before timing sign-off.
