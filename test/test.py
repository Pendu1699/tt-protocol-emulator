# SPDX-FileCopyrightText: © 2024 Tiny Tapeout
# SPDX-License-Identifier: Apache-2.0

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles


@cocotb.test()
async def test_project(dut):
    dut._log.info("Start")

    # Set the clock period to 10 us (100 KHz)
    clock = Clock(dut.clk, 10, unit="us")
    cocotb.start_soon(clock.start())

    # Reset
    dut._log.info("Reset")
    dut.ena.value = 1
    dut.ui_in.value = 0
    dut.uio_in.value = 0
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 10)
    dut.rst_n.value = 1

    dut._log.info("Test project behavior")

    # Set the input values you want to test
    dut.ui_in.value = 20
    dut.uio_in.value = 30

    # Wait for one clock cycle to see the output values
    await ClockCycles(dut.clk, 1)

    # The following assersion is just an example of how to check the output values.
    # Change it to match the actual expected output of your module:
    assert dut.uo_out.value == 50

    # Keep testing the module by changing the input values, waiting for
    # one or more clock cycles, and asserting the expected output values.


# ----------------------------------------------------------------------------
# EXERCISE 2: wire uart_tx into the top level. This test is your spec.
# Remove `skip=True` when you start, then make it pass.
#
# Pin map:
#   ui_in[7:0]  byte to send
#   uio_in[0]   SEND: a RISING EDGE sends ui_in. It comes from outside (a
#               button or the RP2350), so it is NOT synchronised to clk.
#   uo_out[0]   TX   (8N1, 115200 baud from the 60 MHz clock: CLKS_PER_BIT=521)
#   uo_out[1]   BUSY
#   uo_out[7:2], uio_out, uio_oe: 0  (all bidirectional pins are inputs)
# ----------------------------------------------------------------------------
from cocotb.triggers import Timer, with_timeout  # noqa: E402

from models.uart import UartRxModel  # noqa: E402

CLK_PS = 16666  # ~60 MHz (cocotb needs an even period to split high/low)
CLKS_PER_BIT = 521


@cocotb.test(skip=True)
async def uart_from_pins(dut):
    cocotb.start_soon(Clock(dut.clk, CLK_PS, unit="ps").start())
    dut.ena.value = 1
    dut.ui_in.value = 0
    dut.uio_in.value = 0
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 5)
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 5)

    tx = dut.uart_tx_pin  # = uo_out[0], see tb.v
    rx = UartRxModel(tx, baud_ns=CLKS_PER_BIT * CLK_PS / 1000)
    rx.start()

    assert int(dut.uio_oe.value) == 0, "all uio pins should be inputs"
    assert int(tx.value) == 1, "TX must idle high after reset"

    # Raise SEND at a moment that is NOT lined up with the clock (async input).
    dut.ui_in.value = 0x4B
    await Timer(7, unit="ns")
    dut.uio_in.value = 1
    assert await with_timeout(rx.recv(), 200, "us") == 0x4B

    # Holding SEND high must NOT send again: it's edge-triggered, not level.
    await Timer(200, unit="us")
    assert rx.received.empty(), "byte re-sent while SEND was held high"

    # Release, then a second rising edge sends a new byte.
    dut.uio_in.value = 0
    await Timer(1, unit="us")
    dut.ui_in.value = 0xE7
    dut.uio_in.value = 1
    assert await with_timeout(rx.recv(), 200, "us") == 0xE7
