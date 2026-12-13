"""Summarize isolated runs, retaining failed attempts and missing coverage."""
from fixture_contacts import task_coverage
import csv
import json
import re
import sys
from pathlib import Path


def summarize(root):
    def read(path):
        file=root/path
        return file.read_text(errors='replace') if file.is_file() else ''
    settings=dict(re.findall(r'(\w+)=(\S+)',read('settings')+' '+read('status')))
    log=read('log/pick.txt')
    planner=read('log/moveit.txt')
    contacts=json.loads(read('log/contacts.json') or '{}')
    series=[[] for _ in range(3)]
    for line in read('log/evaluation.txt').splitlines():
        fields=line.split()
        if len(fields)==5 and fields[1] in ('block0','block1','block2'):
            series[int(fields[1][-1])].append(tuple(map(float,fields[2:])))
    lifts=placed=0
    for i,samples in enumerate(series):
        if not samples or max(p[2] for p in samples)<=.1:
            continue
        lifts+=1
        contact=any(a.startswith(f'bin{i}::') and b.startswith(f'block{i}::')
                    for a,b in contacts.get('pairs',[]))
        if contact and len(samples)>=3 and all(abs(x-.205-.18*i)<.052 and
                abs(y-.365)<.052 and .025<z<.055 for x,y,z in samples[-3:]):
            placed+=1
    fault=next((k for k in ['miss','drop','action_fault','sensor_fault']
                if settings.get(k,'none') not in ('0','none')),None)
    mode=settings[fault] if fault in ('action_fault','sensor_fault') else fault or 'normal'
    dynamic=int(settings.get('dynamic',0))
    barriers=[list(map(float,v.split())) for v in re.findall(r'^barrier \[([^\]]+)\]',log,re.M)]
    moved=any(sum((x-y)**2 for x,y in zip(a,b))>.018**2 for a,b in zip(barriers,barriers[1:]))
    resumed=bool(re.search('confirmed cancel.*replan from current state.*executed wall',log,re.S))
    response=int(dynamic and moved and resumed)
    valid=all(token in log for token in ('Entity creation successful','clock ready',
        'Configured and activated arm','Configured and activated hand','Configured and activated joint_state_broadcaster'))
    coverage=task_coverage(contacts)
    attempts=re.split(r'^picking \w+ \d+\s*$',log,flags=re.M)[1:]
    confirmations=sum('feedback ' in part and 'failure verify' not in part
                      for part in attempts)
    grasp_attempts=sum('feedback ' in part or 'failure close' in part or
                       'failure lift' in part for part in attempts)
    injected=True
    if mode in ('hand','arm'):
        injected='interrupted '+mode in read('log/fault.txt') and 'recovered ' in log
    if mode in ('miss','drop'):
        injected='failure verify' in log and 'recovered ' in log
    if mode in ('temporary','loss','occlusion'):
        injected='stale obstacle observation' in log and resumed
    complete=bool(injected and valid and settings.get('simulation')=='0' and placed==3 and coverage
                  and not contacts['collisions'] and (not dynamic or response)
                  and 'geometric::RRTConnect' in planner and (root/'cleaned').is_file())
    shutdown=read('log/moveit.exit').strip() or ('segfault' if 'Segmentation fault' in planner else 'unmeasured')
    return dict(shutdown=shutdown,run=root.name,seed=settings.get('seed'),mode=mode,dynamic=dynamic,cube=settings.get("cube","0"),
                seconds=settings.get('elapsed'),complete=int(complete),lifts=lifts,placed=placed,
                grasp_attempts=grasp_attempts,confirmed_lifts=confirmations,
                execution_errors=log.count('val=-4,')+log.count('val=-6,'),
                planning_requests=planner.count('Combined planning and execution request'),
                plans_executed=planner.count('Starting trajectory execution'),
                executions_ok=planner.count('Completed trajectory execution with status SUCCEEDED'),
                cancellations=log.count('confirmed cancel'),dynamic_response=response,
                failures=log.count('failure '),recovered=log.count('recovered '),
                timeouts=int('TimeoutError' in log or 'TIMED_OUT' in planner or settings.get('simulation')=='124'),
                fixture_pairs=len(contacts['collisions']) if contacts.get('collisions') or (coverage and all(contacts['by_topic'].values())) else 'unknown')


if __name__=='__main__':
    rows=[summarize(Path(path)) for path in sys.argv[1:]]
    writer=csv.DictWriter(sys.stdout,fieldnames=rows[0],lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
