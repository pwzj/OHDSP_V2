`default_nettype none
// Tile DSP on a Radiona ULX3S. See Getting-Started-ULX3S.md for wiring and use.
module ulx3s_top #(parameter int TILES = 16) (
    input  wire logic       clk_25mhz,
    input  wire logic       ftdi_txd,          // from the USB serial chip
    output logic            ftdi_rxd,          // to the USB serial chip
    input  wire logic [3:0] sw,
    output logic [7:0]      led,
    output logic [3:0]      audio_l, audio_r,
    output logic [6:0]      gp,                // MCLK, BCLK, LRCK, then outputs 1/2, 3/4, 5/6, 7/8
    output logic [2:0]      gn_clk,            // MCLK, BCLK, LRCK again, for a separate input converter
    input  wire logic [3:0] gn_sd,             // inputs 1/2, 3/4, 5/6, 7/8
    output logic            wifi_gpio0);
    assign wifi_gpio0 = 1'b1;                  // stops the ESP32 from resetting the board

    // 25 MHz x 59 / 15 = 98.333 MHz: 48.014 kHz sample rate, 0.03 % above 48 kHz
    logic fast, fb, locked, clk;
    (* FREQUENCY_PIN_CLKI = "25", FREQUENCY_PIN_CLKOS = "98.3333", ICP_CURRENT = "12", LPF_RESISTOR = "8" *)
    EHXPLLL #(.CLKI_DIV(6), .CLKFB_DIV(59), .CLKOP_DIV(2), .CLKOS_DIV(5), .CLKOP_ENABLE("ENABLED"), .CLKOS_ENABLE("ENABLED"),
              .CLKOP_CPHASE(0), .CLKOP_FPHASE(0), .CLKOS_CPHASE(0), .CLKOS_FPHASE(0), .FEEDBK_PATH("CLKOP"),
              .OUTDIVIDER_MUXA("DIVA"), .OUTDIVIDER_MUXB("DIVB"), .PLLRST_ENA("DISABLED"), .INTFB_WAKE("DISABLED"),
              .STDBY_ENABLE("DISABLED"), .DPHASE_SOURCE("DISABLED")) pll (
        .CLKI(clk_25mhz), .CLKFB(fb), .CLKOP(fb), .CLKOS(fast), .LOCK(locked), .RST(1'b0), .STDBY(1'b0),
        .PHASESEL0(1'b0), .PHASESEL1(1'b0), .PHASEDIR(1'b1), .PHASESTEP(1'b1), .PHASELOADREG(1'b1),
        .PLLWAKESYNC(1'b0), .ENCLKOP(1'b0), .ENCLKOS(1'b0));
    // Nothing is clocked until the PLL has settled, so every register keeps its power-up value until then
    logic [7:0] settle = 0; wire good = &settle;
    always_ff @(posedge clk_25mhz or negedge locked) if (!locked) settle <= 0; else if (!good) settle <= settle + 1'b1;
    DCCA gate (.CLKI(fast), .CLKO(clk), .CE(good));

    logic running, fault; logic [287:0] in, adc, out; logic [191:0] out24; logic mclk, bclk, lrck; logic [3:0] sd;
    dsp_system #(.TILES(TILES), .CLK_HZ(98333333)) sys (.clk, .rx(ftdi_txd), .tx(ftdi_rxd), .frame(), .ext_in(in), .ext_out(out),
                                                       .running, .fault);
    i2s_ports i2s (.clk, .mclk, .bclk, .lrck, .sd_o(sd), .sd_i(gn_sd), .to_dsp(adc), .from_dsp(out), .out24);
    resistor_dac dl (.clk, .x(out24[23:0]), .q(audio_l));
    resistor_dac dr (.clk, .x(out24[47:24]), .q(audio_r));
    always_ff @(posedge clk) begin gp <= {sd, lrck, bclk, mclk}; gn_clk <= {lrck, bclk, mclk}; end

    // Switch 1: white noise at 1/8 of full scale on inputs 1 and 2, to try filters without an input converter
    logic [30:0] lfsr = 31'd1; logic [35:0] noise = 0; logic [10:0] nc = 0; logic [1:0] ns = 0;
    always_ff @(posedge clk) begin
        lfsr <= {lfsr[29:0], lfsr[30] ^ lfsr[27]}; nc <= nc + 1'b1; ns <= {ns[0], sw[0]};
        if (nc == 0) noise <= {{11{lfsr[24]}}, lfsr[24:0]};
        in <= ns[1] ? {adc[287:72], noise, noise} : adc;
    end

    // LED 0 clock running, 1 DSP running, 2 a program is too long, 3 link traffic, 4-7 signal on outputs 1-4
    logic [25:0] beat = 0; logic [22:0] busy = 0; logic [2:0] r = '1; logic [22:0] lit [4]; logic [3:0] loud = 0;
    initial for (int i = 0; i < 4; i++) lit[i] = 0;
    always_ff @(posedge clk) begin
        beat <= beat + 1'b1; r <= {r[1:0], ftdi_txd};
        busy <= !r[2] ? '1 : busy != 0 ? busy - 1'b1 : busy;
        for (int i = 0; i < 4; i++) begin
            loud[i] <= out24[i*24+17 +: 7] != 7'd0 && out24[i*24+17 +: 7] != '1;    // about -36 dBFS
            lit[i] <= loud[i] ? '1 : lit[i] != 0 ? lit[i] - 1'b1 : lit[i];
            led[4 + i] <= lit[i] != 0;
        end
        led[3:0] <= {busy != 0, fault, running, beat[25]};
    end
endmodule
`default_nettype wire
