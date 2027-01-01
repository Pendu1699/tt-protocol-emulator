"""Unit tests for src/countdown.v.  Run from the repo root:
    pytest -q test/unit/test_countdown.py
"""
from pathlib import Path

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, Timer

ROOT = Path(__file__).resolve().parents[2]


async def setup(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    dut.is_wait.value = 0
    dut.amount.value = 0
    dut.rst_n.value = 0
    await FallingEdge(dut.clk)
    await FallingEdge(dut.clk)
    assert int(dut.left.value) == 0, "reset should give 0"
    dut.rst_n.value = 1


async def other_order(dut, amount=0):
    """One period of an order that isn't a WAIT."""
    dut.is_wait.value = 0
    dut.amount.value = amount
    await FallingEdge(dut.clk)
    assert int(dut.left.value) == 0, f"not a WAIT: board should be 0, got {int(dut.left.value)}"


async def wait_order(dut, amount):
    """Check the board and the red light in every period of WAIT amount."""
    dut.is_wait.value = 1
    dut.amount.value = amount
    for period in range(1, amount + 1):
        await Timer(1, "ns")
        want = 0 if period == 1 else amount - period + 1
        got = int(dut.left.value)
        assert got == want, f"WAIT {amount}, period {period}: board should be {want}, got {got}"
        red = int(dut.stay.value)
        assert red == (period < amount), f"WAIT {amount}, period {period}: stay was {red}"
        await FallingEdge(dut.clk)


@cocotb.test()
async def wait_4(dut):
    await setup(dut)
    await wait_order(dut, 4)
    await other_order(dut)


@cocotb.test()
async def other_lengths(dut):
    await setup(dut)
    for n in (1, 2, 3, 8, 521, 1023):
        await wait_order(dut, n)
        await other_order(dut, amount=5)


@cocotb.test()
async def two_waits_in_a_row(dut):
    await setup(dut)
    await wait_order(dut, 3)
    await wait_order(dut, 5)
    await other_order(dut)


@cocotb.test()
async def other_orders_keep_it_at_zero(dut):
    await setup(dut)
    for n in (0, 1, 8, 1023):
        await other_order(dut, amount=n)


@cocotb.test()
async def reset_in_the_middle(dut):
    await setup(dut)
    dut.is_wait.value = 1
    dut.amount.value = 8
    for _ in range(3):
        await FallingEdge(dut.clk)
    dut.rst_n.value = 0
    await FallingEdge(dut.clk)
    assert int(dut.left.value) == 0, "reset should give 0"


def test_countdown():
    from cocotb_tools.runner import get_runner

    build_dir = ROOT / "test" / "unit" / "sim_build" / "countdown"
    runner = get_runner("icarus")
    runner.build(
        sources=[ROOT / "src" / "countdown.v"],
        hdl_toplevel="countdown",
        build_dir=build_dir,
        always=True,
        timescale=("1ns", "1ps"),
    )
    runner.test(
        hdl_toplevel="countdown",
        test_module="test_countdown",
        test_dir=Path(__file__).parent,
        build_dir=build_dir,
    )
