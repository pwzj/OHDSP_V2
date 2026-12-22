`default_nettype none
// Audio ports for a board where the FPGA is the clock master. One clock domain: the core clock is 2048 x the sample rate.

// Four stereo I2S inputs and outputs, 24 bits in 32-bit slots. MCLK 256 x, BCLK 64 x the sample rate.
// The DSP and this block both work in periods of 2048 clocks and pass all channels over in one clock, so they need no
// alignment with each other: the delay is constant and channels always stay together.
module i2s_ports (
    input  wire logic         clk,
    output logic              mclk = 0, output logic bclk = 0, output logic lrck = 0,
    output logic [3:0]        sd_o = 0,        // outputs 1/2, 3/4, 5/6, 7/8
    input  wire logic [3:0]   sd_i,
    output logic [287:0]      to_dsp = 0,      // 8 x 36 bits, 8.28 fixed point, +/-1.0 is full scale
    input  wire logic [287:0] from_dsp,
    output logic [191:0]      out24 = 0);      // outputs after rounding, for other converters
    logic [10:0] n = 0; logic [3:0] s1 = 0, s2 = 0;
    logic [63:0] tx [4]; logic [63:0] rx [4]; logic load = 0, shift = 0, take = 0, done = 0, hold = 0;
    initial for (int i = 0; i < 4; i++) begin tx[i] = 0; rx[i] = 0; end

    logic [287:0] held = 0; logic [32*8-1:0] rnd = 0;
    always_ff @(posedge clk) begin
        n <= n + 1'b1;
        mclk <= n[2]; bclk <= n[4]; lrck <= n[10];
        // Converters clock data on the rising edge of BCLK; it changes on the falling edge
        shift <= n[4:0] == 5'd30; load <= n == 11'd2046;
        s1 <= sd_i; s2 <= s1;
        take <= n[4:0] == 5'd20; done <= n == 11'd2045;
        hold <= n == 11'd2000; if (hold) held <= from_dsp;          // registered: it drives registers all over the chip
        for (int i = 0; i < 8; i++) begin
            // Round 8.28 to 24 bits, then limit
            rnd[i*32 +: 32] <= 32'(($signed(held[i*36 +: 36]) + 37'sd16) >>> 5);
            out24[i*24 +: 24] <= rnd[i*32+23 +: 9] == 9'd0 || rnd[i*32+23 +: 9] == '1 ? rnd[i*32 +: 24]
                                : {rnd[i*32+31], {23{~rnd[i*32+31]}}};
        end
        // I2S: a slot starts with one empty bit, then the top bit first. Left is the first slot, LRCK low
        for (int i = 0; i < 4; i++) begin
            sd_o[i] <= tx[i][63];
            if (load) tx[i] <= {1'b0, out24[i*48 +: 24], 8'd0, out24[i*48+24 +: 24], 7'd0};
            else if (shift) tx[i] <= tx[i] << 1;
            if (take) rx[i] <= {rx[i][62:0], s2[i]};
            if (done) begin
                to_dsp[i*72 +: 36]    <= {{7{rx[i][62]}}, rx[i][62:39], 5'd0};
                to_dsp[i*72+36 +: 36] <= {{7{rx[i][30]}}, rx[i][30:7], 5'd0};
            end
        end
    end
endmodule

// Drives a 4-bit resistor DAC with noise shaping, for a quick listen without a converter. Not hi-fi.
module resistor_dac (input wire logic clk, input wire logic [23:0] x, output logic [3:0] q = 4'd8);
    logic [4:0] div = 0; logic [23:0] level = 24'h800000; logic [20:0] acc = 0;
    always_ff @(posedge clk) begin
        div <= div + 1'b1;
        level <= ($signed(x) - ($signed(x) >>> 3)) ^ 24'h800000;       // 7/8 scale, offset binary: leaves room for the carry
        if (div[2:0] == 0) acc <= {1'b0, acc[19:0]} + {1'b0, level[19:0]};
        if (div[2:0] == 1) q <= level[23:20] + 4'(acc[20]);
    end
endmodule
`default_nettype wire
