#!/bin/bash
# SEL-205 (SEL-196's run.sh, re-pointed). usage: run.sh <label> <pytest args...>   (cwd: the tree to test)
# JUnit and log go to /tmp/sel205/out/<label>.{xml,log}; the log ends with an EXIT line.
label=$1; shift
out=/tmp/sel205/out
mkdir -p $out
export PYTHONPATH="$(pwd -P)"
python -m dotenv -f .env run -- python -m pytest -p no:randomly -q --durations=0 --junitxml=$out/$label.xml "$@" > $out/$label.log 2>&1
echo "EXIT=$?" >> $out/$label.log
