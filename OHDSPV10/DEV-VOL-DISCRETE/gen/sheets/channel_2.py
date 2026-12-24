"""Channel_2 (page 4, refs 4xx): both legs of channel 2."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from parts import *

channel_sheet('Channel_2', 4, 2, 'VOL_CHAIN', 'VOL_SDO')
