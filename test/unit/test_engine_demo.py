"""Runs the three boards together on SET 0, WAIT, SET 1 and measures the 0.
    pytest -q -s test/unit/test_engine_demo.py
"""
import os
from pathlib import Path

import cocotb
import pytest
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge

ROOT = Path(__file__).resolve().parents[2]


@cocotb.test()
async def zero_lasts_wait_plus_one(dut):
    n = int(os.environ["WAIT_NUM"])
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    dut.rst_n.value = 0
    await FallingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst_n.value = 1
    wire = []
    while int(dut.line.value) < 6:
        await FallingEdge(dut.clk)
        wire.append(int(dut.data.value))
        print(f"ROW line={int(dut.line.value)} left={int(dut.left.value)} wire={wire[-1]}")
    zeros = wire.count(0)
    print(f"ROW WAIT {n}: the wire was at 0 for {zeros} periods")
    assert zeros == n + 1
    start = wire.index(0)
    assert wire[start:start + zeros] == [0] * zeros, "the 0 should be one unbroken stretch"


@pytest.mark.parametrize("wait_num", [1, 3, 9])
def test_engine_demo(wait_num):
    from cocotb_tools.runner import get_runner

    here = Path(__file__).parent
    build_dir = here / "sim_build" / f"engine_demo_{wait_num}"
    runner = get_runner("icarus")
    runner.build(
        sources=[ROOT / "src" / f for f in ("line_num.v", "countdown.v", "data_wire.v")] + [here / "engine_demo.v"],
        hdl_toplevel="engine_demo",
        parameters={"WAIT_NUM": wait_num},
        build_dir=build_dir,
        always=True,
        timescale=("1ns", "1ps"),
    )
    runner.test(
        hdl_toplevel="engine_demo",
        test_module="test_engine_demo",
        test_dir=here,
        build_dir=build_dir,
        extra_env={"WAIT_NUM": str(wait_num)},
    )
