// The whole ULX3S design, driven only through its pins: serial bytes in, I2S converters on the header.
`timescale 1ps/1ps
module EHXPLLL #(parameter CLKI_DIV=1, CLKFB_DIV=1, CLKOP_DIV=1, CLKOS_DIV=1, CLKOP_CPHASE=0, CLKOP_FPHASE=0, CLKOS_CPHASE=0, CLKOS_FPHASE=0,
    parameter CLKOP_ENABLE="", CLKOS_ENABLE="", FEEDBK_PATH="", OUTDIVIDER_MUXA="", OUTDIVIDER_MUXB="", PLLRST_ENA="", INTFB_WAKE="",
    STDBY_ENABLE="", DPHASE_SOURCE="") (input CLKI, CLKFB, RST, STDBY, PHASESEL0, PHASESEL1, PHASEDIR, PHASESTEP, PHASELOADREG,
    PLLWAKESYNC, ENCLKOP, ENCLKOS, output CLKOP, output reg CLKOS, output reg LOCK);
    // Output period worked out from the real divider settings
    realtime half = 40000.0 * CLKI_DIV * CLKOS_DIV / (CLKFB_DIV * CLKOP_DIV) / 2;
    assign CLKOP = 0;
    initial begin CLKOS = 0; LOCK = 0; #900000 LOCK = 1; end
    always #(half) CLKOS = ~CLKOS;
endmodule
module DCCA(input CLKI, CE, output CLKO); reg e = 0; always @(negedge CLKI) e = CE; assign CLKO = CLKI & e; endmodule

module board_tb;
    logic osc = 0; always #20000 osc = ~osc;
    logic txd = 1; wire rxd; logic [3:0] sw = 0; wire [7:0] led; wire [3:0] al, ar; wire [6:0] gp; wire [2:0] gc; logic [3:0] adc = 0;
    ulx3s_top #(.TILES(1)) dut (.clk_25mhz(osc), .ftdi_txd(txd), .ftdi_rxd(rxd), .sw(sw), .led(led), .audio_l(al), .audio_r(ar),
                                .gp(gp), .gn_clk(gc), .gn_sd(adc), .wifi_gpio0());
    localparam int FRAMES = 60;
    logic [23:0] x [8*FRAMES]; logic [7:0] ser [1024]; int nser; int fo; logic dc = 0;

    // Input converters: slave I2S. Data changes 30 ns after the falling edge of BCLK
    int af = 0, ab = 99; logic al_q = 1;
    always @(posedge gc[1]) begin
        if (gc[2] != al_q) begin ab = 0; if (!gc[2]) af = af + 1; end else ab = ab + 1;
        al_q = gc[2];
    end
    always @(negedge gc[1]) begin
        #30000;
        for (int i = 0; i < 4; i++) adc[i] = ab < 24 ? (dc ? 24'h200000 >> (23 - ab) : x[8 * (af % FRAMES) + 2 * i + al_q] >> (23 - ab)) : 1'b0;
    end

    // Output converters: slave I2S, sampling on the rising edge
    int db = 99; logic dl = 1; logic [23:0] dw [4];
    always @(posedge gp[1]) begin
        if (gp[2] != dl) db = 0; else db = db + 1;
        if (db >= 1 && db <= 24) for (int i = 0; i < 4; i++) dw[i] = {dw[i][22:0], gp[3 + i]};
        if (db == 25) begin $fwrite(fo, "d %0d", gp[2]); for (int i = 0; i < 4; i++) $fwrite(fo, " %h", dw[i]); $fwrite(fo, "\n"); end
        dl = gp[2];
    end

    // Serial line at exactly 2 Mbaud
    logic [7:0] b;
    initial forever begin
        @(negedge rxd); #750000;
        for (int i = 0; i < 8; i++) begin b[i] = rxd; #500000; end
        $fwrite(fo, "s %h\n", b);
    end
    longint sum, cnt; int mc = 0; realtime t0;
    always @(posedge gp[0]) mc = mc + 1;
    initial begin
        fo = $fopen("board_out.txt", "w"); $readmemh("board_x.hex", x); $readmemh("board_ser.hex", ser);
        #30000000;                                              // clock settling takes about 12 us
        for (nser = 0; ser[nser] !== 8'hxx; nser++) begin
            txd = 0; #500000;
            for (int j = 0; j < 8; j++) begin txd = ser[nser][j]; #500000; end
            txd = 1; #500000;
            if (nser == 11 || nser == 67 || nser == 88) #150000000;              // wait for each reply
        end
        repeat (FRAMES + 12) @(posedge gp[2]);
        @(posedge gp[2]); t0 = $realtime; mc = 0; @(posedge gp[2]);
        $fwrite(fo, "p %0.0f %0d\n", $realtime - t0, mc);
        $fwrite(fo, "l %b\n", led);
        dc = 1; repeat (8) @(posedge gp[2]);
        sum = 0; cnt = 0; repeat (32768) begin @(posedge dut.clk); #1; sum += al; cnt++; end
        $fwrite(fo, "m %0d %0d\n", sum, cnt);
        dc = 0; sw[0] = 1; repeat (4) @(posedge gp[2]); $fwrite(fo, "n\n"); repeat (12) @(posedge gp[2]);
        $fclose(fo); $finish;
    end
endmodule
