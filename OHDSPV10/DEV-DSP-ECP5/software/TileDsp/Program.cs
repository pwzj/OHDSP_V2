using System.Globalization;
using TileDsp;

const string Help = """
    tiledsp - program and tune a Tile DSP board

      tiledsp ports                          list serial ports
      tiledsp check  <project.json>          compile only, and report what it uses
      tiledsp info   <port>                  identify the board and show its status
      tiledsp load   <port> <project.json>   load a design and start it
      tiledsp tune   <port> <project.json>   change filters and gains while it plays
      tiledsp meters <port> [seconds]        show input and output peaks
      tiledsp stop   <port>                  stop audio
      tiledsp selftest [system.vvp]          test this software, and the HDL if given

      Options: --baud <n> (default 2000000), --tiles <n> for check (default 16)
    """;

var options = new Dictionary<string, string>();
var words = new List<string>();
for (int i = 0; i < args.Length; i++)
    if (args[i].StartsWith("--") && i + 1 < args.Length) options[args[i][2..]] = args[++i]; else words.Add(args[i]);

try
{
    string Arg(int n, string what) => words.Count > n ? words[n] : throw new ProjectException($"missing {what}\n\n{Help}");
    int Option(string name, int standard) => options.TryGetValue(name, out var v)
        ? int.TryParse(v, out int n) && n > 0 ? n : throw new ProjectException($"--{name} needs a number") : standard;
    Device Open(out ITransport link) => new(link = new SerialTransport(Arg(1, "port"), (uint)Option("baud", 2000000)));

    switch (words.FirstOrDefault())
    {
        case "ports":
            if (!OperatingSystem.IsWindows()) throw new PlatformNotSupportedException("the serial port code is Windows-only for now");
            using (var key = Microsoft.Win32.Registry.LocalMachine.OpenSubKey(@"HARDWARE\DEVICEMAP\SERIALCOMM"))
            {
                var names = new List<string>();
                foreach (var n in key?.GetValueNames() ?? []) if (key!.GetValue(n) is string port) names.Add(port);
                Console.WriteLine(names.Count == 0 ? "no serial ports found" : string.Join('\n', names.Order()));
            }
            break;
        case "check":
        {
            var image = Compiler.Compile(Project.Load(Arg(1, "project file")), Option("tiles", 16));
            Report(image, 2048);
            break;
        }
        case "info":
        {
            var d = Open(out var link); using var _ = link;
            var id = d.Identify(); var s = d.Status();
            Console.WriteLine($"Tile DSP: {id.Tiles} tiles, {id.FrameCycles} cycles per sample, {id.Channels} in / {id.Channels} out, protocol {id.Protocol}");
            Console.WriteLine($"{(s.Running ? "running" : "stopped")}, design {s.Tag:x8}, bank {s.Bank}, {s.Frames} samples, {s.ChecksumErrors} link errors");
            if (s.Overrun != 0) Console.WriteLine($"WARNING: programs too long on tiles {string.Join(", ", Enumerable.Range(0, 32).Where(t => (s.Overrun >> t & 1) != 0))}");
            break;
        }
        case "load" or "tune":
        {
            var project = Project.Load(Arg(2, "project file"));
            var d = Open(out var link); using var _ = link;
            var id = d.Identify();
            var image = Compiler.Compile(project, id.Tiles, id.FrameCycles);
            if (words[0] == "load") d.Load(image); else d.Tune(image);
            Report(image, id.FrameCycles);
            Console.WriteLine(words[0] == "load" ? "loaded and running" : "updated");
            break;
        }
        case "meters":
        {
            var d = Open(out var link); using var _ = link;
            int seconds = words.Count > 2 ? int.Parse(words[2]) : 10;
            for (int i = 0; i < seconds * 10; i++)
            {
                var o = d.Meters(504, 8); var n = d.Meters(0, 8);
                Console.Write($"\rbus 0-7 {Row(n)}  out 1-8 {Row(o)}");
                Thread.Sleep(100);
            }
            Console.WriteLine();
            static string Row(double[] v) => string.Join(' ', v.Select(x => x < -99 ? " --" : x.ToString("0").PadLeft(3)));
            break;
        }
        case "stop": { var d = Open(out var link); using var _ = link; d.Run(false); Console.WriteLine("stopped"); break; }
        case "selftest": return SelfTest.Run(words.Count > 1 ? words[1] : null);
        default: Console.WriteLine(Help); return words.Count == 0 ? 0 : 1;
    }
    return 0;
}
catch (Exception e) when (e is ProjectException or DeviceException or IOException or PlatformNotSupportedException)
{
    Console.Error.WriteLine("error: " + e.Message);
    return 1;
}

static void Report(Image image, int cycles)
{
    for (int t = 0; t < image.Tiles.Count; t++)
        if (image.Tiles[t].Coefs.Length > 0)
            Console.WriteLine(string.Create(CultureInfo.InvariantCulture,
                $"tile {t}: {image.Tiles[t].Cycles} of {cycles} cycles, {image.Tiles[t].Coefs.Length} coefficients, {image.Tiles[t].Data.Length} data words"));
}
