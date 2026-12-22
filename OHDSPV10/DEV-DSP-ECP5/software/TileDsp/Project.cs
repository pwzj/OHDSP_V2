using System.Text.Json;
using System.Text.Json.Serialization;

namespace TileDsp;

public sealed class ProjectException(string message) : Exception(message);

/// <summary>A project: a list of channels, each taking one input through gain and filters to one output.</summary>
public sealed class Project
{
    public int Format { get; set; } = 1;
    public string Name { get; set; } = "";
    public double SampleRate { get; set; } = 48000;
    public List<Channel> Channels { get; set; } = [];

    public sealed class Channel
    {
        public string Name { get; set; } = "";
        public int Input { get; set; }                 // 1-8
        public int Output { get; set; }                // 1-8
        public double GainDb { get; set; }
        public bool Invert { get; set; }
        public bool Mute { get; set; }
        public List<Filter> Filters { get; set; } = [];
    }

    public sealed class Filter
    {
        public string Type { get; set; } = "";
        public double F { get; set; }
        public double Q { get; set; } = Math.Sqrt(0.5);
        public double GainDb { get; set; }
        public string? Slope { get; set; }             // crossovers only: LR2, LR4, LR8
    }

    static readonly JsonSerializerOptions Options = new()
    {
        PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower,
        ReadCommentHandling = JsonCommentHandling.Skip,
        AllowTrailingCommas = true,
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow
    };

    public static Project Load(string path) => Parse(File.ReadAllText(path));

    public static Project Parse(string json)
    {
        Project p;
        try { p = JsonSerializer.Deserialize<Project>(json, Options) ?? throw new ProjectException("empty project"); }
        catch (JsonException e) { throw new ProjectException($"line {e.LineNumber + 1}: {e.Message}"); }
        p.Validate();
        return p;
    }

    void Validate()
    {
        void Check(bool ok, string message) { if (!ok) throw new ProjectException(message); }
        Check(Format == 1, $"project format {Format} is not supported");
        Check(SampleRate is 44100 or 48000, "sample_rate must be 44100 or 48000 in this version");
        Check(Channels.Count > 0, "the project has no channels");
        foreach (var c in Channels)
        {
            string n = $"channel \"{c.Name}\"";
            Check(c.Input is >= 1 and <= 8, $"{n}: input must be 1-8");
            Check(c.Output is >= 1 and <= 8, $"{n}: output must be 1-8");
            Check(c.GainDb is >= -200 and <= 40, $"{n}: gain_db must be -200 to 40");
            foreach (var f in c.Filters)
            {
                Check(f.F >= 1 && f.F <= SampleRate * 0.49, $"{n}: filter frequency {f.F} is out of range");
                Check(f.Q is >= 0.1 and <= 100, $"{n}: q must be 0.1 to 100");
                Check(f.GainDb is >= -30 and <= 30, $"{n}: filter gain_db must be -30 to 30");
            }
        }
        var twice = Channels.GroupBy(c => c.Output).FirstOrDefault(g => g.Count() > 1);
        Check(twice == null, $"output {twice?.Key} is used by more than one channel");
    }

    /// <summary>Expands crossover slopes into second-order sections.</summary>
    public static IEnumerable<Filter> Sections(Filter f)
    {
        if (f.Slope == null) return [f];
        if (f.Type is not ("lowpass" or "highpass")) throw new ProjectException("slope only applies to lowpass and highpass");
        double[] qs = f.Slope.ToUpperInvariant() switch
        {
            "LR2" => [0.5],
            "LR4" => [Math.Sqrt(0.5), Math.Sqrt(0.5)],
            "LR8" => [0.541196100146197, 1.306562964876377, 0.541196100146197, 1.306562964876377],
            _ => throw new ProjectException($"unknown slope \"{f.Slope}\" (use LR2, LR4 or LR8)")
        };
        return qs.Select(q => new Filter { Type = f.Type, F = f.F, Q = q });
    }
}
