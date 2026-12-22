namespace TileDsp;

public static class SelfTest
{
    static int failures;

    static void Check(string name, bool ok, string detail = "")
    {
        if (!ok) Interlocked.Increment(ref failures);
        Console.WriteLine($"{(ok ? "ok  " : "FAIL")} {name} {detail}");
    }

    static Project OneFilter(string filter) => Project.Parse($$"""{"channels":[{"input":1,"output":1,"filters":[{{filter}}]}]}""");

    /// <summary>Gain in dB at some frequencies, from the impulse response of the bit-exact simulator.</summary>
    static double[] Response(Project p, params double[] f)
    {
        var sim = new Simulator(Compiler.Compile(p, 1));
        const int length = 24000;
        var h = new double[length];
        for (int n = 0; n < length; n++) h[n] = Fixed.ToDouble(sim.Step([n == 0 ? Fixed.Audio(1) : 0, 0, 0, 0, 0, 0, 0, 0])[0]);
        return f.Select(x =>
        {
            double re = 0, im = 0, w = 2 * Math.PI * x / p.SampleRate;
            for (int n = 0; n < length; n++) { re += h[n] * Math.Cos(w * n); im -= h[n] * Math.Sin(w * n); }
            return 10 * Math.Log10(re * re + im * im);
        }).ToArray();
    }

    static void Expect(string name, string filter, params (double f, double db)[] points)
    {
        var got = Response(OneFilter(filter), points.Select(p => p.f).ToArray());
        Check(name, points.Zip(got).All(x => Math.Abs(x.First.db - x.Second) < 0.02), string.Join(", ", points.Zip(got).Select(x => $"{x.First.f} Hz {x.Second:0.000} dB")));
    }

    static bool Rejects(string json) { try { Project.Parse(json); return false; } catch (ProjectException) { return true; } }

    const string TestDesign = """
        {"channels":[
          {"name":"a","input":1,"output":1,"filters":[{"type":"highpass","f":25},{"type":"peak","f":63,"q":3,"gain_db":%G%},{"type":"lowpass","f":%F%,"slope":"LR4"}]},
          {"name":"b","input":1,"output":2,"gain_db":-2.5,"filters":[{"type":"highpass","f":%F%,"slope":"LR4"},{"type":"highshelf","f":9000,"gain_db":1.5}]},
          {"name":"c","input":2,"output":8,"invert":true,"filters":[{"type":"lowshelf","f":300,"gain_db":-7},{"type":"notch","f":1000,"q":5},{"type":"allpass","f":500}]},
          {"name":"d","input":8,"output":4,"gain_db":40}
        ]}
        """;
    static Project Design(double gain, double f) => Project.Parse(TestDesign.Replace("%G%", gain.ToString()).Replace("%F%", f.ToString()));

    public static int Run(string? testbench)
    {
        Check("CRC-32", Crc32.Compute("123456789"u8) == 0xCBF43926);
        Check("saturation", Fixed.Saturate((Int128)1 << 40) == (1L << 35) - 1 && Fixed.Saturate(-((Int128)1 << 40)) == -(1L << 35));
        Check("word round trip", Fixed.Signed(Fixed.Word(-12345)) == -12345);
        double r = Math.Sqrt(0.5);
        Expect("lowpass", $$"""{"type":"lowpass","f":1000,"q":{{r}}}""", (20, 0), (1000, -3.0103));
        Expect("highpass", $$"""{"type":"highpass","f":1000,"q":{{r}}}""", (1000, -3.0103), (20000, 0));
        Expect("peak", """{"type":"peak","f":100,"q":4,"gain_db":-9}""", (100, -9), (20000, 0));
        Expect("low shelf", """{"type":"lowshelf","f":1000,"gain_db":6}""", (10, 6), (1000, 3), (20000, 0));
        Expect("high shelf", """{"type":"highshelf","f":1000,"gain_db":-6}""", (10, 0), (1000, -3), (23000, -6));
        Expect("allpass", """{"type":"allpass","f":500}""", (50, 0), (500, 0), (5000, 0));
        Expect("LR4 crossover point", """{"type":"lowpass","f":2200,"slope":"LR4"}""", (2200, -6.0206));
        Expect("LR8 crossover point", """{"type":"highpass","f":2200,"slope":"LR8"}""", (2200, -6.0206));

        // The two halves of an LR4 crossover must add up to a flat response, which also proves their latency matches
        var xo = Project.Parse("""{"channels":[{"input":1,"output":1,"filters":[{"type":"lowpass","f":2200,"slope":"LR4"}]},{"input":1,"output":2,"filters":[{"type":"highpass","f":2200,"slope":"LR4"}]}]}""");
        var xs = new Simulator(Compiler.Compile(xo, 2)); double re = 0, im = 0;
        for (int n = 0; n < 8000; n++)
        {
            var y = xs.Step([n == 0 ? Fixed.Audio(1) : 0, 0, 0, 0, 0, 0, 0, 0]); double v = Fixed.ToDouble(y[0]) + Fixed.ToDouble(y[1]);
            re += v * Math.Cos(2 * Math.PI * 2200 / 48000 * n); im -= v * Math.Sin(2 * Math.PI * 2200 / 48000 * n);
        }
        double sum = 10 * Math.Log10(re * re + im * im);
        Check("LR4 halves on two tiles sum flat", Math.Abs(sum) < 0.02, $"{sum:0.0000} dB at crossover");

        Check("rejects a misspelt setting", Rejects("""{"channels":[{"input":1,"output":1,"gian_db":3}]}"""));
        Check("rejects a shared output", Rejects("""{"channels":[{"input":1,"output":1},{"input":2,"output":1}]}"""));
        Check("rejects a bad frequency", Rejects("""{"channels":[{"input":1,"output":1,"filters":[{"type":"peak","f":30000}]}]}"""));
        if (testbench != null) Hdl(testbench); else Console.WriteLine("     HDL tests skipped: no testbench given");
        Console.WriteLine(failures == 0 ? "all passed" : $"{failures} FAILED");
        return failures == 0 ? 0 : 1;
    }

    /// <summary>Tests the real HDL. Each part has its own simulated board, so they run side by side.</summary>
    static void Hdl(string testbench)
    {
        Parallel.Invoke(() => LoadAndPlay(testbench), () => TuneAndPlay(testbench), () => MetersAndErrors(testbench));
    }

    static readonly Lazy<(Image a, Image b)> Images = new(() => (Compiler.Compile(Design(-4.5, 2200), 2, 1024), Compiler.Compile(Design(+3, 1800), 2, 1024)));

    static void LoadAndPlay(string testbench)
    {
        using var link = new HdlTransport(testbench);
        var d = new Device(link);
        var id = d.Identify();
        Check("board identifies", id is { Protocol: 1, Tiles: 2, FrameCycles: 1024, Channels: 8 }, id.ToString());
        d.Load(Images.Value.a);
        Compare(link, "audio after load matches the simulator bit for bit", Images.Value.a);
        Check("no overruns", d.Status().Overrun == 0);
    }

    static void TuneAndPlay(string testbench)
    {
        using var link = new HdlTransport(testbench);
        var d = new Device(link);
        var (a, b) = Images.Value;
        Check("same structure has the same tag", a.Tag == b.Tag && !a.Tiles[0].Coefs.SequenceEqual(b.Tiles[0].Coefs));
        d.Load(a);
        d.Tune(b);
        Check("tuned without stopping", d.Status() is { Running: true, Bank: 1, Overrun: 0 });
        Compare(link, "audio after tuning matches the simulator bit for bit", b);
        d.Tune(a);
        Check("tuned back again", d.Status() is { Running: true, Bank: 0 });
    }

    static void MetersAndErrors(string testbench)
    {
        using var link = new HdlTransport(testbench) { CorruptNext = true };
        var d = new Device(link);
        d.Load(Compiler.Compile(OneFilter("""{"type":"peak","f":100,"gain_db":3}"""), 2, 1024));
        Check("recovers from a damaged message", d.Status() is { ChecksumErrors: 1, Running: true });
        d.Meters(0, 200);
        var loud = Enumerable.Range(0, 6).Select(_ => new long[8]).ToList();
        loud[2][0] = Fixed.Audio(-0.5);
        link.Audio(loud);
        double peak = d.Meters(0, 1)[0];
        Check("input meter", Math.Abs(peak + 6.0206) < 0.001, $"{peak:0.000} dBFS");
        Check("meter clears when read", d.Meters(0, 1)[0] < -150);
        Check("refuses to tune a different design", Refuses(() => d.Tune(Images.Value.a)));
        Check("refuses to overwrite a running program", Refuses(() => d.Write(Space.Program, 0, 0, [0])));
        static bool Refuses(Action a) { try { a(); return false; } catch (DeviceException) { return true; } }
    }

    static void Compare(HdlTransport link, string name, Image image)
    {
        const int count = 300;
        var random = new Random(3);
        var input = Enumerable.Range(0, count).Select(_ => Enumerable.Range(0, 8).Select(_ => Fixed.Audio(random.NextDouble() - 0.5)).ToArray()).ToList();
        var got = link.Audio(input);
        var sim = new Simulator(image);
        var want = input.Select(x => sim.Step(x)).ToList();
        int bad = Enumerable.Range(0, count).Sum(n => Enumerable.Range(0, 8).Count(c => got[n][c] != want[n][c]));
        bool audible = new[] { 0, 1, 3, 7 }.All(c => got.Any(g => Math.Abs(g[c]) > Fixed.Audio(0.01)));
        Check(name, bad == 0 && audible, $"{count * 8} values, {bad} differ");
    }
}
