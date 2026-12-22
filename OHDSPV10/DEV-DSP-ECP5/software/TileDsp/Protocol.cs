using System.Buffers.Binary;

namespace TileDsp;

public static class Crc32
{
    static readonly uint[] Table = Enumerable.Range(0, 256).Select(i =>
    {
        uint c = (uint)i;
        for (int k = 0; k < 8; k++) c = (c & 1) != 0 ? c >> 1 ^ 0xEDB88320 : c >> 1;
        return c;
    }).ToArray();

    public static uint Compute(ReadOnlySpan<byte> data)
    {
        uint c = uint.MaxValue;
        foreach (byte b in data) c = c >> 8 ^ Table[(c ^ b) & 255];
        return ~c;
    }
}

public enum Message : byte { Identify = 0x01, Status = 0x02, Write = 0x10, Run = 0x20, Bank = 0x21, Tag = 0x22, Meters = 0x30 }
public enum Space : byte { Program, Data, Coefs, Listen, Schedule }

/// <summary>Frame layout: "OD", version, type, sequence (2), length (2), payload, CRC-32 of version..payload.</summary>
public static class Frame
{
    public const byte Version = 1;
    public const int Overhead = 12, MaxPayload = 1024;

    public static byte[] Build(Message type, ushort sequence, ReadOnlySpan<byte> payload)
    {
        var f = new byte[payload.Length + Overhead];
        f[0] = (byte)'O'; f[1] = (byte)'D'; f[2] = Version; f[3] = (byte)type;
        BinaryPrimitives.WriteUInt16LittleEndian(f.AsSpan(4), sequence);
        BinaryPrimitives.WriteUInt16LittleEndian(f.AsSpan(6), (ushort)payload.Length);
        payload.CopyTo(f.AsSpan(8));
        BinaryPrimitives.WriteUInt32LittleEndian(f.AsSpan(8 + payload.Length), Crc32.Compute(f.AsSpan(2, 6 + payload.Length)));
        return f;
    }

    /// <summary>Looks for the wanted reply. Returns its payload, or null if it has not (fully) arrived.</summary>
    public static byte[]? Find(ReadOnlySpan<byte> data, Message type, ushort sequence)
    {
        for (int i = 0; i + Overhead <= data.Length; i++)
        {
            var f = data[i..];
            if (f[0] != 'O' || f[1] != 'D' || f[2] != Version || f[3] != ((byte)type | 0x80)) continue;
            int n = BinaryPrimitives.ReadUInt16LittleEndian(f[6..]);
            if (n is 0 or > MaxPayload || f.Length < n + Overhead) continue;
            if (BinaryPrimitives.ReadUInt16LittleEndian(f[4..]) != sequence) continue;
            if (BinaryPrimitives.ReadUInt32LittleEndian(f[(8 + n)..]) == Crc32.Compute(f.Slice(2, 6 + n))) return f.Slice(8, n).ToArray();
        }
        return null;
    }
}
