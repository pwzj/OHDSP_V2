# <Board title> – Design Notes

Write decisions down with a date and the reason. Keep this file in step with the schematics.

## 1. Target spec
- Function:
- Board size / layers:
- Inputs / outputs:
- Power input:

## 2. Block diagram / sheet list
| Page | Sheet | Refs | Content |
|---|---|---|---|
| 2 | Power_3V3 | 2xx | |
| 3 | Headers | 3xx | |

## 3. Interfaces
I2S, SPI and I2C headers follow the OHDSP V2 definitions. See `OHDSPV10/DEV-Streamer-STM32MP257F/Design-Notes.md`:
- §3 covers the I2S 2×8 header and the 0 Ω clock links.
- §4a covers the control headers.

## 4. Pin allocation
| Signal | MCU pin | AF | Sheet | Notes |
|---|---|---|---|---|

## 5. Power
| Rail | Source | Max load | Notes |
|---|---|---|---|

Power budget, sequencing and the protection on the input:

## 6. Layout notes

## 7. Libraries
Parts added to `kicad-libs-v10` for this board, and where they came from:

## 8. Open items
-
