namespace TileDsp;

/// <summary>36-bit fixed-point arithmetic, identical to hdl/tile.sv. Values are kept in a long.</summary>
public static class Fixed
{
    public const int AudioFraction = 28, CoefFraction = 34;
    const long Max = (1L << 35) - 1, Min = -(1L << 35);
    public const ulong Mask = (1UL << 36) - 1;

    public static long Saturate(Int128 v) => v > Max ? Max : v < Min ? Min : (long)v;

    /// <summary>Round an accumulator (62 fraction bits) to an audio word (28 fraction bits).</summary>
    public static long RoundAccumulator(Int128 acc) => Saturate((acc + (1L << 33)) >> 34);

    public static long FromDouble(double v, int fraction) =>
        Saturate((Int128)Math.Round(v * Math.Pow(2, fraction), MidpointRounding.ToEven));

    public static long Audio(double v) => FromDouble(v, AudioFraction);
    public static double ToDouble(long audio) => audio / (double)(1L << AudioFraction);
    public static ulong Word(long v) => (ulong)v & Mask;
    public static long Signed(ulong w) => (long)(w << 28) >> 28;
}
