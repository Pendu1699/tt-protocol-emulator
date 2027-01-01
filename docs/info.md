## How it works

Polyglot is a small programmable chip for speaking hardware protocols. It follows
a list of simple orders, such as "set the wire to 0" or "wait 8 clock ticks".
Loading a different list is meant to make it speak a different protocol, with no
change to the chip itself. UART comes first, then SPI and I2C.

This is a work in progress. The top module is still a placeholder that adds its
two 8-bit inputs (`ui_in + uio_in`) and shows the result on `uo_out`. The
programmable engine is being built and is not connected to the pins yet.

`src/uart_tx.v` is a fixed UART transmitter written as a warm-up. It is kept as a
reference to compare the engine against, and is not connected to the pins either.

## How to test

The placeholder: put a number on `ui_in` and another on `uio_in`. Their sum
appears on `uo_out`, keeping only the lowest 8 bits.

To run the UART transmitter tests, install Icarus Verilog, cocotb and pytest,
then run this from the top of the repo:

    python -m pytest -q test/unit

## External hardware

None.
