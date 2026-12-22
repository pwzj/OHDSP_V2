// Simulated board for the PC software. Commands on stdin, replies on stdout, all values in hex:
//   1 n b0..          send n bytes over the serial link, then print "r count bytes.." when the reply ends
//   2 n + 8n words    run n audio frames with the given inputs, print "a" + 8 outputs for each frame
//   0                 quit
`timescale 1ns/1ns
module system_tb;
    parameter int TILES = 2, FRAME_BITS = 10;
    localparam int BIT = 8;                                        // clocks per serial bit, fast for simulation
    logic clk = 0, rx = 1; wire tx, frame; logic [287:0] in = 0; wire [287:0] out;
    always #5 clk = ~clk;
    dsp_system #(.TILES(TILES), .FRAME_BITS(FRAME_BITS), .CLK_HZ(8000000), .BAUD(1000000)) dut
        (.clk(clk), .rx(rx), .tx(tx), .frame(frame), .ext_in(in), .ext_out(out));
    logic [7:0] got [4096]; int ng = 0, quiet = 0; logic [7:0] b;
    initial forever begin
        @(negedge tx); quiet = 0; repeat (BIT / 2) @(negedge clk);
        for (int i = 0; i < 8; i++) begin repeat (BIT) @(negedge clk); b[i] = tx; end
        repeat (BIT) @(negedge clk); got[ng] = b; ng = ng + 1;
    end
    always @(posedge clk) quiet = quiet + 1;
    int cmd, n, v, r; logic [35:0] w; logic [287:0] nx;
    initial begin
        for (int i = 0; i < 64; i++) begin
            dut.core.g[0].u.i.inbuf[i] = 0; dut.core.g[0].u.i.outbuf[i] = 0;
            dut.core.g[1].u.i.inbuf[i] = 0; dut.core.g[1].u.i.outbuf[i] = 0;
        end
        for (int i = 0; i < 512; i++) dut.core.sched[i] = 0;
        repeat (20) @(negedge clk);
        $display("ready"); $fflush;
        cmd = 1;
        while (cmd != 0) begin
            r = $fscanf(32'h8000_0000, "%h", cmd); if (r != 1) cmd = 0;
            if (cmd == 1) begin
                ng = 0; r = $fscanf(32'h8000_0000, "%h", n);
                for (int i = 0; i < n; i++) begin
                    r = $fscanf(32'h8000_0000, "%h", v); rx = 0; repeat (BIT) @(negedge clk);
                    for (int j = 0; j < 8; j++) begin rx = v[j]; repeat (BIT) @(negedge clk); end
                    rx = 1; repeat (BIT) @(negedge clk);
                end
                // Allow time to unpack a full write before the first reply byte, then only a short gap
                quiet = 0; while (quiet < (ng == 0 ? 8192 : 40 * BIT + (1 << FRAME_BITS))) @(negedge clk);
                $write("r %0h", ng); for (int i = 0; i < ng; i++) $write(" %h", got[i]); $write("\n"); $fflush;
            end
            if (cmd == 2) begin
                r = $fscanf(32'h8000_0000, "%h", n);
                for (int i = 0; i < n; i++) begin
                    for (int j = 0; j < 8; j++) begin r = $fscanf(32'h8000_0000, "%h", w); nx[j * 36 +: 36] = w; end
                    in = nx; @(posedge frame); repeat (4) @(negedge clk);
                    $write("a"); for (int j = 0; j < 8; j++) $write(" %h", out[j * 36 +: 36]); $write("\n");
                end
                $fflush;
            end
        end
        $finish;
    end
endmodule
