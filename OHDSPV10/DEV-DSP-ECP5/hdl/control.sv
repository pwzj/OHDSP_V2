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

    logic rv; logic [7:0] rd; uart_rx #(.CLK_HZ(CLK_HZ), .BAUD(BAUD)) ur (.clk, .rx, .valid(rv), .data(rd));
    logic tv, tr; logic [7:0] td; uart_tx #(.CLK_HZ(CLK_HZ), .BAUD(BAUD)) ut (.clk, .valid(tv), .data(td), .ready(tr), .tx);

    // A serial byte takes hundreds of clocks, so nothing here is done in a hurry: requests are buffered whole,
    // replies are copied into a shift register once, and the checksum is worked out one bit per clock.
    (* ram_style = "block" *) logic [7:0] rxbuf [1024]; logic [9:0] ra; logic [7:0] rq, rq2;
    localparam logic [3:0] SYNC0 = 0, SYNC1 = 1, HEAD = 2, BODY = 3, CRC = 4, SETTLE = 5, CHECK = 6, EXEC = 7,
                           UNPACK = 8, STORE = 9, STEP = 10, REPLY = 11, SEND = 12, NEXT = 13, MWAIT = 14, GAP = 15;
    localparam logic [1:0] P_HEAD = 0, P_BODY = 1, P_CRC = 2;
    logic [3:0] st;
    logic [2:0] hn; logic [7:0] typ; logic [15:0] seq; logic [10:0] len, pos; logic [31:0] rcrc;
    logic [1:0] cn; logic [21:0] idle; logic gone; logic [15:0] crc_errors; logic [31:0] frames, tag;
    logic [7:0] status; logic [10:0] rlen; logic [7:0] a0, a1, a2, a3;
    logic [2:0] mod5;                                              // (len - 4) must be a multiple of 5 for WRITE
    logic [1:0] phase; logic [2:0] wn; logic [39:0] word;          // unpacking
    logic [119:0] sh; logic [3:0] left; logic [1:0] part; logic [7:0] mleft;   // sending
    logic run_q, bank_q; logic [31:0] over_q;

    // Checksum unit, shared by both directions. Pulse cgo with a byte in cd; cdone goes low two clocks later until finished
    logic [31:0] crc; logic [7:0] cd, cs; logic [3:0] cc; logic cgo, cdone;

    // Settings are assembled here, then sent out from a second set of registers that only has wires after it
    logic w_we; logic [4:0] w_tile; logic [2:0] w_space; logic [10:0] w_addr; logic [35:0] w_data;
    always_ff @(posedge clk) begin
        cfg_we <= w_we; cfg_tile <= w_tile; cfg_space <= w_space; cfg_addr <= w_addr; cfg_data <= w_data;
    end

    // Checks on the request, registered. Their inputs settle long before EXEC uses them
    logic crc_ok, len0, len1, len4, lenw, bit_bad, w_bad, w_busy, m_bad;
    always_ff @(posedge clk) begin
        cdone <= !cgo && cc == 0;
        run_q <= run; bank_q <= bank; over_q <= overrun;
        crc_ok <= rcrc == ~crc;
        len0 <= len == 0; len1 <= len == 1; len4 <= len == 4; lenw <= len >= 9 && mod5 == 0;
        bit_bad <= a0 > 1;
        w_bad <= a1 > 4 || (a1 != 4 && a0 >= TILES) || a3 > 7;
        // While running, only the coefficient bank that is not in use may be written
        w_busy <= run_q && (a1 != 2 || a3[2] == bank_q || bank_o != bank_q);
        m_bad <= a1 > 1 || a3 != 0 || a2 == 0 || a2 > 200;
    end

    initial begin st = SYNC0; run_o = 0; bank_o = 0; crc_errors = 0; frames = 0; tag = 0; idle = 0; gone = 0;
                  tv = 0; mtr_req = 0; w_we = 0; cfg_we = 0; cgo = 0; cc = 0; end

    always_ff @(posedge clk) begin
        rq <= rxbuf[ra]; rq2 <= rq; w_we <= 0; tv <= 0; mtr_req <= 0; cgo <= 0;
        if (cgo) begin cs <= cd; cc <= 4'd8; end
        else if (cc != 0) begin
            crc <= crc[0] ^ cs[0] ? (crc >> 1) ^ 32'hEDB88320 : crc >> 1; cs <= cs >> 1; cc <= cc - 1'b1;
        end
        if (frame) frames <= frames + 1'b1;
        idle <= rv || st == SYNC0 || st > CRC ? '0 : idle + 1'b1;
        gone <= idle == '1;
        case (st)
        SYNC0: if (rv && rd == 8'h4F) st <= SYNC1;
        SYNC1: if (rv) begin st <= rd == 8'h44 ? HEAD : rd == 8'h4F ? SYNC1 : SYNC0; hn <= 0; crc <= '1; end
        HEAD: if (rv) begin
            cd <= rd; cgo <= 1; hn <= hn + 1'b1; pos <= 0; cn <= 0; mod5 <= 0;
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
            cd <= rd; cgo <= 1; rxbuf[pos[9:0]] <= rd; pos <= pos + 1'b1;
            case (pos) 0: a0 <= rd; 1: a1 <= rd; 2: a2 <= rd; 3: a3 <= rd; default: mod5 <= mod5 == 4 ? 3'd0 : mod5 + 1'b1; endcase
            if (pos + 1'b1 == len) st <= CRC;
        end
        CRC: if (rv) begin
            rcrc <= {rd, rcrc[31:8]}; cn <= cn + 1'b1;
            if (cn == 3) st <= SETTLE;
        end
        SETTLE: st <= CHECK;                                       // crc_ok follows rcrc by one clock
        CHECK: if (crc_ok) st <= EXEC; else begin crc_errors <= crc_errors + 1'b1; st <= SYNC0; end
        EXEC: begin
            st <= REPLY; status <= OK; rlen <= 1; ra <= 4; pos <= 4; wn <= 0; phase <= 0; mleft <= a2;
            case (typ)
            IDENT:  if (!len0) status <= E_LEN; else rlen <= 9;
            STATUS: if (!len0) status <= E_LEN; else rlen <= 16;
            RUN:    if (!len1) status <= E_LEN; else if (bit_bad) status <= E_ARG; else run_o <= a0[0];
            BANK:   if (!len1) status <= E_LEN; else if (bit_bad) status <= E_ARG; else bank_o <= a0[0];
            TAG:    if (!len4) status <= E_LEN; else tag <= {a3, a2, a1, a0};
            WRITE:
                if (!lenw) status <= E_LEN;
                else if (w_bad) status <= E_ARG;
                else if (w_busy) status <= E_BUSY;
                else begin w_tile <= a0[4:0]; w_space <= a1[2:0]; w_addr <= {a3[2:0], a2}; st <= UNPACK; end
            METERS:
                if (!len4) status <= E_LEN;
                else if (m_bad) status <= E_ARG;
                else begin mtr_slot <= {a1[0], a0}; rlen <= 11'd1 + {3'd0, a2} + {1'b0, a2, 2'd0}; end
            default: status <= E_TYPE;
            endcase
        end
        // WRITE: five bytes per 36-bit word, low byte first, four clocks per byte
        UNPACK: begin
            phase <= phase + 1'b1;
            if (phase == 3) begin                                  // rq2 now holds byte ra
                word <= {rq2, word[39:8]}; ra <= ra + 1'b1; pos <= pos + 1'b1;
                wn <= wn == 4 ? 3'd0 : wn + 1'b1; if (wn == 4) st <= STORE;
            end
        end
        STORE: begin w_data <= word[35:0]; w_we <= 1; st <= STEP; end
        STEP: begin w_addr <= w_addr + 1'b1; st <= pos == len ? REPLY : UNPACK; end   // after w_we has been seen
        // Replies go out in parts: header, body (or one part per meter word), checksum
        REPLY: begin
            sh <= 120'({status, 5'd0, rlen, seq, typ | 8'h80, VERSION, 8'h44, 8'h4F});
            left <= 9; part <= P_HEAD; crc <= '1; st <= SEND;
        end
        SEND: if (tr && !tv) begin
            tv <= 1; td <= sh[7:0]; cd <= sh[7:0]; sh <= sh >> 8; left <= left - 1'b1;
            cgo <= part == P_BODY || (part == P_HEAD && left <= 7);        // the two sync bytes are not covered
            if (left == 1) st <= GAP;
        end
        GAP: st <= NEXT;                                           // cdone follows cgo by one clock
        NEXT: if (cdone) begin
            st <= SEND;
            if (part == P_CRC) st <= SYNC0;
            else if (typ == METERS && rlen != 1 && mleft != 0) begin part <= P_BODY; st <= MWAIT; end
            else if (part == P_HEAD && rlen != 1 && typ != METERS) begin
                part <= P_BODY; left <= typ == IDENT ? 4'd8 : 4'd15;
                sh <= typ == IDENT ? 120'({8'd8, 8'(FRAME_BITS), 8'(TILES), VERSION, "P", "S", "D", "T"})
                                   : {tag, crc_errors, over_q, frames, 6'd0, bank_q, run_q};
            end else begin part <= P_CRC; left <= 4; sh <= {88'd0, ~crc}; end
        end
        MWAIT: if (mtr_ack) begin
                sh <= 120'(mtr_data); left <= 5; mleft <= mleft - 1'b1; mtr_slot <= mtr_slot + 1'b1; st <= SEND;
            end else mtr_req <= 1;
        default: st <= SYNC0;
        endcase
        if (gone && st <= CRC) st <= SYNC0;                        // abandoned frame, about 43 ms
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
