"""Aggregate immutable trial folders. Keep process errors separate from physical results."""
import sys
import csv
from pathlib import Path
from report import summarize

rows=[]
for manifest in sys.argv[1:]:
    for line in Path(manifest).read_text().splitlines():
        seed,status,folder,output=line.split('\t')
        run=Path(folder)
        if not run.is_dir():
            raise FileNotFoundError(folder)
        row=summarize(run)
        if str(row['seed'])!=seed:
            raise RuntimeError('seed mismatch')
        row['exit']=int(status)
        row['accepted']=int(row['complete'] and int(status)==0 and row['shutdown'] in ('0','unmeasured'))
        rows.append(row)
if len({row['run'] for row in rows})!=len(rows):
    raise RuntimeError('duplicate run folder')
writer=csv.DictWriter(sys.stdout,fieldnames=rows[0],lineterminator='\n')
writer.writeheader()
writer.writerows(rows)
for label,group in [('normal',[r for r in rows if r['mode']=='normal']),
                    ('injected',[r for r in rows if r['mode']!='normal'])]:
    if group:
        print(label,len(group),'distinct seeds',len(set(r['seed'] for r in group)),file=sys.stderr)
        for key in ('complete','accepted','dynamic','dynamic_response','grasp_attempts','confirmed_lifts',
                    'lifts','placed','planning_requests','plans_executed','executions_ok','cancellations',
                    'execution_errors','failures','recovered','timeouts','fixture_pairs','seconds'):
            values=[r[key] for r in group]
            total=sum(map(int,values)) if all(str(v).isdigit() for v in values) else 'unknown'
            print(key,total,file=sys.stderr)
