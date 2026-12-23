"""SKELETON - copy to gen/sheets/<name>.py, add ('<Name>', '<name>.py') to board.SHEETS, fill in parts.

A sheet script only lists parts and their pin -> net connections. neat.py draws the sheet:
  * nets in power_nets  -> power symbols (must exist in the OHDSP_PWR_V10 library)
  * nets in global_nets -> global labels (signals shared with other sheets)
  * 'NC'                -> no-connect flag
  * any other net       -> wired locally; a local label only where the net leaves its group
  * 2-pin R/C/L/D/F/FB parts are drawn next to the IC/connector pin they serve; everything else is a block
  * positions given to part() are ignored for layout (use 0, 0); part order is reading order
Ref convention: page N uses refs N00-N99. Pin numbers are the symbol's pin numbers (strings or ints).
Look up pin numbers with: python gen/pins.py <Lib:Symbol>
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import new_sheet, finish

NAME = 'MySheet'                                     # must match the board.SHEETS entry
sh = new_sheet(NAME, power_nets={'GND', '+3V3'}, global_nets={'MY_SIGNAL'})
V1 = 'OHDSP_V1_Symbols:'

sh.text('MY SHEET TITLE', 20, 15, 3)                 # first note with size >= 2.5 = sheet title
sh.part(V1 + 'R', 'R401', 0, 0, {1: '+3V3', 2: 'MY_SIGNAL'}, value='10K',
        fields={'Footprint': 'OHDSP-Passives:R_0402_1005Metric', 'MPN': 'RC0402FR-0710KL'})
# sh.part('Lib:IC', 'U401', 0, 0, {1: 'MY_SIGNAL', 2: 'GND', 3: 'NC'}, value='...', bus=True)  # bus: join same-rail pins
# sh.pwr_flag('+3V3')                                # only for nets no IC output pin drives (ERC)

finish(sh, NAME)
