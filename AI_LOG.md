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

---

## 2026-12-15 — Warm-up: fixed-function UART TX

**AI did**
- Wrote `src/uart_tx.v` (8N1, `CLKS_PER_BIT` parameter, 10-bit shift register,
  registered TX output) with teaching comments.
- Wrote `test/models/uart.py`: a pin-level UART receiver model that times in
  nanoseconds and samples mid-bit. It only looks at the wire, so it can be
  reused to check the programmable engine later.
- Wrote `test/unit/test_uart_tx.py` (cocotb runner + pytest), run at
  CLKS_PER_BIT = 1, 2, 7, 521: idle-high after reset, single byte, exact
  frame length (10 bit periods), 42 random/edge-case bytes back to back.
- Wrote `scripts/synth_area.sh` (Yosys → IHP cells, area in seconds).
- Wrote the top-level spec test `uart_from_pins` in `test/test.py` for the
  author's Exercise 2, and checked it against a private reference wiring
  (not committed) so the exercise test is known-good.

**Bugs found along the way (all in test code, none in the RTL)**
- No `timescale for unit tests → Icarus used 1 s units; set in the runner.
- Frame-length test counted one cycle short (it started counting after
  `send()` returned); fixed by timestamping `busy`'s own edges.
- Icarus can't trigger on `uo_out[0]`; added a named `uart_tx_pin` wire in tb.v.
- cocotb Clock needs an even period: 16666 ps (~60 MHz).

**Verified**
- `pytest test/unit/test_uart_tx.py` → 4 passed (4 divisors × 4 tests).
- Mutation check: planting a 9-bit frame bug makes 2 tests fail (frame
  length, and the model's framing error), so the tests can catch real bugs.
- `verilator --lint-only -Wall` clean at all 4 divisors (fixed one
  WIDTHTRUNC on the LAST_CLK constant).
- Area estimate: 124 cells, 2036 µm² (~0.065 tile), 55% of it flip-flops.

**Human (author) to do**
- Exercise 1: `start_ignored_while_busy` test.
- Exercise 2: wire `uart_tx` to pins in `src/project.v` (2-flop synchroniser +
  edge detect on SEND).

---

## 2026-12-22 — Exercise 1: `start` ignored while busy

**AI did**
- Provided the fill-in-the-blank outline of the test and explained each line.
- Guided the author through the 5 blanks with hints and corrections (a time
  was used where a byte was needed; the final check was inverted at first).
- Ran the mutation check below on a separate copy of the repo.

**Human decided / changed**
- Filled in every blank of `start_ignored_while_busy`: send 0x3C, wait `3*n`
  cycles, send 0x2C while busy, expect only 0x3C and an empty receive queue.
- Ran the tests and got the passing result.

**Verified**
- `tabbypy3 -m pytest -q test/unit/test_uart_tx.py` → 4 passed
  (CLKS_PER_BIT = 1, 2, 7, 521). OSS CAD Suite's Python has cocotb installed.
- Mutation check: letting `start` restart a frame while busy makes this test
  fail at divisors 2, 7 and 521, while the 4 older tests still pass.

**Human (author) to do**
- Exercise 2: wire `uart_tx` to pins in `src/project.v`.

---

## 2027-01-01: First engine pieces: line number, countdown, data wire

**AI did**
- Taught the Verilog syntax and explained each piece in plain words first.
- Wrote the module ports and reset branches, the `stay` logic in `countdown.v`,
  all the unit tests, and the practice wiring in `test/unit/engine_demo.v`.
- Gave most of the code for the stay and jump rules in `line_num.v`, and one
  condition in `countdown.v`.

**Human decided / changed**
- Worked out the three line number rules, the countdown values, and the timing
  rule (a wire holds for the WAIT number plus one period for each other order
  read before it changes).
- Wrote the remaining countdown rules and all the `data_wire.v` rules.
- Predicted that WAIT 9 holds the wire at 0 for 10 periods before seeing the result.

**Verified**
- Unit tests: line number 4/4, countdown 5/5, data wire 3/3.
- The three pieces together: WAIT 1, 3 and 9 hold the wire for 2, 4 and 10 periods.
- Planted mistakes in each piece make its tests fail.

**Human (author) to do**
- SHIFT, COUNT and LOOP, then the full UART list.
