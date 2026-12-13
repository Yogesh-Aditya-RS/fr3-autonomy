"""Independent physical evaluation of an already completed simulation."""
import sys
from pathlib import Path

rows=[line.split() for line in Path(sys.argv[1]).read_text().splitlines()]
passed=0
for i in range(3):
    samples=[list(map(float,row[2:])) for row in rows if row[1]=='block'+str(i)]
    if not samples:
        raise RuntimeError('missing pose data')
    peak=max(s[2] for s in samples)
    placed=len(samples)>=3 and all(abs(x-.205-.18*i)<.052 and abs(y-.365)<.052
        and .025<z<.055 for x,y,z in samples[-3:])
    print(i,'peak',peak,'final',samples[-1],'placed',placed)
    passed+=int(placed and peak>.10)
sys.exit(0 if passed==3 else 1)
