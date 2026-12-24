"""Follow-up checks and synthetic requests for independent evidence."""
from pathlib import Path
import csv
from statistics import median

base = Path(__file__).resolve().parents[1]/'results'
with (base/'admission.csv').open() as f:
    rows=list(csv.DictReader(f))
assert len(rows)==1512
for r in rows:
    k,n,d=map(int,[r['capacity'],r['pending'],r['demand']])
    peak={'free':n,'pairs':(n+1)//2,'global':min(1,n)}[r['evidence']]
    exact=(d+int(r['shared'])*min(k,peak)<=k)
    assert exact==(r['smt_safe']=='True')==(r['B5']=='1')
with (base/'requests.csv').open('w',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['policy','capacity','pending','demand','evidence','shared','same_channel','prompt','avoidable'])
    for policy in ('B0','B3','B4','B5'):
        assert all(r['B5']=='1' or r[policy]=='0' for r in rows)
        for r in rows:
            if r[policy]=='0' and int(r['demand'])<=int(r['capacity']):
                w.writerow([policy,*list(r.values())[:6],'Confirm pending occupancy before starting this job',r['B5']])
for scope,grid in [('all',rows),('shared_active',[r for r in rows if r['shared']=='1' and int(r['pending'])])]:
    for p in range(6):
        print(scope,p,len(grid),sum(int(r['B5']) for r in grid),
              sum(int(r['B5'])*int(r[f'B{p}']) for r in grid),
              sum((1-int(r['B5']))*int(r[f'B{p}']) for r in grid))
with (base/'requests.csv').open() as f:
    requests=list(csv.DictReader(f))
for p in ('B0','B3','B4','B5'):
    q=[r for r in requests if r['policy']==p]
    print('requests',p,len(q),sum(int(r['avoidable']) for r in q))
with (base/'large.csv').open() as f:
    large=list(csv.DictReader(f))
assert len(large)==48 and all(int(r['ready'])==1000*int(r['pct']) for r in large)
for kind in ('timer','event','task','receipt'):
    for pct in ('0','1','10','100'):
        sample=[int(r['poll_ns']) for r in large if r['kind']==kind and r['pct']==pct]
        assert len(sample)==3
        print(kind,pct,round(median(sample)/1e6,3))
