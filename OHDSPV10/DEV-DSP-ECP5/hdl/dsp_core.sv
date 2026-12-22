`default_nettype none
// DSP core: tiles plus the 512-slot frame bus.
// Bus sources 0-30 are tiles; source 31 is the external audio input block.
// Slots 504-511 also drive the eight external audio outputs.
module dsp_core #(parameter int TILES = 16, parameter int FRAME_BITS = 11) (
    input  wire logic         clk, run_i, bank_i,
    input  wire logic         cfg_we,
    input  wire logic [4:0]   cfg_tile,
    input  wire logic [2:0]   cfg_space,       // 0 program, 1 data, 2 coefficients, 3 listen, 4 bus schedule
    input  wire logic [10:0]  cfg_addr,
    input  wire logic [35:0]  cfg_data,
    input  wire logic [287:0] ext_in,          // 8 x 36-bit, sampled at each frame
    output logic      [287:0] ext_out,         // 8 x 36-bit, updated at each frame
    output logic              frame, run, bank,
    output logic      [31:0]  overrun,         // sticky, one bit per tile, cleared while stopped
    output logic              bus_valid,
    output logic      [8:0]   bus_slot,
    output logic      [35:0]  bus_data);

    logic fr0; logic [FRAME_BITS-1:0] cnt;
    always_ff @(posedge clk) begin
        run <= run_i; cnt <= run ? cnt + 1'b1 : '0;
        fr0 <= run && cnt == '1; frame <= fr0;
        if (fr0 || !run) bank <= bank_i;
    end

    // Schedule entry: {valid, source[4:0], source address[4:0]}
    (* ram_style = "block" *) logic [10:0] sched [512];
    logic [10:0] sq, sr, s1, s2, s3; logic s4m, v4;
    logic [8:0] slot, n0, n1, n2, n3, n4, n5; logic act; logic [5:0] av;
    always_ff @(posedge clk) begin
        if (cfg_we && cfg_space == 4) sched[cfg_addr[8:0]] <= cfg_data[10:0];
        slot <= slot + 1'b1; if (slot == '1) act <= 0;
        if (frame) begin slot <= 0; act <= 1; end
        if (!run) act <= 0;
        sq <= sched[slot]; sr <= sq; s1 <= sr; s2 <= s1; s3 <= s2; s4m <= s3[9]; v4 <= s3[10];
        n0 <= slot; n1 <= n0; n2 <= n1; n3 <= n2; n4 <= n3; n5 <= n4; av <= {av[4:0], act};
    end

    logic [35:0] to [32]; logic [35:0] q0 [8]; logic [35:0] q1 [2]; logic [4:0] sa;
    logic [35:0] ain [8]; logic [35:0] aq;
    always_ff @(posedge clk) begin
        for (int i = 0; i < 8; i++) if (frame) ain[i] <= ext_in[i * 36 +: 36];   // constant index: no multiplier
        sa <= sr[4:0];
        aq <= ain[sa[2:0]];
        for (int i = 0; i < 8; i++) q0[i] <= to[{i[2:0], s2[6:5]}];
        for (int i = 0; i < 2; i++) q1[i] <= q0[{i[0], s3[8:7]}];
        bus_data <= q1[s4m]; bus_valid <= av[5] & v4; bus_slot <= n5;
    end

    genvar t;
    generate for (t = 0; t < 32; t++) begin : g
        if (t < TILES) begin : u
            tile #(.ID(t)) i (.clk, .run_i(run), .frame_i(frame), .coef_bank_i(bank),
                .cfg_we(cfg_we && !cfg_space[2]), .cfg_tile, .cfg_space(cfg_space[1:0]), .cfg_addr, .cfg_data,
                .bus_valid, .bus_slot, .bus_data, .out_addr(sa), .out_data(to[t]), .overrun(overrun[t]));
        end else begin : x
            assign to[t] = t == 31 ? aq : 36'd0;
            assign overrun[t] = 1'b0;
        end
    end endgenerate

    logic [287:0] ohold; logic [7:0] oe; logic [35:0] od;          // decode first, then store
    always_ff @(posedge clk) begin
        for (int i = 0; i < 8; i++) begin
            oe[i] <= bus_valid && bus_slot == 9'(504 + i);
            if (oe[i]) ohold[i * 36 +: 36] <= od;
        end
        od <= bus_data;
        if (frame) begin ext_out <= ohold; ohold <= '0; end
        if (!run) begin ext_out <= '0; ohold <= '0; end
    end
endmodule
`default_nettype wire
