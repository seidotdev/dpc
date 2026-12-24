"""Recompute paper tables from the deposited paired observations."""
from pathlib import Path
from statistics import median
import csv, collections, json, math

root=Path(__file__).resolve().parents[1]
def read(name,expected):
    with (root/'results'/f'{name}.csv').open() as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==expected,(name,len(rows))
    return rows

def percentile(a,p):
    return sorted(a)[math.ceil(len(a)*p/100)-1]

quota=read('admission',1512)
assert all(r['smt_safe']==str(r['B5']=='1') for r in quota)
table=[]
for i in range(6):
    c=collections.Counter((r['B'+str(i)],r['B5']) for r in quota)
    tp,fp,fn,tn=(c[p] for p in [('1','1'),('1','0'),('0','1'),('0','0')])
    table.append([f'B{i}',tp,fp,fn,tn,round(100*tp/(tp+fn),2)])
print(table)
faults=read('faults',140)
print(collections.Counter(r['state'] for r in faults))
print('violations',sum(bool(r['violations']) for r in faults))
orders=read('orders',32)
print([r for r in orders if all(r[k]=='1' for k in ['durable','fence','lookup','aggregate'])])
scale=read('scale',144)
assert all(int(r['ready'])*100==int(r['n'])*int(r['pct']) for r in scale)
times=[]
for n in (100,1000,10000):
    rows=[r for r in scale if int(r['n'])==n]
    print(n,'median rss MiB',median(int(r['rss_bytes']) for r in rows)/2**20)
    for kind in ('timer','event','task','receipt'):
        for pct in (0,1,10,100):
            a=[int(r['poll_ns'])/1e6 for r in rows if r['kind']==kind and int(r['pct'])==pct]
            assert len(a)==3
            times.append([n,kind,pct,*[round(percentile(a,p),3) for p in (50,95,99,100)]])
    print([r for r in times if r[0]==n and r[2] in (0,100)])
with (root/'results/polls.csv').open('w',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['n','kind','pct','p50_ms','p95_ms','p99_ms','max_ms'])
    w.writerows(times)
parked=read('parked',18)
print('Python RSS MiB', [median(int(r['rss']) for r in parked if r['n']=='10000' and r['active']==x)/2**20 for x in ['0','1']])
life=read('lifetime',120)
print('early or residual',sum(r['early']=='true' or r['busy']=='true' for r in life))
for child in ('false','true'):
    print(child,[median(int(r['drain_ns']) for r in life if r['child']==child and r['rutis']==flag) for flag in ('false','true')])
stale=read('stale',12)
print('late writes',[(r['return'],r['revision']) for r in stale if r['epoch']=='2' and r['accepted']=='true'])
