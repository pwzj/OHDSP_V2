namespace TileDsp;

/// <summary>Trapezoidal state-variable filter coefficients: g = tan(pi f / fs), k = damping, m0..m2 = output mix.</summary>
public readonly record struct Svf(double A1, double A2, double A3, double M0, double M1, double M2)
{
    static Svf Make(double g, double k, double m0, double m1, double m2)
    {
        double a1 = 1 / (1 + g * (g + k));
        return new Svf(a1, g * a1, g * g * a1, m0, m1, m2);
    }

    public static Svf Design(string type, double f, double q, double gainDb, double fs)
    {
        double g = Math.Tan(Math.PI * f / fs), k = 1 / q, a = Math.Pow(10, gainDb / 40);
        return type switch
        {
            "lowpass" => Make(g, k, 0, 0, 1),
            "highpass" => Make(g, k, 1, -k, -1),
            "notch" => Make(g, k, 1, -k, 0),
            "allpass" => Make(g, k, 1, -2 * k, 0),
            "peak" => Make(g, k / a, 1, k / a * (a * a - 1), 0),
            "lowshelf" => Make(g / Math.Sqrt(a), k, 1, k * (a - 1), a * a - 1),
            "highshelf" => Make(g * Math.Sqrt(a), k, a * a, k * (1 - a) * a, 1 - a * a),
            _ => throw new ProjectException($"unknown filter type \"{type}\"")
        };
    }
}
