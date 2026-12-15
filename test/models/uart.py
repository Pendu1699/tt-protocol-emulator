"""Reference model: a UART receiver that watches a pin, as a real receiver would.

It knows nothing about the RTL's internals. It only looks at the wire, so it
can check ANY UART transmitter: the fixed uart_tx today, and the programmable
engine running UART firmware later.

Timing works in nanoseconds, not clock cycles, so the model holds no matter
how the design makes its baud rate.
"""

import cocotb
from cocotb.queue import Queue
from cocotb.triggers import FallingEdge, Timer


class UartRxModel:
    def __init__(self, signal, baud_ns: float, data_bits: int = 8):
        self.sig = signal
        self.bit_ns = baud_ns
        self.data_bits = data_bits
        self.received: Queue[int] = Queue()
        self._task = None

    def start(self):
        """Begin monitoring in the background (call once, after reset)."""
        self._task = cocotb.start_soon(self._run())

    async def _run(self):
        while True:
            # A frame starts when the idle-high line falls (start bit).
            await FallingEdge(self.sig)
            # Sample in the MIDDLE of each bit: furthest from both edges, so
            # small rate mismatches between TX and RX don't matter.
            await Timer(self.bit_ns / 2, unit="ns")
            assert int(self.sig.value) == 0, "glitch: line rose again inside start bit"

            value = 0
            for i in range(self.data_bits):
                await Timer(self.bit_ns, unit="ns")
                value |= int(self.sig.value) << i  # LSB first

            await Timer(self.bit_ns, unit="ns")
            assert int(self.sig.value) == 1, "framing error: stop bit was not high"
            await self.received.put(value)

    async def recv(self) -> int:
        """Wait for and return the next received byte."""
        return await self.received.get()
