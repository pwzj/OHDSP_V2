using System.Buffers.Binary;

namespace TileDsp;

public sealed class DeviceException(string message) : Exception(message);
public sealed record Identity(int Protocol, int Tiles, int FrameCycles, int Channels);
public sealed record DeviceStatus(bool Running, int Bank, uint Frames, uint Overrun, int ChecksumErrors, uint Tag);

/// <summary>Talks to one board. Not thread-safe: the protocol has one request in flight at a time.</summary>
public sealed class Device(ITransport link)
{
    const int WordsPerFrame = 200;
    ushort sequence;
    public int TimeoutMs = 250, Attempts = 4;

    byte[] Request(Message type, params ReadOnlySpan<byte> payload)
    {
        // Every message can safely be repeated, except that a repeated meter read may lose a peak
        ushort seq = ++sequence;
        var frame = Frame.Build(type, seq, payload);
        for (int attempt = 0; attempt < Attempts; attempt++)
        {
            link.Flush();
            link.Send(frame);
            var got = new List<byte>();
            var clock = System.Diagnostics.Stopwatch.StartNew();
            while (clock.ElapsedMilliseconds < TimeoutMs)
            {
                var more = link.Receive(TimeoutMs);
                if (more.Length == 0) break;
                got.AddRange(more);
                if (Frame.Find(got.ToArray(), type, seq) is not { } reply) continue;
                if (reply[0] == 0) return reply[1..];
                throw new DeviceException($"{type}: " + reply[0] switch
                {
                    1 => "message not supported by this firmware", 2 => "wrong length", 3 => "value out of range",
                    4 => "not allowed while running", var code => $"error {code}"
                });
            }
        }
        throw new DeviceException($"{type}: no reply from the board after {Attempts} attempts");
    }

    public Identity Identify()
    {
        var r = Request(Message.Identify);
        if (r.Length < 8 || !r.AsSpan(0, 4).SequenceEqual("TDSP"u8)) throw new DeviceException("this is not a Tile DSP");
        return new Identity(r[4], r[5], 1 << r[6], r[7]);
    }

    public DeviceStatus Status()
    {
        var r = Request(Message.Status).AsSpan();
        return new DeviceStatus((r[0] & 1) != 0, r[0] >> 1 & 1, BinaryPrimitives.ReadUInt32LittleEndian(r[1..]),
            BinaryPrimitives.ReadUInt32LittleEndian(r[5..]), BinaryPrimitives.ReadUInt16LittleEndian(r[9..]), BinaryPrimitives.ReadUInt32LittleEndian(r[11..]));
    }

    public void Run(bool on) => Request(Message.Run, (byte)(on ? 1 : 0));
    public void SetBank(int bank) => Request(Message.Bank, (byte)bank);
    public void SetTag(uint tag) { var b = new byte[4]; BinaryPrimitives.WriteUInt32LittleEndian(b, tag); Request(Message.Tag, b); }

    public void Write(Space space, int tile, int address, ReadOnlySpan<ulong> words)
    {
        while (words.Length > 0)
        {
            var part = words[..Math.Min(words.Length, WordsPerFrame)];
            var b = new byte[4 + part.Length * 5];
            b[0] = (byte)tile; b[1] = (byte)space;
            BinaryPrimitives.WriteUInt16LittleEndian(b.AsSpan(2), (ushort)address);
            for (int i = 0; i < part.Length; i++)
                for (int k = 0; k < 5; k++) b[4 + i * 5 + k] = (byte)(part[i] >> 8 * k);
            Request(Message.Write, b);
            address += part.Length; words = words[part.Length..];
        }
    }

    /// <summary>Stops audio, loads a complete design and starts it.</summary>
    public void Load(Image image)
    {
        if (image.Tiles.Count > Identify().Tiles) throw new DeviceException("the design needs more tiles than this board has");
        Run(false);
        SetTag(0);                                            // a failed load must not look like a good one
        SetBank(0);
        for (int t = 0; t < image.Tiles.Count; t++)
        {
            var i = image.Tiles[t];
            Write(Space.Program, t, 0, i.Program);
            Write(Space.Data, t, 0, i.Data);
            Write(Space.Listen, t, 0, i.Listen);
            Write(Space.Coefs, t, 0, i.Coefs);
            Write(Space.Coefs, t, Tile.CoefWords, i.Coefs);
        }
        Write(Space.Schedule, 0, 0, image.Schedule);
        SetTag(image.Tag);
        Run(true);
    }

    /// <summary>Changes filter and gain values without stopping the audio. All tiles change on the same sample.</summary>
    public void Tune(Image image)
    {
        var s = Status();
        if (!s.Running || s.Tag != image.Tag) throw new DeviceException("the board is running a different design; load this one first");
        int spare = 1 - s.Bank;
        WriteBank(spare);
        SetBank(spare);
        for (int i = 0; Status().Bank != spare; i++) if (i > 20) throw new DeviceException("the board did not switch coefficient banks");
        WriteBank(1 - spare);                                 // keep both banks the same

        void WriteBank(int bank)
        {
            for (int t = 0; t < image.Tiles.Count; t++) Write(Space.Coefs, t, bank * Tile.CoefWords, image.Tiles[t].Coefs);
        }
    }

    /// <summary>Peak level of each bus slot since it was last read, in dBFS.</summary>
    public double[] Meters(int first, int count)
    {
        var r = Request(Message.Meters, (byte)first, (byte)(first >> 8), (byte)count, 0);
        return Enumerable.Range(0, count).Select(i =>
        {
            ulong w = 0;
            for (int k = 0; k < 5; k++) w |= (ulong)r[i * 5 + k] << 8 * k;
            return 20 * Math.Log10(Math.Max(Fixed.ToDouble((long)w), 1e-10));
        }).ToArray();
    }
}
