/*
 * uart_tx: fixed-function UART transmitter (8 data bits, no parity, 1 stop bit, "8N1").
 *
 * This is a WARM-UP block, not the final design. We keep it as a reference:
 * later, when UART runs as firmware on the programmable engine, we compare its
 * cost (cells, timing) against this fixed hardware version.
 *
 * Copyright (c) 2026 Pendu1699
 * SPDX-License-Identifier: Apache-2.0
 */

`default_nettype none  // a typo'd signal name becomes an error, not a silent new wire

module uart_tx #(
    // Clock cycles per UART bit = f_clk / baud.
    // 60 MHz / 115200 baud = 520.83 -> 521 gives a 0.03% rate error
    // (UART tolerates roughly +/-2% total between the two ends).
    parameter integer CLKS_PER_BIT = 521
) (
    input  wire       clk,
    input  wire       rst_n,  // active-low, synchronous reset
    input  wire [7:0] data,   // byte to send, sampled on the cycle `start` is high
    input  wire       start,  // 1-cycle pulse: begin sending `data`. Ignored while busy.
    output wire       tx,     // serial line, idles high
    output wire       busy    // high from the cycle after `start` until the stop bit ends
);

  // ---------------------------------------------------------------------------
  // Widths. $clog2(N) = bits needed to count 0..N-1. Guard N=1 (width 0 is illegal).
  // ---------------------------------------------------------------------------
  localparam integer CW = (CLKS_PER_BIT > 1) ? $clog2(CLKS_PER_BIT) : 1;
  // Last value of baud_cnt in a bit period. Parameter maths is 32-bit, so
  // take the low CW bits explicitly; the linter flags silent truncation.
  localparam integer LAST = CLKS_PER_BIT - 1;
  localparam [CW-1:0] LAST_CLK = LAST[CW-1:0];

  // ---------------------------------------------------------------------------
  // State. Three registers are the whole design:
  //   shreg     - the frame being sent, LSB goes out first
  //   bits_left - how many bit periods remain (10 = start + 8 data + stop)
  //   baud_cnt  - counts clock cycles inside the current bit period
  // ---------------------------------------------------------------------------
  reg [   9:0] shreg;
  reg [   3:0] bits_left;
  reg [CW-1:0] baud_cnt;

  // tx comes straight from a flip-flop. A register output can only change on
  // a clock edge, so it never glitches. If tx came out of combinational logic
  // instead, it could briefly flicker while the gates settle, and a receiver
  // might see that flicker as a start bit.
  assign tx   = shreg[0];
  assign busy = (bits_left != 4'd0);

  // One clocked block, non-blocking assignments (<=) only. With <=, every
  // right-hand side is read using the OLD values from before this clock edge,
  // and all registers update together. That is how real flip-flops behave,
  // so simulation matches hardware.
  always @(posedge clk) begin
    if (!rst_n) begin
      // Flops on this chip power up random; reset puts us in a known state.
      shreg     <= 10'h3FF;  // all ones -> tx idles high
      bits_left <= 4'd0;
      baud_cnt  <= {CW{1'b0}};
    end else if (!busy) begin
      if (start) begin
        // Build the whole frame at once. Bit 0 goes out first:
        //   shreg = { stop(1), data[7:0], start(0) }
        // UART sends data LSB-first, so data[0] follows the start bit.
        shreg     <= {1'b1, data, 1'b0};
        bits_left <= 4'd10;
        baud_cnt  <= {CW{1'b0}};
      end
    end else if (baud_cnt == LAST_CLK) begin
      // End of a bit period: shift right to put the next bit on tx.
      // Shift a 1 in at the top, so the line returns to idle-high when done.
      shreg     <= {1'b1, shreg[9:1]};
      bits_left <= bits_left - 4'd1;
      baud_cnt  <= {CW{1'b0}};
    end else begin
      baud_cnt <= baud_cnt + 1'b1;
    end
  end

endmodule
