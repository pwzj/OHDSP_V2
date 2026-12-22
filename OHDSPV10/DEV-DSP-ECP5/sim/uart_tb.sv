// Serial receiver and transmitter at the real clock and baud rate, with speed errors.
// iverilog -g2012 -o uart.vvp sim/uart_tb.sv hdl/control.sv && vvp -n uart.vvp
`timescale 1ps/1ps
module uart_tb;
    logic clk = 0; always #5086 clk = ~clk;                        // 98.31 MHz
    logic line = 1; wire v; wire [7:0] d; logic send = 0; logic [7:0] td = 0; wire ready, tx;
    uart_rx rx (.clk(clk), .rx(line), .valid(v), .data(d));
    uart_tx t (.clk(clk), .valid(send), .data(td), .ready(ready), .tx(tx));
    int got, bad; logic [7:0] q [256]; int bit_ps; logic [7:0] b; realtime t0, t1;
    always @(posedge clk) if (v) begin if (d !== q[got]) bad = bad + 1; got = got + 1; end
    initial begin
        #1000000;
        for (int e = -3; e <= 3; e++) begin                        // percent speed error at the sender
            got = 0; bad = 0; bit_ps = 500000 * (100 + e) / 100;
            for (int i = 0; i < 256; i++) begin
                q[i] = i * 37 + 5; b = q[i]; line = 0; #bit_ps;
                for (int j = 0; j < 8; j++) begin line = b[j]; #bit_ps; end
                line = 1; #bit_ps;                                 // back to back, one stop bit
            end
            #2000000; $display("sender %0d%%: %0d of 256 received, %0d wrong", e, got, bad);
        end
        @(negedge clk); td = 8'h55; send = 1; @(negedge clk); send = 0;
        @(negedge tx); t0 = $realtime; repeat (4) @(negedge tx); t1 = $realtime;
        $display("transmit bit time %0.1f ns (500 wanted)", (t1 - t0) / 8000.0); $finish;
    end
endmodule
