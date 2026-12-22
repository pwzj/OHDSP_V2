namespace TileDsp;

/// <summary>Everything to be written to the board. All words are raw 36-bit values.</summary>
public sealed class Image
{
    public sealed class TileImage
    {
        public ulong[] Program = [], Coefs = [], Listen = [];
        public ulong[] Data = [];
        public int Cycles;
    }
    public List<TileImage> Tiles = [];
    public ulong[] Schedule = new ulong[512];

    /// <summary>Identifies the structure. Two images with the same tag differ only in coefficients.</summary>
    public uint Tag
    {
        get
        {
            var bytes = new List<byte>();
            void Add(ulong[] words) { bytes.AddRange(BitConverter.GetBytes(words.Length)); foreach (var w in words) bytes.AddRange(BitConverter.GetBytes(w)); }
            foreach (var t in Tiles) { Add(t.Program); Add(t.Listen); Add(t.Data); bytes.AddRange(BitConverter.GetBytes(t.Coefs.Length)); }
            Add(Schedule);
            return Crc32.Compute(bytes.ToArray()) | 1;      // never 0, which means "nothing loaded"
        }
    }
}

/// <summary>
/// First compiler: each channel lives entirely in one tile, so every output has the same latency.
/// </summary>
public static class Compiler
{
    const int FirstState = 0, StateLimit = Tile.OutputBase;
    const int ExternalSource = 31, ExternalOutputSlot = 504;

    public static Image Compile(Project p, int tiles, int cyclesPerFrame = 2048)
    {
        // Place the longest channels first, always on the tile with the least work
        var work = p.Channels.Select(c => (c, cost: 1 + c.Filters.SelectMany(Project.Sections).Sum(s => Cost(s.Type))))
                             .OrderByDescending(x => x.cost).ToList();
        var placed = Enumerable.Range(0, tiles).Select(_ => new List<Project.Channel>()).ToArray();
        var load = new int[tiles];
        foreach (var (c, cost) in work)
        {
            int t = Array.IndexOf(load, load.Min());
            placed[t].Add(c); load[t] += cost;
        }

        var image = new Image();
        int slot = 0;
        // External inputs in use get one bus slot each; tiles listen to the slots they need
        var inputSlot = new Dictionary<int, int>();
        foreach (int i in p.Channels.Select(c => c.Input).Distinct().Order())
        {
            inputSlot[i] = slot;
            image.Schedule[slot++] = Entry(ExternalSource, i - 1);
        }
        for (int t = 0; t < tiles; t++)
        {
            var tile = BuildTile(placed[t], p.SampleRate, inputSlot);
            if (tile.Cycles > cyclesPerFrame) throw new ProjectException($"tile {t} needs {tile.Cycles} cycles; {cyclesPerFrame} are available");
            image.Tiles.Add(tile);
            for (int n = 0; n < placed[t].Count; n++)
                image.Schedule[ExternalOutputSlot + placed[t][n].Output - 1] = Entry(t, n);
        }
        return image;

        static ulong Entry(int source, int address) => 1UL << 10 | (ulong)source << 5 | (uint)address;
    }

    static int Cost(string type) => type switch { "lowpass" => 9, "peak" or "notch" or "allpass" => 11, _ => 12 };

    static Image.TileImage BuildTile(List<Project.Channel> channels, double fs, Dictionary<int, int> inputSlot)
    {
        var coefs = new List<ulong>();
        int next = FirstState;
        int Data(int n) { int a = next; next += n; if (next > StateLimit) throw new ProjectException("out of tile data memory"); return a; }
        int Coef(double v, int fraction)
        {
            double limit = fraction == Fixed.CoefFraction ? 2 : 128;
            if (!(Math.Abs(v) < limit)) throw new ProjectException($"coefficient {v} is out of range");
            coefs.Add(Fixed.Word(Fixed.FromDouble(v, fraction)));
            if (coefs.Count > Tile.CoefWords) throw new ProjectException("out of tile coefficient memory");
            return coefs.Count - 1;
        }
        int G(double v) => Coef(v, Fixed.CoefFraction);
        int M(double v) => Coef(v, Fixed.AudioFraction);

        // The listen list must be in slot order
        var listen = channels.Select(c => inputSlot[c.Input]).Distinct().Order().ToList();
        var chains = new List<List<Instr[]>>();
        for (int n = 0; n < channels.Count; n++)
        {
            var c = channels[n];
            var chain = new List<Instr[]>();
            int x = Tile.InputBase + listen.IndexOf(inputSlot[c.Input]);
            foreach (var f in c.Filters.SelectMany(Project.Sections))
            {
                var d = Svf.Design(f.Type, f.F, f.Q, f.GainDb, fs);
                int s1 = Data(2), s2 = s1 + 1, v3 = Data(4), v1 = v3 + 1, v2 = v3 + 2, y = v3 + 3;
                int a1 = G(d.A1), a2 = G(d.A2), a3 = G(d.A3);
                chain.Add([new(Op.Lda, A: x), new(Op.Suba, v3, s2)]);
                // Both halves read the old s1, so they must stay in one group
                chain.Add([
                    new(Op.Mul, A: s1, B: a1), new(Op.Mac, v1, v3, a2), new(Op.Rsb2, s1, s1),
                    new(Op.Lda, A: s2), new(Op.Mac, A: s1, B: a2), new(Op.Mac, v2, v3, a3), new(Op.Rsb2, s2, s2)]);
                switch (f.Type)
                {
                    case "lowpass": y = v2; break;
                    case "highpass": chain.Add([new(Op.Lda, A: x), new(Op.MacG, A: v1, B: M(d.M1)), new(Op.Suba, y, v2)]); break;
                    case "lowshelf": chain.Add([new(Op.Lda, A: x), new(Op.MacG, A: v1, B: M(d.M1)), new(Op.MacG, y, v2, M(d.M2))]); break;
                    case "highshelf": chain.Add([new(Op.MulG, A: x, B: M(d.M0)), new(Op.MacG, A: v1, B: M(d.M1)), new(Op.MacG, y, v2, M(d.M2))]); break;
                    default: chain.Add([new(Op.Lda, A: x), new(Op.MacG, y, v1, M(d.M1))]); break;
                }
                x = y;
            }
            double gain = c.Mute ? 0 : Math.Pow(10, c.GainDb / 20) * (c.Invert ? -1 : 1);
            chain.Add([new(Op.MulG, Tile.OutputBase + n, x, M(gain))]);
            chains.Add(chain);
        }
        var program = Tile.Schedule(chains);
        if (program.Count > Tile.ProgramWords) throw new ProjectException($"a tile program needs {program.Count} words; {Tile.ProgramWords} are available");
        return new Image.TileImage
        {
            Program = program.Select(i => i.Encode()).ToArray(),
            Coefs = coefs.ToArray(),
            Listen = Enumerable.Range(0, Tile.Ports).Select(i => i < listen.Count ? 512UL | (uint)listen[i] : 0).ToArray(),
            Data = new ulong[next],                          // states start at zero
            Cycles = program.Count + 4
        };
    }
}
