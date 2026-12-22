// Frame bus check: audio input -> tile 0 -> tile 1 (doubles it) -> output, configured over the serial port.
// iverilog -g2012 -o bus.vvp sim/bus_tb.sv hdl/g1_top.sv hdl/tile.sv hdl/mul36.sv && vvp -n bus.vvp
`timescale 1ns/1ns
module bus_tb;
    logic clk = 0, sck = 0, mosi = 0, cs_n = 1, run = 0, bank = 0, sd = 0; wire so, lr;
    always #5 clk = ~clk;
    g1_top #(.TILES(2)) dut (.clk(clk), .sck(sck), .mosi(mosi), .cs_n(cs_n), .run_i(run), .bank_i(bank), .sd_i(sd), .sd_o(so), .lrck_o(lr));
    task send(input [4:0] tl, input [2:0] sp, input [11:0] ad, input [35:0] da);
        logic [55:0] w; w = {tl, sp, ad, da}; cs_n = 0; #100;
        for (int i = 55; i >= 0; i--) begin mosi = w[i]; #40 sck = 1; #40 sck = 0; end
        #100 cs_n = 1; #100;
    endtask
    function [35:0] ins(input [3:0] op, input st, input [8:0] dst, input [9:0] a); ins = {st, op, 2'b0, dst, a, 10'b0}; endfunction
    logic [35:0] hist [64]; int n = 0, good = 0, bad = 0, lat = -1;
    initial begin
        for (int i = 0; i < 512; i++) dut.sched[i] = 0;
        #200;
        for (int i = 0; i < 32; i++) begin send(0, 3, i, 0); send(1, 3, i, 0); end
        send(0, 3, 0, 512 | 3);  send(1, 3, 0, 512 | 10);
        send(0, 0, 0, ins(1, 1, 480, 992)); send(0, 0, 1, ins(14, 0, 0, 0));
        send(1, 0, 0, ins(1, 0, 0, 992)); send(1, 0, 1, ins(2, 1, 480, 992)); send(1, 0, 2, ins(14, 0, 0, 0));
        send(0, 4, 3, 11'h400 | 31 << 5); send(0, 4, 10, 11'h400 | 0 << 5); send(0, 4, 511, 11'h400 | 1 << 5);
        #200 run = 1; repeat (60) @(posedge dut.frame); 
        $display("bus: %0d good, %0d bad, input-to-output delay %0d frames", good, bad, lat); $finish;
    end
    always @(posedge clk) sd <= $random;
    always @(posedge dut.frame) begin
        #1000 ;  hist[n] = dut.ain;            // slot 3 of this frame carries this value
        #9000 ;                                // after slot 511
        if (n > 12) begin
            if (lat < 0) for (int d = 0; d < 10; d++) if (dut.aout === hist[n-d] << 1) lat = d;
            if (lat >= 0 && dut.aout === hist[n-lat] << 1) good++; else bad++;
        end
        n++;
    end
endmodule
