"""Unit tests for src/line_num.v.  Run from the repo root:
    pytest -q test/unit/test_line_num.py
"""
from pathlib import Path

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge

ROOT = Path(__file__).resolve().parents[2]


async def setup(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    dut.stay.value = 0
    dut.jump.value = 0
    dut.jump_to.value = 0
    dut.rst_n.value = 0
    await FallingEdge(dut.clk)
    await FallingEdge(dut.clk)
    assert int(dut.line.value) == 0, "reset should give line 0"
    dut.rst_n.value = 1


async def tick(dut, want, why, stay=0, jump=0, jump_to=0):
    dut.stay.value = stay
    dut.jump.value = jump
    dut.jump_to.value = jump_to
    before = int(dut.line.value)
    await FallingEdge(dut.clk)
    got = int(dut.line.value)
    assert got == want, f"{why}: was on line {before}, wanted {want}, got {got}"


@cocotb.test()
async def normal_orders_add_one(dut):
    await setup(dut)
    for n in range(1, 16):
        await tick(dut, n, "normal order")


@cocotb.test()
async def wait_stays_then_moves_on(dut):
    await setup(dut)
    for n in range(1, 6):
        await tick(dut, n, "normal order")
    for _ in range(7):
        await tick(dut, 5, "still waiting", stay=1)
    await tick(dut, 6, "wait finished")


@cocotb.test()
async def loop_jumps_back(dut):
    await setup(dut)
    for n in range(1, 7):
        await tick(dut, n, "normal order")
    await tick(dut, 4, "fingers still up", jump=1, jump_to=4)
    await tick(dut, 5, "normal order")
    await tick(dut, 6, "normal order")
    await tick(dut, 7, "no fingers left", jump=0, jump_to=4)


@cocotb.test()
async def reset_in_the_middle(dut):
    await setup(dut)
    for n in range(1, 10):
        await tick(dut, n, "normal order")
    dut.rst_n.value = 0
    await tick(dut, 0, "reset")


def test_line_num():
    from cocotb_tools.runner import get_runner

    build_dir = ROOT / "test" / "unit" / "sim_build" / "line_num"
    runner = get_runner("icarus")
    runner.build(
        sources=[ROOT / "src" / "line_num.v"],
        hdl_toplevel="line_num",
        build_dir=build_dir,
        always=True,
        timescale=("1ns", "1ps"),
    )
    runner.test(
        hdl_toplevel="line_num",
        test_module="test_line_num",
        test_dir=Path(__file__).parent,
        build_dir=build_dir,
    )
