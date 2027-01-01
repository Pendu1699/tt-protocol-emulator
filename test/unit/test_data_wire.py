"""Unit tests for src/data_wire.v.  Run from the repo root:
    pytest -q test/unit/test_data_wire.py
"""
from pathlib import Path

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge

ROOT = Path(__file__).resolve().parents[2]


async def setup(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    dut.is_set.value = 0
    dut.new_value.value = 0
    dut.rst_n.value = 0
    await FallingEdge(dut.clk)
    await FallingEdge(dut.clk)
    assert int(dut.data.value) == 1, "the wire should rest at 1 after reset"
    dut.rst_n.value = 1


async def order(dut, is_set, new_value, want, why):
    dut.is_set.value = is_set
    dut.new_value.value = new_value
    await FallingEdge(dut.clk)
    got = int(dut.data.value)
    assert got == want, f"{why}: light should be {want}, got {got}"


@cocotb.test()
async def set_changes_the_light(dut):
    await setup(dut)
    for v in (0, 1, 0, 0, 1, 1):
        await order(dut, 1, v, v, f"SET data {v}")


@cocotb.test()
async def other_orders_leave_it_alone(dut):
    await setup(dut)
    for v in (0, 1):
        await order(dut, 1, v, v, f"SET data {v}")
        for other in (0, 1, 1, 0):
            await order(dut, 0, other, v, "not a SET")


@cocotb.test()
async def reset_puts_it_back_to_1(dut):
    await setup(dut)
    await order(dut, 1, 0, 0, "SET data 0")
    dut.rst_n.value = 0
    await order(dut, 1, 0, 1, "reset")


def test_data_wire():
    from cocotb_tools.runner import get_runner

    build_dir = ROOT / "test" / "unit" / "sim_build" / "data_wire"
    runner = get_runner("icarus")
    runner.build(
        sources=[ROOT / "src" / "data_wire.v"],
        hdl_toplevel="data_wire",
        build_dir=build_dir,
        always=True,
        timescale=("1ns", "1ps"),
    )
    runner.test(
        hdl_toplevel="data_wire",
        test_module="test_data_wire",
        test_dir=Path(__file__).parent,
        build_dir=build_dir,
    )
