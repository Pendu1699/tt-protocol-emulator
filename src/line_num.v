// The line number board: which line of the list the chip is on.

`default_nettype none

module line_num (
    input  wire       clk,
    input  wire       rst_n,    // 0 = go back to line 0
    input  wire       stay,     // 1 = WAIT still has waiting left
    input  wire       jump,     // 1 = LOOP with fingers still up
    input  wire [3:0] jump_to,  // the line written in the LOOP order
    output reg  [3:0] line
);

  always @(posedge clk) begin
    if (!rst_n)
      line <= 4'd0;
    else if (stay)
      line <= line;       // the new number goes on the left
    else if (jump)
      line <= jump_to;
    else
      line <= line + 4'd1;
    

  end

endmodule
