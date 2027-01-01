// The data wire: the one light that leaves the chip.

`default_nettype none

module data_wire (
    input  wire clk,
    input  wire rst_n,      // 0 = reset
    input  wire is_set,     // 1 = the order being read is a SET
    input  wire new_value,  // the 0 or 1 written in the SET order
    output reg  data        // the light
);

  always @(posedge clk) begin
    if (!rst_n)
      data <= 1'd1;         // UART rests at 1
    else if (is_set == 1'd1)
      data <= new_value;
    else
      data <= data;

  end

endmodule
