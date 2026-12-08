#!/bin/bash
# after WB3b: WB5 on the base over the regate files
cd /tmp/sel195
while [ ! -f out/wb3b.done ]; do sleep 10; done
rm -rf brk/wb5
python breaks.py base.tar WB5_green_regate_blocks wb5 -n 5 $(cat files_regate.txt) 2>/dev/null
while ! grep -q "^EXIT=" out/wb5.log 2>/dev/null; do sleep 5; done
echo DONE > out/wb5.done
