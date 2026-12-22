`default_nettype none
// Everything except board-specific clocks, pins and audio ports.
module dsp_system #(parameter int TILES = 16, FRAME_BITS = 11, CLK_HZ = 98304000, BAUD = 2000000) (
    input wire logic clk, rx, output logic tx, output logic frame,
    input wire logic [287:0] ext_in, output logic [287:0] ext_out,
    output logic running = 0, output logic fault = 0);
    logic we, runr, bankr, run, bank, bv, mq, ma; logic [4:0] tl; logic [2:0] sp; logic [10:0] ad; logic [35:0] da, bd, md;
    logic [31:0] ov; logic [8:0] bs, ms;
    control #(.TILES(TILES), .FRAME_BITS(FRAME_BITS), .CLK_HZ(CLK_HZ), .BAUD(BAUD)) ctl (.clk, .rx, .tx,
        .cfg_we(we), .cfg_tile(tl), .cfg_space(sp), .cfg_addr(ad), .cfg_data(da), .run_o(runr), .bank_o(bankr),
        .run, .bank, .frame, .overrun(ov), .mtr_req(mq), .mtr_slot(ms), .mtr_ack(ma), .mtr_data(md));
    dsp_core #(.TILES(TILES), .FRAME_BITS(FRAME_BITS)) core (.clk, .run_i(runr), .bank_i(bankr), .cfg_we(we), .cfg_tile(tl),
        .cfg_space(sp), .cfg_addr(ad), .cfg_data(da), .ext_in, .ext_out, .frame, .run, .bank, .overrun(ov),
        .bus_valid(bv), .bus_slot(bs), .bus_data(bd));
    meters mtr (.clk, .frame, .bus_valid(bv), .bus_slot(bs), .bus_data(bd), .req(mq), .slot(ms), .ack(ma), .data(md));
    always_ff @(posedge clk) begin running <= run; fault <= |ov; end     // for status lights
endmodule

// Timing harness: the full system with a serial stand-in for the audio ports, so nothing is optimised away.
module timing_top #(parameter int TILES = 16) (
    input wire logic clk, rx, sd_i, output logic tx, sd_o, lrck_o);
    logic frame, r, tick; logic [287:0] in, si, out, so; logic [5:0] d;
    dsp_system #(.TILES(TILES)) sys (.clk, .rx(r), .tx, .frame, .ext_in(in), .ext_out(out));
    always_ff @(posedge clk) begin
        r <= rx; d <= d + 1'b1; tick <= &d; lrck_o <= frame ^ lrck_o; sd_o <= so[287];
        if (tick) begin si <= {si[286:0], sd_i}; so <= so << 1; end
        if (frame) begin in <= si; so <= out; end
    end
endmodule
`default_nettype wire
