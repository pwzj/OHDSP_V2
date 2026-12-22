# Tile DSP software

`TileDsp` is the C# library and command-line tool. It needs only the .NET 10 SDK, with no extra packages.

```powershell
dotnet run --project software/TileDsp -- check software/examples/two-way-stereo.json
```

## Tests

The HDL tests need Icarus Verilog from the [OSS CAD Suite](https://github.com/YosysHQ/oss-cad-suite-build) on the PATH. Run from `OHDSPV10/DEV-DSP-ECP5`:

```sh
python sim/tile_test.py          # one tile against the Python model
python sim/link_test.py          # host protocol, including errors
python sim/board_test.py         # complete ULX3S design, through its pins
iverilog -g2012 -o system.vvp sim/system_tb.sv hdl/dsp_system.sv hdl/control.sv hdl/dsp_core.sv hdl/tile.sv hdl/mul36.sv
dotnet run -c Release --project software/TileDsp -- selftest system.vvp
```

The last one compiles designs, loads them into the simulated FPGA over the real protocol, and checks that the audio matches the C# simulator bit for bit. It takes about a minute.
