`default_nettype none
// One DSP tile: G1 timing/precision prototype. See Design-Notes.md section 5.
// Not included yet: LOG2/EXP2/RECIP/NOISE, SHL/SHR, SEL, data x data, fault handling.
// Instruction: [35] store, [34:31] op, [30:29] acc, [28:20] dst, [19:10] a (data), [9:0] b (coef)
// No interlocks: the assembler must leave LATENCY slots between a store and its first read.
// Kept separate in synthesis: otherwise Yosys merges identical registers of different tiles into one shared copy,
// and signals then have to cross the chip between tiles.
(* keep_hierarchy *)
module tile #(parameter int ID = 0) (
    input  wire logic        clk, run_i, frame_i, coef_bank_i,
    input  wire logic        cfg_we,
    input  wire logic [4:0]  cfg_tile,
    input  wire logic [1:0]  cfg_space,          // 0 program, 1 data, 2 coefficients, 3 bus listen list
    input  wire logic [10:0] cfg_addr,
    input  wire logic [35:0] cfg_data,
    input  wire logic        bus_valid,          // frame bus broadcast
    input  wire logic [8:0]  bus_slot,
    input  wire logic [35:0] bus_data,
    input  wire logic [4:0]  out_addr,           // frame bus reads this tile's outputs
    output logic [35:0] out_data,
    output logic        overrun);           // program was still running at the next frame

    localparam logic [3:0] NOP=0, LDA=1, ADDA=2, SUBA=3, MUL=4, MAC=5, MSUB=6, MAC2=7,
                           MULG=8, MACG=9, RSB2=10, MINA=11, MAXA=12, REP=13, HALT=14;

    // Local copies, so that nothing crosses the chip and then passes through logic in one clock
    logic run = 0, frame = 0, coef_bank = 0;
    always_ff @(posedge clk) begin run <= run_i; frame <= frame_i; coef_bank <= coef_bank_i; end

    // Configuration bus, registered locally
    logic cwe; logic [1:0] csp; logic [10:0] cad; logic [35:0] cda;
    always_ff @(posedge clk) begin
        cwe <= cfg_we && cfg_tile == 5'(ID); csp <= cfg_space; cad <= cfg_addr; cda <= cfg_data;
    end

    // no_rw_check: never read and written at the same address together. Programs are only written while stopped, and
    // coefficients only in the spare bank. Data memory does not have it, because a program may do this
    (* ram_style = "block", no_rw_check *) logic [35:0] prog [1024];
    (* ram_style = "block" *) logic [35:0] data [1024];

    // Fetch and loop control. REP: a = last body offset, b = extra passes, dst = {coef stride, data stride}
    logic [9:0] pc, loop_start, loop_end, loop_cnt, off_d, off_c;
    logic [4:0] str_d; logic [3:0] str_c;
    logic going, in_loop, go1, go2, bankframe;
    logic [35:0] ir_q, ir;
    logic [9:0] od1, oc1, od2, oc2;
    logic rep_d1; logic [9:0] pc1, pc2;
    wire at_end = in_loop && pc == loop_end;
    always_ff @(posedge clk) begin
        if (cwe && csp == 0) prog[cad[9:0]] <= cda;
        ir_q <= prog[pc];
        ir   <= ir_q;
        go1 <= going; go2 <= go1; pc1 <= pc; pc2 <= pc1;
        od1 <= off_d; oc1 <= off_c; od2 <= od1; oc2 <= oc1;
        if (!run) overrun <= 0; else if (frame && going) overrun <= 1;
        if (!run) begin going <= 0; in_loop <= 0; bankframe <= 0; end
        else if (frame) begin
            pc <= 0; going <= 1; in_loop <= 0; off_d <= 0; off_c <= 0;
            go1 <= 0; go2 <= 0; bankframe <= ~bankframe;
        end else begin
            pc <= at_end && loop_cnt != 0 ? loop_start : pc + 10'd1;
            if (at_end) begin
                if (loop_cnt != 0) begin
                    loop_cnt <= loop_cnt - 10'd1; off_d <= off_d + 10'(str_d); off_c <= off_c + 10'(str_c);
                end else begin in_loop <= 0; off_d <= 0; off_c <= 0; end
            end
            // REP must be followed by three NOPs; the body starts at the fourth slot
            if (go2 && ir[34:31] == REP) begin
                in_loop <= 1; loop_start <= pc2 + 10'd4; loop_end <= pc2 + 10'd4 + ir[19:10];
                loop_cnt <= ir[9:0]; str_d <= ir[24:20]; str_c <= ir[28:25];
            end
            if (go2 && ir[34:31] == HALT) begin going <= 0; go1 <= 0; go2 <= 0; end
        end
    end

    // Address stage: 0-15 are absolute temporaries, 992+ is the bus input buffer
    logic [3:0] op3; logic st3, io3; logic [1:0] ac3; logic [8:0] ds3; logic [9:0] da3, ca3;
    wire dst_abs = ir[28:24] == 0 || ir[28:25] == 4'hF;
    wire src_abs = ir[19:14] == 0 || ir[19:15] == 5'h1F;
    always_ff @(posedge clk) begin
        op3 <= go2 ? ir[34:31] : NOP;
        st3 <= go2 && ir[35] && ir[34:31] != REP && ir[34:31] != HALT;
        ac3 <= ir[30:29];
        ds3 <= dst_abs ? ir[28:20] : ir[28:20] + od2[8:0];
        da3 <= src_abs ? ir[19:10] : ir[19:10] + od2;
        ca3 <= ir[9:0] + oc2;
        io3 <= ir[19:15] == 5'h1F;
    end

    // Bus input buffer: double-banked, 32 words, filled from an ordered list of slots
    (* ram_style = "distributed" *) logic [35:0] inbuf [64]; logic [9:0] listen [32];
    logic [4:0] lp, hc; logic [9:0] lcur, lnext; logic [1:0] prime; logic bv; logic [8:0] bs; logic [35:0] bd, bd2; logic hit; logic [4:0] hp;
    // The next two list entries are held in registers, so matching a slot involves no memory read
    wire match = bv && lcur[9] && lcur[8:0] == bs;
    wire step = match || prime != 0;
    always_ff @(posedge clk) begin
        if (cwe && csp == 3) listen[cad[4:0]] <= cda[9:0];
        bv <= bus_valid; bs <= bus_slot; bd <= bus_data; bd2 <= bd;
        hit <= match; hp <= hc;
        if (frame || !run) begin lp <= 0; hc <= 0; prime <= 2; end
        else begin
            if (step) begin lcur <= lnext; lnext <= listen[lp]; lp <= lp + 5'd1; end
            if (match) hc <= hc + 5'd1;
            if (prime != 0) prime <= prime - 1'b1;
        end
        if (hit) inbuf[{bankframe, hp}] <= bd2;
    end

    // Operand read
    logic [35:0] dq, cq, iq, dr, cr, ir5, x5, c5; logic io4, io5;
    logic wr_en; logic [8:0] wr_ad; logic [35:0] wr_da;
    wire dw = wr_en || (cwe && csp == 1);
    wire [9:0]  dwa = wr_en ? {1'b0, wr_ad} : cad[9:0];
    wire [35:0] dwd = wr_en ? wr_da : cda;
    always_ff @(posedge clk) begin
        if (dw) data[dwa] <= dwd;
        dq <= data[da3];
        iq <= inbuf[{~bankframe, da3[4:0]}]; io4 <= io3;
        dr <= dq; ir5 <= iq; cr <= cq; io5 <= io4;   // block RAM outputs are slow: no logic here
        x5 <= io5 ? ir5 : dr; c5 <= cr;
    end

    // Four 2048 x 9 memories, so that no multiplexer is needed after the slow memory outputs
    genvar k;
    generate for (k = 0; k < 4; k++) begin : cm
        (* ram_style = "block", no_rw_check *) logic [8:0] coef [2048];
        always_ff @(posedge clk) begin
            if (cwe && csp == 2) coef[cad] <= cda[k * 9 +: 9];
            cq[k * 9 +: 9] <= coef[{coef_bank, ca3}];
        end
    end endgenerate

    // Control pipeline: index = clocks after the address stage
    // Plain vectors, not structs: Yosys silently mishandles arrays of structs. {op, st, ac, ds}
    logic [15:0] c [1:7];
    logic [35:0] xd [6:12];
    always_ff @(posedge clk) begin
        c[1] <= {op3, st3, ac3, ds3};
        for (int i = 2; i <= 7; i++) c[i] <= c[i-1];
        xd[6] <= x5;
        for (int i = 7; i <= 12; i++) xd[i] <= xd[i-1];
        if (!run) for (int i = 1; i <= 7; i++) c[i] <= '0;
    end
    // c[3] lines up with x5/c5; the product is valid with c[7]; xd[9] lines up with c[7]
    logic [71:0] prod;
    mul36 mul (.clk, .a(x5), .b(c5), .p(prod));

    // Align to 62 fraction bits
    logic [79:0] addend;
    wire [3:0] c_op = c[7][15:12];
    logic [3:0] e_op, f_op, g_op, h_op; logic e_st, f_st, g_st, h_st;
    logic [1:0] e_ac; logic [8:0] e_ds, f_ds, g_ds, h_ds;
    wire signed [79:0] p80 = {{8{prod[71]}}, prod};
    wire signed [79:0] d80 = {{10{xd[9][35]}}, xd[9], 34'b0};
    wire neg = c_op == SUBA || c_op == MSUB;
    logic [79:0] sel;
    always_comb case (c_op)
        MUL, MAC, MSUB: sel = p80;
        MAC2:           sel = p80 <<< 1;
        MULG, MACG:     sel = p80 <<< 6;
        MINA, MAXA, RSB2, NOP: sel = 80'd0;          // accumulator passes through unchanged
        default:        sel = d80;
    endcase
    always_ff @(posedge clk) begin addend <= sel ^ {80{neg}}; {e_op, e_st, e_ac, e_ds} <= c[7]; end

    // Accumulate (single-cycle loop)
    logic [79:0] acc [4]; logic [79:0] res; logic cin, load, keep;
    always_ff @(posedge clk) begin
        cin  <= neg;
        load <= c_op == LDA || c_op == MUL || c_op == MULG;
        keep <= c_op == NOP || c_op >= RSB2;
    end
    wire [79:0] cur  = acc[e_ac];
    wire [79:0] sum  = (load ? 80'd0 : cur) + addend + 80'(cin);
    always_ff @(posedge clk) begin
        res <= sum; f_op <= e_op; f_st <= e_st; f_ds <= e_ds;
        if (!keep) acc[e_ac] <= sum;
    end

    // RSB2: result = 2 x accumulator - data
    logic [79:0] tmp; logic [3:0] n_op; logic n_st; logic [8:0] n_ds;
    wire signed [79:0] d80f = {{10{xd[11][35]}}, xd[11], 34'b0};
    wire rs = f_op == RSB2;
    always_ff @(posedge clk) begin
        tmp <= (rs ? res << 1 : res) + (rs ? ~d80f : 80'd0) + 80'(rs);
        n_op <= f_op; n_st <= f_st; n_ds <= f_ds;
    end

    // Round, saturate, min/max, write back
    logic signed [46:0] rnd; logic [35:0] sat;
    wire signed [46:0] rfull = $signed({tmp[79], tmp[79:34]}) + 47'(tmp[33]);
    logic [35:0] mx, my;
    wire lt = $signed(sat) < $signed(my);
    always_ff @(posedge clk) begin
        rnd <= rfull; g_op <= n_op; g_st <= n_st; g_ds <= n_ds; mx <= xd[12];
        sat <= (rnd[46:35] == {12{rnd[46]}}) ? rnd[35:0] : {rnd[46], {35{~rnd[46]}}};
        h_op <= g_op; h_st <= g_st; h_ds <= g_ds; my <= mx;
        wr_en <= h_st && h_ds[8:5] != 4'hF; wr_ad <= h_ds;
        wr_da <= (h_op == MINA && !lt) || (h_op == MAXA && lt) ? my : sat;
    end

    // Tile outputs: dst 480+ goes to a double-banked buffer
    (* ram_style = "distributed" *) logic [35:0] outbuf [64]; logic ow; logic [4:0] owa;
    always_ff @(posedge clk) begin
        ow <= h_st && h_ds[8:5] == 4'hF; owa <= h_ds[4:0];
        if (ow) outbuf[{bankframe, owa}] <= wr_da;
        out_data <= outbuf[{~bankframe, out_addr}];
    end
endmodule
`default_nettype wire
