namespace TileDsp;

/// <summary>
/// Bit-exact model of the tiles and frame bus, running the same image that is sent to the board.
/// Writes land WriteLatency instructions after they are issued, as in the hardware. REP is not modelled yet.
/// </summary>
public sealed class Simulator(Image image)
{
    readonly TileModel[] tiles = image.Tiles.Select(t => new TileModel(t)).ToArray();
    readonly long[] input = new long[8], held = new long[8];

    /// <summary>Runs one sample: takes 8 inputs, returns 8 outputs. Input to output takes three samples.</summary>
    public long[] Step(ReadOnlySpan<long> external)
    {
        external.CopyTo(input);
        var bus = new List<(int slot, long value)>();
        for (int s = 0; s < 512; s++)
        {
            ulong e = image.Schedule[s];
            if ((e >> 10 & 1) == 0) continue;
            int source = (int)(e >> 5 & 31), address = (int)(e & 31);
            bus.Add((s, source == 31 ? input[address & 7] : source < tiles.Length ? tiles[source].Outputs[address] : 0));
        }
        var result = (long[])held.Clone();
        Array.Clear(held);
        foreach (var (s, v) in bus) if (s >= 504) held[s - 504] = v;
        foreach (var t in tiles) t.Run(bus);
        return result;
    }

    sealed class TileModel(Image.TileImage t)
    {
        readonly long[] data = [.. t.Data.Select(Fixed.Signed), .. new long[Tile.DataWords - t.Data.Length]];
        readonly long[] coefs = t.Coefs.Select(Fixed.Signed).ToArray();
        long[] inputs = new long[Tile.Ports], nextInputs = new long[Tile.Ports];
        readonly long[] nextOutputs = new long[Tile.Ports];
        public long[] Outputs { get; } = new long[Tile.Ports];

        public void Run(List<(int slot, long value)> bus)
        {
            var acc = new Int128[4];
            var pending = new Queue<(int time, int dst, long value)>();
            for (int pc = 0; pc < t.Program.Length; pc++)
            {
                while (pending.Count > 0 && pending.Peek().time <= pc) Commit();
                ulong w = t.Program[pc];
                var op = (Op)(w >> 31 & 15);
                if (op == Op.Halt) break;
                if (op == Op.Nop) continue;
                int n = (int)(w >> 29 & 3), dst = (int)(w >> 20 & 511), a = (int)(w >> 10 & 1023), b = (int)(w & 1023);
                long x = a >= Tile.InputBase ? inputs[a - Tile.InputBase] : data[a];
                Int128 d = (Int128)x << 34, p = b < coefs.Length ? (Int128)x * coefs[b] : 0;
                Int128 r = op switch
                {
                    Op.Lda => d, Op.Adda => acc[n] + d, Op.Suba => acc[n] - d,
                    Op.Mul => p, Op.Mac => acc[n] + p, Op.Msub => acc[n] - p, Op.Mac2 => acc[n] + (p << 1),
                    Op.MulG => p << 6, Op.MacG => acc[n] + (p << 6),
                    Op.Rsb2 => (acc[n] << 1) - d,
                    Op.MinA or Op.MaxA => acc[n],
                    _ => throw new NotSupportedException(op.ToString())
                };
                if (op < Op.Rsb2) acc[n] = r;
                long v = Fixed.RoundAccumulator(r);
                if (op == Op.MinA) v = Math.Min(v, x);
                if (op == Op.MaxA) v = Math.Max(v, x);
                if ((w >> 35 & 1) != 0) pending.Enqueue((pc + Tile.WriteLatency, dst, v));
            }
            while (pending.Count > 0) Commit();
            nextOutputs.CopyTo(Outputs, 0);

            // The bus fills the buffer that the program reads in the next frame
            Array.Clear(nextInputs);
            int k = 0;
            foreach (var (slot, value) in bus)
                if (k < t.Listen.Length && (t.Listen[k] & 512) != 0 && (int)(t.Listen[k] & 511) == slot) nextInputs[k++] = value;
            (inputs, nextInputs) = (nextInputs, inputs);

            void Commit()
            {
                var (_, dst, v) = pending.Dequeue();
                if (dst >= Tile.OutputBase) nextOutputs[dst - Tile.OutputBase] = v; else data[dst] = v;
            }
        }
    }
}
