// The countdown board: how many periods of a WAIT are left.

`default_nettype none

module countdown (
    input  wire       clk,
    input  wire       rst_n,    // 0 = reset
    input  wire       is_wait,  // 1 = the order being read is a WAIT
    input  wire [9:0] amount,   // the number written in the WAIT order (1 or more)
    output reg  [9:0] left,     // the countdown board
    output wire       stay      // the red light: 1 = don't move to the next line yet
);

  // Red light on for every period of the WAIT except its last one.
  wire starting = is_wait && (left == 10'd0);
  assign stay = starting ? (amount > 10'd1) : (is_wait && left > 10'd1);

  always @(posedge clk) begin
    if (!rst_n)
      left <= 10'd0;
    else if (!is_wait)
      left <= 10'd0;
    else if (left == 10'd0)
      left <= amount - 10'd1;
    else
      left <= left - 10'd1;


  end

endmodule
