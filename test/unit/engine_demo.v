// Practice wiring only, not the final chip: the three boards plus a fixed list.

`default_nettype none

module engine_demo #(
    parameter [9:0] WAIT_NUM = 10'd9
) (
    input  wire       clk,
    input  wire       rst_n,
    output wire [3:0] line,
    output wire [9:0] left,
    output wire       data
);

  localparam [1:0] NOTHING = 2'd0, SET = 2'd1, WAIT = 2'd2;

  // The list: hand it a line number, it hands back the order.
  reg [1:0] kind;
  reg [9:0] number;
  always @(*) begin
    case (line)
      4'd1:    begin kind = SET;     number = 10'd0;    end
      4'd2:    begin kind = WAIT;    number = WAIT_NUM; end
      4'd3:    begin kind = SET;     number = 10'd1;    end
      default: begin kind = NOTHING; number = 10'd0;    end
    endcase
  end

  wire stay;

  line_num  u_line (.clk(clk), .rst_n(rst_n), .stay(stay), .jump(1'b0), .jump_to(4'd0), .line(line));
  countdown u_cnt  (.clk(clk), .rst_n(rst_n), .is_wait(kind == WAIT), .amount(number), .left(left), .stay(stay));
  data_wire u_data (.clk(clk), .rst_n(rst_n), .is_set(kind == SET), .new_value(number[0]), .data(data));

endmodule
