# Tile DSP – PC interface specification

Status: version 1, 2026-12-22. Implemented in `hdl/control.sv` and `software/TileDsp`. Tested in simulation only; no hardware has run it yet.

## 1. How it fits together

```
 tiledsp (C#) ──frames over a serial link──► control.sv ──► tile memories, bus schedule, meters
```

The FPGA understands the protocol by itself. This gives two ways to connect:

| Setup | Link |
|---|---|
| Development board | PC ─ USB serial chip on the board ─ FPGA. No other firmware needed |
| OHDSP board | PC ─ USB ─ STM32G0B1 ─ UART ─ FPGA. The STM32 passes these frames on unchanged, and will answer its own messages (types 0x40–0x7F, reserved) |

The same FPGA port can be driven by the Streamer or any other host with a UART.

**Physical layer:** 3.3 V UART, 8 data bits, no parity, 1 stop bit, no flow control. Default 2,000,000 baud, set when the FPGA is built.

## 2. Rules

- The host sends one request and waits for its reply. The FPGA ignores bytes that arrive while it is replying.
- If no reply arrives in 250 ms, send the same frame again. After 4 attempts, report an error.
- Requests can be repeated safely. The one exception is reading meters, where a repeat may lose a peak.
- A frame with a bad checksum or version gets **no reply**. It is counted if the checksum is wrong.
- A gap of more than about 43 ms inside a frame abandons it.

## 3. Frame

All numbers are little-endian.

| Offset | Size | Field |
|---|---|---|
| 0 | 2 | `4F 44` ("OD") |
| 2 | 1 | Protocol version, 1 |
| 3 | 1 | Type. Replies use the request type + 0x80 |
| 4 | 2 | Sequence number, copied into the reply |
| 6 | 2 | Payload length, 0–1024 |
| 8 | n | Payload |
| 8 + n | 4 | CRC-32 (as used by zip and Ethernet) of everything from offset 2 to the end of the payload |

The first byte of every reply payload is a status:

| Status | Meaning |
|---|---|
| 0 | OK |
| 1 | Unknown message type |
| 2 | Wrong payload length |
| 3 | Value out of range |
| 4 | Not allowed while running |

## 4. Messages

| Type | Name | Request payload | Reply payload, after the status |
|---|---|---|---|
| 0x01 | Identify | – | `TDSP`, protocol version, tile count, log2(cycles per sample), audio channels |
| 0x02 | Status | – | flags (bit 0 running, bit 1 coefficient bank); samples run u32; overrun tiles u32; checksum errors u16; tag u32 |
| 0x10 | Write | tile u8, space u8, address u16, then 1–204 words | – |
| 0x20 | Run | 0 = stop, 1 = run | – |
| 0x21 | Bank | coefficient bank, 0 or 1. Takes effect at the next sample, on all tiles together | – |
| 0x22 | Tag | u32 chosen by the host, to identify the loaded design | – |
| 0x30 | Meters | first bus slot u16, count u16 (1–200) | one word per slot: peak since the last read. Reading clears it |

**Words** are 36 bits, sent as 5 bytes, low byte first. The top 4 bits of the fifth byte are ignored.

| Space | Contents | Addresses | Writable while running |
|---|---|---|---|
| 0 | Program | 0–1023 | no |
| 1 | Data memory | 0–1023 | no |
| 2 | Coefficients: bank 0 at 0–1023, bank 1 at 1024–2047 | 0–2047 | only the bank not in use |
| 3 | Bus listen list, in slot order: `0x200 + slot`, or 0 for unused | 0–31 | no |
| 4 | Bus schedule (tile is ignored): `0x400 + source × 32 + source address`, or 0 | 0–511 | no |

Bus source 0–30 is a tile and 31 is the audio input block. Slots 504–511 drive audio outputs 1–8.

The FPGA checks only the first address of a write. The host must not run past the end of a memory.

## 5. Sequences

**Load a design:** Identify → Run 0 → Tag 0 → Bank 0 → write program, data, listen list and both coefficient banks for each tile → write the schedule → Tag → Run 1.

Setting the tag to 0 first means that an interrupted load can never be mistaken for a complete one. Audio stops during a load.

**Tune while playing:** Status (check the tag) → write all coefficients to the spare bank → Bank → wait until Status shows the new bank → write the same values to the other bank.

All tiles change on the same sample. Filter states are kept, so there is no gap, but a large change can still cause a click because values are not ramped yet.

**Tag:** the C# tool uses a checksum of everything except coefficient values. Equal tags mean two designs differ only in settings, so one can be tuned into the other.

## 6. Command-line tool

```
tiledsp ports
tiledsp check  project.json
tiledsp info   COM5
tiledsp load   COM5 project.json
tiledsp tune   COM5 project.json
tiledsp meters COM5
tiledsp stop   COM5
```

Project files are JSON with comments allowed; see `software/examples/two-way-stereo.json`. JSON replaces the TOML in the first draft because .NET reads it without an extra library. Unknown settings are errors, so spelling mistakes are caught.

Filter types: `peak`, `lowpass`, `highpass`, `lowshelf`, `highshelf`, `notch`, `allpass`. Low-pass and high-pass also accept `"slope": "LR2"`, `"LR4"` or `"LR8"`.

## 7. Limits of version 1

- Each channel runs one input to one output inside one tile. Mixing inputs, delays, FIR and dynamics are not supported by the compiler yet.
- Programs are written out in full, without `REP` loops, so program memory limits a tile to roughly 85–110 filters.
- There is no memory read-back. Checksums and replies protect the transfer.
- Projects are not stored in flash, so the board must be loaded after each power-up.
- There is no protection against another host changing the design at the same time.
- Serial port access is Windows-only.
