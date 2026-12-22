using System.ComponentModel;
using System.Diagnostics;
using System.Globalization;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;

namespace TileDsp;

public interface ITransport : IDisposable
{
    void Send(byte[] data);
    /// <summary>Returns whatever arrives within the time given; empty on timeout.</summary>
    byte[] Receive(int timeoutMs);
    void Flush();
}

/// <summary>Windows serial port, using the Win32 API directly so that no extra package is needed.</summary>
public sealed class SerialTransport : ITransport
{
    readonly SafeFileHandle handle;

    public SerialTransport(string port, uint baud)
    {
        if (!OperatingSystem.IsWindows()) throw new PlatformNotSupportedException("the serial port code is Windows-only for now");
        handle = CreateFile(@"\\.\" + port, 0xC0000000, 0, 0, 3, 0, 0);
        if (handle.IsInvalid) throw new IOException($"cannot open {port}: {new Win32Exception().Message}");
        var dcb = new Dcb { Length = (uint)Marshal.SizeOf<Dcb>() };
        if (!GetCommState(handle, ref dcb)) throw new Win32Exception();
        dcb.BaudRate = baud; dcb.Flags = 1; dcb.ByteSize = 8; dcb.Parity = 0; dcb.StopBits = 0;   // 8N1, no flow control
        if (!SetCommState(handle, ref dcb)) throw new IOException($"{port} does not accept {baud} baud: {new Win32Exception().Message}");
        // Reads return at once with what is there, or wait up to 10 ms for the first byte
        var t = new Timeouts { ReadInterval = uint.MaxValue, ReadMultiplier = uint.MaxValue, ReadConstant = 10, WriteConstant = 2000 };
        if (!SetCommTimeouts(handle, ref t)) throw new Win32Exception();
    }

    public void Send(byte[] data)
    {
        if (!WriteFile(handle, data, (uint)data.Length, out uint n, 0) || n != data.Length) throw new IOException("serial write failed");
    }

    public byte[] Receive(int timeoutMs)
    {
        var buffer = new byte[4096];
        var clock = Stopwatch.StartNew();
        do
        {
            if (!ReadFile(handle, buffer, (uint)buffer.Length, out uint n, 0)) throw new IOException("serial read failed");
            if (n > 0) return buffer[..(int)n];
        } while (clock.ElapsedMilliseconds < timeoutMs);
        return [];
    }

    public void Flush() => PurgeComm(handle, 0xF);
    public void Dispose() => handle.Dispose();

    [StructLayout(LayoutKind.Sequential)]
    struct Dcb
    {
        public uint Length, BaudRate, Flags; public ushort Reserved, XonLim, XoffLim;
        public byte ByteSize, Parity, StopBits, XonChar, XoffChar, ErrorChar, EofChar, EvtChar; public ushort Reserved1;
    }
    [StructLayout(LayoutKind.Sequential)]
    struct Timeouts { public uint ReadInterval, ReadMultiplier, ReadConstant, WriteMultiplier, WriteConstant; }

    [DllImport("kernel32", SetLastError = true, CharSet = CharSet.Unicode, EntryPoint = "CreateFileW")]
    static extern SafeFileHandle CreateFile(string name, uint access, uint share, nint security, uint creation, uint flags, nint template);
    [DllImport("kernel32", SetLastError = true)] static extern bool GetCommState(SafeFileHandle h, ref Dcb dcb);
    [DllImport("kernel32", SetLastError = true)] static extern bool SetCommState(SafeFileHandle h, ref Dcb dcb);
    [DllImport("kernel32", SetLastError = true)] static extern bool SetCommTimeouts(SafeFileHandle h, ref Timeouts t);
    [DllImport("kernel32", SetLastError = true)] static extern bool PurgeComm(SafeFileHandle h, uint flags);
    [DllImport("kernel32", SetLastError = true)] static extern bool ReadFile(SafeFileHandle h, byte[] b, uint n, out uint read, nint overlapped);
    [DllImport("kernel32", SetLastError = true)] static extern bool WriteFile(SafeFileHandle h, byte[] b, uint n, out uint written, nint overlapped);
}

/// <summary>Drives sim/system_tb.sv: the real HDL running in Icarus Verilog, seen as if it were a board.</summary>
public sealed class HdlTransport : ITransport
{
    readonly Process vvp;
    byte[] reply = [];
    /// <summary>Set to damage the next frame, to test error recovery.</summary>
    public bool CorruptNext;

    public HdlTransport(string compiledTestbench)
    {
        vvp = Process.Start(new ProcessStartInfo("vvp", ["-n", compiledTestbench]) { RedirectStandardInput = true, RedirectStandardOutput = true })
              ?? throw new IOException("cannot start vvp");
        if (vvp.StandardOutput.ReadLine()?.Trim() != "ready") throw new IOException("the HDL simulation did not start");
    }

    string Line() => vvp.StandardOutput.ReadLine() ?? throw new IOException("the HDL simulation stopped");

    public void Send(byte[] data)
    {
        if (CorruptNext) { data = (byte[])data.Clone(); data[^1] ^= 1; CorruptNext = false; }
        vvp.StandardInput.WriteLine($"1 {data.Length:x} " + string.Join(' ', data.Select(b => b.ToString("x2"))));
        vvp.StandardInput.Flush();
        reply = Line().Split(' ', StringSplitOptions.RemoveEmptyEntries).Skip(2).Select(h => Convert.ToByte(h, 16)).ToArray();
    }

    public byte[] Receive(int timeoutMs) { var r = reply; reply = []; return r; }
    public void Flush() => reply = [];

    /// <summary>Runs audio frames; each row is 8 samples.</summary>
    public List<long[]> Audio(IReadOnlyList<long[]> frames)
    {
        // Written on another thread, because both pipes can fill up
        var writer = Task.Run(() =>
        {
            vvp.StandardInput.WriteLine($"2 {frames.Count:x}");
            foreach (var f in frames) vvp.StandardInput.WriteLine(string.Join(' ', f.Select(v => Fixed.Word(v).ToString("x9"))));
            vvp.StandardInput.Flush();
        });
        var result = frames.Select(_ => Line().Split(' ', StringSplitOptions.RemoveEmptyEntries).Skip(1)
            .Select(h => ulong.TryParse(h, NumberStyles.HexNumber, null, out var w) ? Fixed.Signed(w) : long.MinValue).ToArray()).ToList();
        writer.Wait();
        return result;
    }

    public void Dispose() { try { vvp.StandardInput.WriteLine("0"); vvp.StandardInput.Close(); vvp.WaitForExit(2000); } catch (IOException) { } vvp.Dispose(); }
}
