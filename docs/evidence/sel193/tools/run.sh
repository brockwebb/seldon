#!/bin/bash
# usage: run.sh <label> <pytest args...>   (cwd: the tree to test)
label=$1; shift
out=/tmp/sel193/out
mkdir -p $out
export PYTHONPATH="$(pwd -P)"
python -m dotenv -f .env run -- python -m pytest -p no:randomly -q --junitxml=$out/$label.xml "$@" > $out/$label.log 2>&1
echo "EXIT=$?" >> $out/$label.log
