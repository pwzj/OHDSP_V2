`default_nettype none
// Host link: framed protocol over an 8N1 serial line. See Interface-Spec.md.
module uart_rx #(parameter int CLK_HZ = 98304000, BAUD = 2000000) (
    input wire logic clk, rx, output logic valid, output logic [7:0] data);
    localparam logic [24:0] INC = 25'((64'(BAUD) * 8 * (64'd1 << 24)) / CLK_HZ);   // 8 ticks per bit
    logic [24:0] ph; logic [2:0] s; logic [2:0] tick; logic [3:0] n; logic busy = 0; logic [7:0] sh;
    always_ff @(posedge clk) begin
        s <= {s[1:0], rx}; valid <= 0;
        if (!busy) begin
            ph <= 0; tick <= 3'd4; n <= 0;                        // first sample half a bit after the edge
            if (s[2] && !s[1]) busy <= 1;
        end else begin
            ph <= {1'b0, ph[23:0]} + INC;
            if (ph[24]) begin
                tick <= tick + 1'b1;
                if (tick == 3'd7) begin
                    n <= n + 1'b1;
                    if (n == 0) begin if (s[1]) busy <= 0; end     // false start
                    else if (n <= 8) sh <= {s[1], sh[7:1]};
                    else begin busy <= 0; valid <= s[1]; data <= sh; end
                end
            end
        end
    end
endmodule

module uart_tx #(parameter int CLK_HZ = 98304000, BAUD = 2000000) (
    input wire logic clk, valid, input wire logic [7:0] data, output logic ready, tx);
    localparam logic [24:0] INC = 25'((64'(BAUD) * (64'd1 << 24)) / CLK_HZ);
    logic [24:0] ph; logic [9:0] sh = '1; logic [3:0] n = 0;
    assign ready = n == 0;
    always_ff @(posedge clk) begin
        tx <= sh[0];
        if (n == 0) begin ph <= 0; if (valid) begin sh <= {1'b1, data, 1'b0}; n <= 10; end end
        else begin
            ph <= {1'b0, ph[23:0]} + INC;
            if (ph[24]) begin sh <= {1'b1, sh[9:1]}; n <= n - 1'b1; end
        end
    end
endmodule

module control #(parameter int TILES = 16, FRAME_BITS = 11, CLK_HZ = 98304000, BAUD = 2000000) (
    input  wire logic        clk, rx, output logic tx,
    output logic             cfg_we, output logic [4:0] cfg_tile, output logic [2:0] cfg_space,
    output logic [10:0]      cfg_addr, output logic [35:0] cfg_data,
    output logic             run_o, bank_o,
    input  wire logic        run, bank, frame, input wire logic [31:0] overrun,
    output logic             mtr_req, output logic [8:0] mtr_slot,
    input  wire logic        mtr_ack, input wire logic [35:0] mtr_data);

    localparam logic [7:0] VERSION = 1, IDENT = 8'h01, STATUS = 8'h02, WRITE = 8'h10,
                           RUN = 8'h20, BANK = 8'h21, TAG = 8'h22, METERS = 8'h30;
    localparam logic [7:0] OK = 0, E_TYPE = 1, E_LEN = 2, E_ARG = 3, E_BUSY = 4;

    function automatic [31:0] crc8(input [31:0] c, input [7:0] d);
        logic [31:0] x; x = c ^ {24'd0, d};
        for (int i = 0; i < 8; i++) x = x[0] ? (x >> 1) ^ 32'hEDB88320 : x >> 1;
        crc8 = x;
    endfunction

    logic rv; logic [7:0] rd; uart_rx #(.CLK_HZ(CLK_HZ), .BAUD(BAUD)) ur (.clk, .rx, .valid(rv), .data(rd));
    logic tv, tr; logic [7:0] td; uart_tx #(.CLK_HZ(CLK_HZ), .BAUD(BAUD)) ut (.clk, .valid(tv), .data(td), .ready(tr), .tx);

    (* ram_style = "block" *) logic [7:0] rxbuf [1024]; logic [9:0] ra; logic [7:0] rq;
    localparam logic [3:0] SYNC0 = 0, SYNC1 = 1, HEAD = 2, BODY = 3, CRC = 4, CHECK = 5, EXEC = 6, WRD0 = 7,
                           WRD1 = 8, WR = 9, REPLY = 10, MWAIT = 11, SEND = 12;
    logic [3:0] st;
    logic [2:0] hn; logic [7:0] typ; logic [15:0] seq; logic [10:0] len, pos; logic [31:0] crc, rcrc;
    logic [1:0] cn; logic [21:0] idle; logic [15:0] crc_errors; logic [31:0] frames, tag;
    logic [7:0] status; logic [10:0] rlen, ri; logic [2:0] wn; logic [31:0] sh4; logic [2:0] args;
    logic [7:0] a0, a1, a2, a3; logic [2:0] mb; logic [39:0] mw; logic [31:0] tcrc;
    // Requires (len - 4) to be a multiple of 5; tracked while receiving
    logic [2:0] mod5;

    initial begin st = SYNC0; run_o = 0; bank_o = 0; crc_errors = 0; frames = 0; tag = 0; idle = 0; tv = 0; mtr_req = 0; cfg_we = 0; end

    logic [7:0] fixed;                                             // reply byte ri, fixed-format replies
    wire [10:0] pi = ri - 11'd8;
    always_comb begin
        fixed = 0;
        if (typ == IDENT) case (pi[4:0])
            1: fixed = "T"; 2: fixed = "D"; 3: fixed = "S"; 4: fixed = "P";
            5: fixed = VERSION; 6: fixed = 8'(TILES); 7: fixed = 8'(FRAME_BITS); 8: fixed = 8'd8;
            default: fixed = 0;
        endcase
        else if (typ == STATUS) case (pi[4:0])
            1: fixed = {6'd0, bank, run};
            2: fixed = frames[7:0]; 3: fixed = frames[15:8]; 4: fixed = frames[23:16]; 5: fixed = frames[31:24];
            6: fixed = overrun[7:0]; 7: fixed = overrun[15:8]; 8: fixed = overrun[23:16]; 9: fixed = overrun[31:24];
            10: fixed = crc_errors[7:0]; 11: fixed = crc_errors[15:8];
            12: fixed = tag[7:0]; 13: fixed = tag[15:8]; 14: fixed = tag[23:16]; 15: fixed = tag[31:24];
            default: fixed = 0;
        endcase
    end
    wire [15:0] rl16 = 16'(rlen);
    logic [7:0] out;
    always_comb case (ri)
        0: out = 8'h4F; 1: out = 8'h44; 2: out = VERSION; 3: out = typ | 8'h80;
        4: out = seq[7:0]; 5: out = seq[15:8]; 6: out = rl16[7:0]; 7: out = rl16[15:8];
        8: out = status;
        default: out = ri >= rlen + 11'd8 ? tcrc[7:0] : typ == METERS ? mw[7:0] : fixed;
    endcase

    always_ff @(posedge clk) begin
        rq <= rxbuf[ra]; cfg_we <= 0; tv <= 0; mtr_req <= 0;
        if (frame) frames <= frames + 1'b1;
        idle <= rv || st == SYNC0 || st > CRC ? '0 : idle + 1'b1;
        case (st)
        SYNC0: if (rv && rd == 8'h4F) st <= SYNC1;
        SYNC1: if (rv) begin st <= rd == 8'h44 ? HEAD : rd == 8'h4F ? SYNC1 : SYNC0; hn <= 0; crc <= '1; end
        HEAD: if (rv) begin
            crc <= crc8(crc, rd); hn <= hn + 1'b1; pos <= 0; cn <= 0; mod5 <= 0;
            case (hn)
                0: if (rd != VERSION) st <= SYNC0;
                1: typ <= rd;
                2: seq[7:0] <= rd;
                3: seq[15:8] <= rd;
                4: len[7:0] <= rd;
                default: begin
                    len[10:8] <= rd[2:0];
                    st <= rd > 4 || (rd == 4 && len[7:0] != 0) ? SYNC0 : {rd, len[7:0]} == 0 ? CRC : BODY;
                end
            endcase
        end
        BODY: if (rv) begin
            crc <= crc8(crc, rd); rxbuf[pos[9:0]] <= rd; pos <= pos + 1'b1;
            case (pos) 0: a0 <= rd; 1: a1 <= rd; 2: a2 <= rd; 3: a3 <= rd; default: mod5 <= mod5 == 4 ? 3'd0 : mod5 + 1'b1; endcase
            if (pos + 1'b1 == len) st <= CRC;
        end
        CRC: if (rv) begin
            rcrc <= {rd, rcrc[31:8]}; cn <= cn + 1'b1;
            if (cn == 3) st <= CHECK;
        end
        CHECK: if (rcrc == ~crc) st <= EXEC; else begin crc_errors <= crc_errors + 1'b1; st <= SYNC0; end
        EXEC: begin
            st <= REPLY; status <= OK; rlen <= 1; ra <= 4; pos <= 4; wn <= 0;
            case (typ)
            IDENT:  if (len != 0) status <= E_LEN; else rlen <= 9;
            STATUS: if (len != 0) status <= E_LEN; else rlen <= 16;
            RUN:    if (len != 1) status <= E_LEN; else if (a0 > 1) status <= E_ARG; else run_o <= a0[0];
            BANK:   if (len != 1) status <= E_LEN; else if (a0 > 1) status <= E_ARG; else bank_o <= a0[0];
            TAG:    if (len != 4) status <= E_LEN; else tag <= {a3, a2, a1, a0};
            WRITE:
                if (len < 9 || mod5 != 0) status <= E_LEN;
                else if (a1 > 4 || (a1 != 4 && a0 >= TILES) || a3 > 7) status <= E_ARG;
                // While running, only the coefficient bank that is not in use may be written
                else if (run && (a1 != 2 || a3[2] == bank || bank_o != bank)) status <= E_BUSY;
                else begin cfg_tile <= a0[4:0]; cfg_space <= a1[2:0]; cfg_addr <= {a3[2:0], a2}; st <= WRD0; end
            METERS:
                if (len != 4) status <= E_LEN;
                else if (a1 > 1 || a3 != 0 || a2 == 0 || a2 > 200) status <= E_ARG;
                else begin mtr_slot <= {a1[0], a0}; rlen <= 11'd1 + {3'd0, a2} + {1'b0, a2, 2'd0}; end
            default: status <= E_TYPE;
            endcase
        end
        // WRITE: five bytes per 36-bit word, low byte first
        WRD0: begin ra <= ra + 1'b1; st <= WRD1; end
        WRD1: begin
            ra <= ra + 1'b1; pos <= pos + 1'b1; wn <= wn + 1'b1;
            if (wn < 4) sh4 <= {rq, sh4[31:8]};
            else begin
                cfg_data <= {rq[3:0], sh4}; cfg_we <= 1; wn <= 0;
                st <= pos + 1'b1 == len ? REPLY : WR;
            end
        end
        // The address must stay valid with cfg_we, so step it one clock later
        WR: begin
            cfg_addr <= cfg_addr + 1'b1; wn <= 1; pos <= pos + 1'b1; ra <= ra + 1'b1;
            sh4 <= {rq, sh4[31:8]}; st <= WRD1;
        end
        REPLY: begin ri <= 0; tcrc <= '1; mb <= 0; st <= SEND; end
        MWAIT: if (mtr_ack) begin mw <= {4'd0, mtr_data}; mtr_slot <= mtr_slot + 1'b1; st <= SEND; end
               else mtr_req <= 1;
        SEND: if (tr && !tv) begin
            tv <= 1; td <= out; ri <= ri + 1'b1;
            if (ri >= 2 && ri < rlen + 11'd8) tcrc <= ri == rlen + 11'd7 ? ~crc8(tcrc, out) : crc8(tcrc, out);
            if (ri >= rlen + 11'd8) tcrc <= tcrc >> 8;
            if (typ == METERS && ri >= 8 && ri + 1'b1 < rlen + 11'd8) begin
                mw <= mw >> 8; mb <= mb == 4 ? 3'd0 : mb + 1'b1;
                if (ri == 8 || mb == 4) begin mb <= 0; st <= MWAIT; end
            end
            if (ri == rlen + 11'd11) st <= SYNC0;
        end
        default: st <= SYNC0;
        endcase
        if (idle == '1) st <= SYNC0;                               // abandoned frame, about 43 ms
    end
endmodule

// Peak hold for every bus slot. Reading a slot clears it.
module meters (
    input wire logic clk, frame, bus_valid, input wire logic [8:0] bus_slot, input wire logic [35:0] bus_data,
    input wire logic req, input wire logic [8:0] slot, output logic ack, output logic [35:0] data);
    (* ram_style = "block" *) logic [35:0] peak [512]; initial for (int i = 0; i < 512; i++) peak[i] = 0;
    logic [3:0] quiet; logic v1, v2, v3, r1, r2, r3; logic [8:0] a1, a2, a3; logic [35:0] m1, m2, m3, q, q2, w; logic we; logic [8:0] wa;
    logic gt; logic [35:0] m4; logic [8:0] a4; logic v4;
    initial quiet = 0;
    // Host reads wait for a gap in bus traffic. A new peak in the same slot during those few clocks can be missed
    wire start = req && quiet[3] && !frame && !bus_valid && !r1 && !r2 && !r3 && !ack;
    always_ff @(posedge clk) begin
        quiet <= bus_valid || frame ? 4'd0 : quiet[3] ? quiet : quiet + 1'b1;
        v1 <= bus_valid; r1 <= start; a1 <= bus_valid ? bus_slot : slot;
        m1 <= bus_data[35] ? ~bus_data : bus_data;                 // magnitude, one LSB low for negatives
        q <= peak[a1]; v2 <= v1; r2 <= r1; a2 <= a1; m2 <= m1;
        q2 <= q; v3 <= v2; r3 <= r2; a3 <= a2; m3 <= m2;
        gt <= m3 > q2; v4 <= v3; a4 <= a3; m4 <= m3;
        ack <= r3; if (r3) data <= q2;
        we <= (v4 && gt) || ack; wa <= a4; w <= ack ? 36'd0 : m4;
        if (we) peak[wa] <= w;
    end
endmodule
`default_nettype wire
