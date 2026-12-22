# Tile DSP on a ULX3S

A first test on real hardware, using a ready-made board. The design is simulated and routed, but **nobody has run it on a board yet**.

## What you need

- A Radiona ULX3S with the **85F** (16 tiles) or **45F** (12 tiles) FPGA, board version 2.x or 3.0.x. Pins on later versions have not been checked. The 12F and 25F are too small for these builds.
- The [OSS CAD Suite](https://github.com/YosysHQ/oss-cad-suite-build) and the .NET 10 SDK.
- Headphones or powered speakers with a 3.5 mm plug for the first listen.
- Optional: I2S converters, for proper audio in and out.

## 1. Build the FPGA image

From `OHDSPV10/DEV-DSP-ECP5`, with the OSS CAD Suite's `bin` and `lib` folders on the PATH:

```powershell
python build.py --device 85 --tiles 16
```

Use `--device 45 --tiles 12` for a 45F. It tries several placements and takes 10 to 30 minutes. The image ends up in `build/ulx3s-85f-16t/`.

## 2. Load it

Plug in the board's **US1** USB port. Windows should install the FTDI driver, and a COM port appears in Device Manager.

```powershell
fujprog build/ulx3s-85f-16t/ulx3s-85f-16t.bit
```

This lasts until power off. To keep it, add `-j flash`. That replaces whatever starts on the board now.

- `fujprog` needs `ftd2xx.dll`, which comes with the FTDI driver. If it does not start or complains about the file, install the driver from FTDI's website.
- **Do not change the driver with Zadig.** `fujprog` and the COM port both need the FTDI driver.

LED 0 should now blink slowly, about once every 0.7 s.

## 3. First sound

**Turn the volume right down first.** The jack can be loud and is meant for a quick listen, not for quality.

1. Set switch 1 on. This feeds white noise to inputs 1 and 2.
2. Load the test design, using your own COM port number:

```powershell
dotnet run --project software/TileDsp -- info COM5
```
```powershell
dotnet run --project software/TileDsp -- load COM5 software/examples/ulx3s-first-test.json
```

3. The left ear should sound duller than the right, because it has a 1 kHz low-pass.
4. Change `"f": 1000` to `300` in the file and save it, then change the filter while it plays:

```powershell
dotnet run --project software/TileDsp -- tune COM5 software/examples/ulx3s-first-test.json
```

## Lights

| LED | Meaning |
|---|---|
| 0 | Blinks: the clock is running |
| 1 | DSP running |
| 2 | Fault: a program is too long for one sample |
| 3 | Data from the PC |
| 4–7 | Signal on outputs 1–4 |

## Connecting I2S converters

The FPGA supplies all the clocks. Converters must be 3.3 V, I2S format, clock **slaves**. Header pins are labelled GP and GN with a number.

| Pin | Signal | Direction |
|---|---|---|
| GP0 | MCLK, 256 × the sample rate, 12.29 MHz | out |
| GP1 | BCLK, 64 × | out |
| GP2 | LRCK | out |
| GP3, GP4, GP5, GP6 | Data for outputs 1/2, 3/4, 5/6, 7/8 | out |
| GN0, GN1, GN2 | MCLK, BCLK, LRCK again, for an input converter | out |
| GN3, GN4, GN5, GN6 | Data from inputs 1/2, 3/4, 5/6, 7/8 | in |

Take 3.3 V and GND from the header, following the ULX3S manual. Check the pin order before plugging in any module directly. Keep wires short, 10 cm or less. Switch 1 must be off to use inputs 1 and 2.

Outputs 1 and 2 also go to the 3.5 mm jack.

## Good to know

- The sample rate is 48.014 kHz, 0.03 % above 48 kHz, because of the board's 25 MHz crystal. That is far too small to hear. It cannot lock to an outside clock.
- The clock comes from the FPGA's PLL, so jitter is higher than on a board with audio oscillators. Do not judge final sound quality from this setup.
- Stopping, loading or unplugging can click or thump. Do not connect it straight to a power amplifier and tweeters.
- The design must be loaded again after each power up.

## Test it without a board

```sh
python sim/board_test.py
```

This drives the complete ULX3S design through its pins: serial in, and I2S converters on the header.
