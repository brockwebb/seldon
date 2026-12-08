"""SEL-188R Part A step 1: draw the check sample from each first-pass chunk.

Per test file: ceil(20 % of its collected tests), at least 3 (all of them when it has 3 or fewer). So each chunk's
sample is at least 20 % of its tests. Seeded, so the draw is reproducible.

Usage: python draw_sample.py <tests.json> <seed> > sample.json
"""
import json
import math
import random
import sys

SHARE = 0.20  # the task's 20 %
FLOOR = 3     # the task's "at least 3 a test file"

data = json.load(open(sys.argv[1]))
rng = random.Random(int(sys.argv[2]))
by_file = {}
for t in data["tests"]:
    if t["origin"].startswith("chunk_"):
        by_file.setdefault(t["file"], []).append(t)
sample = []
for f in sorted(by_file):
    tests = by_file[f]
    k = min(len(tests), max(FLOOR, math.ceil(SHARE * len(tests))))
    sample.extend(rng.sample(tests, k))
json.dump(sample, sys.stdout, indent=1)
