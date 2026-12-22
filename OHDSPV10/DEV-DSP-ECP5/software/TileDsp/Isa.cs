namespace TileDsp;

public enum Op { Nop, Lda, Adda, Suba, Mul, Mac, Msub, Mac2, MulG, MacG, Rsb2, MinA, MaxA, Rep, Halt }

/// <summary>One tile instruction. Dst below zero means "do not store".</summary>
public readonly record struct Instr(Op Op, int Dst = -1, int A = 0, int B = 0)
{
    public ulong Encode() =>
        (Dst >= 0 ? 1UL << 35 : 0) | (ulong)Op << 31 | (ulong)Math.Max(Dst, 0) << 20 | (ulong)A << 10 | (uint)B;

    public bool ReadsData => Op is not (Op.Nop or Op.Rep or Op.Halt);
}

public static class Tile
{
    public const int ProgramWords = 1024, DataWords = 1024, CoefWords = 1024;
    public const int InputBase = 992, OutputBase = 480, Ports = 32, WriteLatency = 14;

    /// <summary>
    /// Interleaves independent chains of instruction groups. A group is issued without gaps; it may start
    /// once everything it reads has been written. Tiles have no interlocks, so this is what makes programs correct.
    /// </summary>
    public static List<Instr> Schedule(IEnumerable<IEnumerable<Instr[]>> chains)
    {
        var program = new List<Instr>();
        var ready = new Dictionary<int, int>();
        var queues = chains.Select(c => new Queue<Instr[]>(c)).ToList();
        while (queues.Any(q => q.Count > 0))
        {
            var next = queues.FirstOrDefault(q => q.Count > 0 && CanIssue(q.Peek()));
            if (next == null) { program.Add(new Instr(Op.Nop)); continue; }
            foreach (var i in next.Dequeue())
            {
                if (i.Dst >= 0) ready[i.Dst] = program.Count + WriteLatency;
                program.Add(i);
            }
        }
        // Let the last results reach the output buffer before the program ends
        program.AddRange(Enumerable.Repeat(new Instr(Op.Nop), WriteLatency));
        program.Add(new Instr(Op.Halt));
        return program;

        bool CanIssue(Instr[] g) => !g.Where((i, n) => i.ReadsData && program.Count + n < ready.GetValueOrDefault(i.A)).Any();
    }
}
