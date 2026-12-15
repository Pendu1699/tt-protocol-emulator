"""Unit tests for src/uart_tx.v.

Run from the repo root:   pytest -v test/unit/test_uart_tx.py
Waveforms land in:        test/unit/sim_build/uart_tx_<N>/uart_tx.fst

The bottom half (the pytest functions) builds the Verilog and launches the
simulator once per CLKS_PER_BIT value. The top half (the @cocotb.test
functions) runs INSIDE the simulator and drives the design's pins.
"""

import os
import random
import sys
from pathlib import Path

import cocotb
import pytest
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge, ReadOnly, RisingEdge, with_timeout
from cocotb.utils import get_sim_time

TEST_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TEST_DIR))  # so `models` imports both here and in the simulator
from models.uart import UartRxModel  # noqa: E402

CLK_NS = 10  # 100 MHz in sim; the real value doesn't matter, only the ratio does


# ----------------------------------------------------------------------------
# Helpers that run inside the simulator
# ----------------------------------------------------------------------------
async def setup(dut):
    """Start the clock, apply reset, start the reference receiver."""
    clks_per_bit = int(os.environ["CLKS_PER_BIT"])
    cocotb.start_soon(Clock(dut.clk, CLK_NS, unit="ns").start())
    dut.start.value = 0
    dut.data.value = 0
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 3)
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 1)
    rx = UartRxModel(dut.tx, baud_ns=clks_per_bit * CLK_NS)
    rx.start()
    return rx, clks_per_bit


async def send(dut, byte):
    """Pulse `start` for exactly one clock with `data` = byte.

    We change inputs on the FALLING edge so they are stable well before the
    rising edge where the design samples them, just like real setup time.
    """
    await FallingEdge(dut.clk)
    dut.data.value = byte
    dut.start.value = 1
    await FallingEdge(dut.clk)
    dut.start.value = 0


async def wait_idle(dut):
    await FallingEdge(dut.clk)
    while int(dut.busy.value):
        await FallingEdge(dut.clk)


# ----------------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------------
@cocotb.test()
async def idle_high_after_reset(dut):
    await setup(dut)
    for _ in range(20):
        await RisingEdge(dut.clk)
        await ReadOnly()  # look after all signals have settled this step
        assert int(dut.tx.value) == 1, "tx must idle high"
        assert int(dut.busy.value) == 0


@cocotb.test()
async def single_byte(dut):
    rx, _ = await setup(dut)
    await send(dut, 0xA5)  # 1010_0101: mixes runs and alternations
    got = await with_timeout(rx.recv(), 1, "ms")
    assert got == 0xA5, f"sent 0xA5, received {got:#04x}"


@cocotb.test()
async def frame_is_exactly_10_bits_long(dut):
    """busy must last exactly 10 bit periods: start + 8 data + stop.

    We timestamp busy's own edges rather than counting loop iterations, so the
    measurement can't be thrown off by when send() happens to return.
    """
    _, n = await setup(dut)

    async def time_of(edge):
        await edge
        return get_sim_time("ns")  # recorded at the exact moment of the edge

    rose = cocotb.start_soon(time_of(RisingEdge(dut.busy)))  # arm BEFORE sending
    await send(dut, 0x00)
    t0 = await rose
    t1 = await time_of(FallingEdge(dut.busy))
    cycles = round((t1 - t0) / CLK_NS)
    assert cycles == 10 * n, f"busy for {cycles} cycles, expected {10 * n}"


@cocotb.test()
async def random_bytes_back_to_back(dut):
    rx, _ = await setup(dut)
    random.seed(1234)  # fixed seed: a failure is reproducible
    sent = [random.randrange(256) for _ in range(40)] + [0x00, 0xFF]
    for b in sent:
        await send(dut, b)
        await wait_idle(dut)  # next byte starts the very cycle after stop ends
    got = [await with_timeout(rx.recv(), 1, "ms") for _ in sent]
    assert got == sent


@cocotb.test(skip=True)  # EXERCISE 1: remove `skip=True` once you've written it
async def start_ignored_while_busy(dut):
    """The design promises: `start` is IGNORED while busy.

    Write a test that proves it:
      1. Send 0x3C.
      2. Partway through the frame (try a few points, e.g. after 3 bit periods),
         pulse start again with a DIFFERENT byte, e.g. 0xC3.
      3. Check the receiver gets exactly 0x3C, and that NO second byte arrives
         (hint: after waiting for idle, `rx.received.empty()` should be True).
    Useful pieces: setup(), send(), wait_idle(), ClockCycles(dut.clk, k).
    """
    raise NotImplementedError("Exercise 1: your test goes here")


# ----------------------------------------------------------------------------
# pytest entry point: build + run the simulator for several baud divisors
# ----------------------------------------------------------------------------
# 1 is the smallest legal divisor (edge case); 2/7 are small (fast) and odd;
# 521 is the real 60 MHz / 115200 setting.
@pytest.mark.parametrize("clks_per_bit", [1, 2, 7, 521])
def test_uart_tx(clks_per_bit):
    from cocotb_tools.runner import get_runner

    build_dir = TEST_DIR / "unit" / "sim_build" / f"uart_tx_{clks_per_bit}"
    runner = get_runner("icarus")
    runner.build(
        sources=[TEST_DIR.parent / "src" / "uart_tx.v"],
        hdl_toplevel="uart_tx",
        parameters={"CLKS_PER_BIT": clks_per_bit},
        build_dir=build_dir,
        waves=True,
        always=True,
        # Icarus defaults to 1 s time units without a `timescale; set it here
        # rather than in the RTL (synthesis ignores it anyway).
        timescale=("1ns", "1ps"),
    )
    runner.test(
        hdl_toplevel="uart_tx",
        test_module="test_uart_tx",
        test_dir=Path(__file__).parent,
        build_dir=build_dir,
        extra_env={"CLKS_PER_BIT": str(clks_per_bit)},
        waves=True,
    )
