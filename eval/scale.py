"""Storage-layer experiment only. Use actual Sei migrations and wakeup functions."""
import csv, json, os, pathlib, sqlite3, subprocess, tempfile, time
from contextlib import closing
import psutil

ROOT = pathlib.Path(__file__).resolve().parents[1]
DRIVER = (ROOT/'.tools/driver').read_text().strip()
def uid(t, i=1):
    return f'{t}_{i:026d}'

def seed(db, n, kind, m):
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("INSERT INTO projects(id,canonical_key,kind,title,created_at,updated_at) VALUES (?,'ci','git','ci','0','0')",(uid('prj'),))
    db.execute("INSERT INTO connectors(id,kind,auth_ref,filter_config_json,created_at) VALUES (?,'github','test',?,'0')",(uid('con'),json.dumps({'project':uid('prj')})))
    db.execute("""INSERT INTO plugins(id,project_id,package,source,version,digest,manifest_json,installed_at)
      VALUES (?,?,'ci','test','1',?,?,'0')""",(uid('plg'),uid('prj'),'0'*64,'{"workflows":{"ci":{"version":1}}}'))
    for i in range(n):
        if i%50 == 0:
            db.execute("""INSERT INTO plugin_rules(id,plugin_id,workflow,version,connector_id,kinds_json,says_json,starts,created_at)
                VALUES (?,?,'ci',1,?,'["begin"]','{}',0,'0')""",(uid('rul',i//50),uid('plg'),uid('con')))
        phase,task,wait,deadline = 'waiting',None,None,None
        if kind == 'task':
            phase,task='task',uid('wrk',i)
            db.execute("""INSERT INTO work_items(id,kind,origin_role,title,created_at,updated_at)
              VALUES (?,'task','owner','test','0','0')""",(task,))
        elif kind == 'receipt':
            wait=json.dumps({'request':str(i)})
            db.execute("""INSERT INTO effect_receipts(id,operation_id,action,destination,request_sha256,payload_json,state,created_at,updated_at)
              VALUES (?,?,'request','ci',?,'{}','unknown','0','0')""",(uid('eff',i),str(i),'0'*64))
        else:
            wait=json.dumps({'on':['signal' if kind=='event' and i<m else 'other'],'hours':1})
            deadline='2099-01-01T00:00:00.000Z'
        db.execute("""INSERT INTO plugin_flows(id,rule_id,about,began_by,phase,state_json,wait_json,due_at,work_item_id,created_at,updated_at)
          VALUES (?,?,?,'ci',?,'null',?,?,?,'0','0')""",(uid('flw',i),uid('rul',i//50),str(i),phase,wait,deadline,task))
    db.commit()
    assert db.execute('select max(n) from (select count(*) n from plugin_flows group by rule_id)').fetchone()[0]<=50
    assert db.execute("select count(*) from plugin_flows where phase in ('waiting','task')").fetchone()[0]==n

def bench(n,kind,pct):
    m=n*pct//100
    with tempfile.TemporaryDirectory() as tmp, subprocess.Popen(
        [DRIVER,'dpc_store_driver','--nocapture'],env=dict(os.environ,DPC_HOME=tmp),
        stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as p:
        assert p.stdout is not None and p.stdin is not None
        def read():
            assert p.stdout is not None
            for line in p.stdout:
                if 'DPC ' in line:
                    return line.split('DPC ')[-1].split()
            raise RuntimeError(p.wait())
        try:
            assert read()==['ready']
            with closing(sqlite3.connect(tmp+'/sei.db')) as db:
                seed(db,n,kind,m)
                proc=psutil.Process(p.pid)
                def cpu():
                    z=proc.cpu_times()
                    return z.user+z.system
                def wal():
                    path=pathlib.Path(tmp+'/sei.db-wal')
                    return path.stat().st_size if path.exists() else 0
                t,w=cpu(),wal()
                time.sleep(1)
                idle,delta,rss=cpu()-t,wal()-w,proc.memory_info().rss
                if kind=='task':
                    db.execute("UPDATE work_items SET lifecycle='completed' WHERE id<?",(uid('wrk',m),))
                if kind=='timer':
                    db.execute("UPDATE plugin_flows SET due_at='2000' WHERE id<?",(uid('flw',m),))
                if kind=='receipt':
                    db.execute("UPDATE effect_receipts SET state='sent' WHERE id<?",(uid('eff',m),))
                db.commit()
                w=wal()
                print(kind,file=p.stdin,flush=True)
                batch,ns=map(int,read())
                ready=db.execute("SELECT count(*) FROM plugin_flows WHERE phase='ready'").fetchone()[0]
                assert (batch,ready)==(min(m,8),m),(batch,ready,m)
                return [n,kind,pct,ready,rss,idle,delta,wal()-w,ns]
        finally:
            if p.poll() is None:
                print('stop',file=p.stdin,flush=True)
                p.stdout.read()
                assert p.wait() == 0

if __name__=='__main__':
    large = os.environ.get('DPC_LARGE') == '1'
    with (ROOT/'results'/('large.csv' if large else 'scale.csv')).open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['rep','n','kind','pct','ready','rss_bytes','idle_cpu_s','idle_wal_growth','wake_wal_growth','poll_ns'])
        for rep in range(3):
            for n in ((100000,) if large else (100,1000,10000)):
                for kind in ('timer','event','task','receipt'):
                    for pct in (0,1,10,100):
                        w.writerow([rep,*bench(n,kind,pct)])
                        f.flush()
