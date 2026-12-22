`default_nettype none
// G1 timing harness: N tiles on the frame bus, serial configuration and one serial audio pair.
module g1_top #(parameter int TILES = 16, parameter int FRAME_BITS = 11) (
    input wire logic clk, sck, mosi, cs_n, run_i, bank_i, sd_i, output logic sd_o, output logic lrck_o);
    logic run, bank, frame, fr0; logic [FRAME_BITS-1:0] cnt;
    always_ff @(posedge clk) begin
        run <= run_i; cnt <= run ? cnt + 1'b1 : '0;
        fr0 <= run && cnt == '1; frame <= fr0; lrck_o <= cnt[FRAME_BITS-1];
        if (fr0) bank <= bank_i;
    end
    // 56-bit configuration word: tile 5, space 3 (4 = bus schedule), addr 12, data 36
    logic [2:0] sk; logic [1:0] csr, mo; logic [55:0] sh; logic cwe; logic [55:0] cw;
    always_ff @(posedge clk) begin
        sk <= {sk[1:0], sck}; csr <= {csr[0], cs_n}; mo <= {mo[0], mosi}; cwe <= 0;
        if (sk[2:1] == 2'b01 && !csr[1]) sh <= {sh[54:0], mo[1]};
        if (csr == 2'b01) begin cwe <= 1; cw <= sh; end
    end
    // Bus schedule: valid, source (5 bits), source address (5 bits). Source 31 = audio input
    (* ram_style = "block" *) logic [10:0] sched [512]; logic [10:0] sq, sr, s1, s2, s3;
    logic [8:0] slot, n0, n1, n2, n3, n4, n5; logic act; logic [5:0] av;
    always_ff @(posedge clk) begin
        if (cwe && cw[50]) sched[cw[44:36]] <= cw[10:0];
        if (frame) begin slot <= 0; act <= 1; end else begin slot <= slot + 1'b1; if (slot == '1) act <= 0; end
        if (!run) act <= 0;
        sq <= sched[slot]; sr <= sq; s1 <= sr; s2 <= s1; s3 <= s2;
        n0 <= slot; n1 <= n0; n2 <= n1; n3 <= n2; n4 <= n3; n5 <= n4; av <= {av[4:0], act};
    end
    logic [35:0] to [32]; logic [35:0] q0 [8]; logic [35:0] q1 [2]; logic [35:0] bus; logic bv; logic [8:0] bn;
    logic [35:0] ain, aout, ash; logic [4:0] sa;
    logic s4m, v4;
    always_ff @(posedge clk) begin
        sa <= sr[4:0];                                     // s1 time; tile data valid at s2 time
        for (int i = 0; i < 8; i++) q0[i] <= to[{i[2:0], s2[6:5]}];
        for (int i = 0; i < 2; i++) q1[i] <= q0[{i[0], s3[8:7]}];
        bus <= q1[s4m]; bv <= av[5] & v4; bn <= n5;
    end
    always_ff @(posedge clk) begin s4m <= s3[9]; v4 <= s3[10]; end
    genvar t;
    generate for (t = 0; t < 32; t++) begin : g
        if (t < TILES) begin : u
            tile #(.ID(t)) i (.clk, .run, .frame, .coef_bank(bank), .cfg_we(cwe && !cw[50]), .cfg_tile(cw[55:51]),
                .cfg_space(cw[49:48]), .cfg_addr(cw[46:36]), .cfg_data(cw[35:0]),
                .bus_valid(bv), .bus_slot(bn), .bus_data(bus), .out_addr(sa), .out_data(to[t]));
        end else assign to[t] = t == 31 ? ain : 36'd0;
    end endgenerate
    // Serial audio stand-in: one 32-bit word per half frame; bus slot 511 goes to the output
    logic [31:0] ir;
    always_ff @(posedge clk) begin
        if (&cnt[FRAME_BITS-7:0]) begin ir <= {ir[30:0], sd_i}; ash <= {ash[34:0], 1'b0}; end
        if (frame) begin ain <= {{8{ir[31]}}, ir[30:3]}; ash <= aout; end
        if (bv && bn == 9'd511) aout <= bus;
        sd_o <= ash[27];
    end
endmodule
`default_nettype wire
