#!/bin/bash
# after wb_all: WB3b on the base over the union files
cd /tmp/sel195
while [ ! -f out/wb_all.done ]; do sleep 10; done
rm -rf brk/wb3b
python breaks.py base.tar WB3b_union_never_checked wb3b -n 5 $(cat files_union.txt) 2>/dev/null
while ! grep -q "^EXIT=" out/wb3b.log 2>/dev/null; do sleep 5; done
echo DONE > out/wb3b.done
