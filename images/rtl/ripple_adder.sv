module full_adder (input  logic a, b, cin,
                   output logic sum, cout);
  assign sum  = a ^ b ^ cin;
  assign cout = (a & b) | (cin & (a ^ b));
endmodule

module ripple_adder #(parameter N = 4) (
    input  logic [N-1:0] a, b,
    output logic [N-1:0] sum,
    output logic         cout);

  logic [N:0] c;                 // carries, c[0] is the carry in
  assign c[0] = 1'b0;

  genvar i;
  generate
    for (i = 0; i < N; i++) begin : gen_fa
      full_adder fa (.a(a[i]), .b(b[i]), .cin(c[i]),
                     .sum(sum[i]), .cout(c[i+1]));
    end
  endgenerate

  assign cout = c[N];
endmodule
