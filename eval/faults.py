"""Protocol harness, not a Sei binary. Parent owns the independent provider."""
import csv, itertools, json, os, sqlite3, subprocess, sys, tempfile
from pathlib import Path

def worker():
    db=sqlite3.connect('host.db',isolation_level=None)
    db.execute('PRAGMA synchronous=FULL')
    db.execute('CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY,state TEXT)')
    db.execute('CREATE TABLE IF NOT EXISTS policy (epoch INT,write_ok INT,live INT)')
    db.execute('INSERT INTO policy SELECT 0,1,1 WHERE NOT EXISTS (SELECT 1 FROM policy)')
    db.execute("INSERT OR IGNORE INTO jobs VALUES('ci-1','pending')")
    def report(event):
        print(event,flush=True)
        return input()
    report('prepare')
    db.execute("BEGIN IMMEDIATE")
    own=db.execute("""UPDATE jobs SET state='claimed' WHERE id='ci-1' AND state='pending'
                      AND EXISTS(SELECT 1 FROM policy WHERE write_ok AND live)""").rowcount
    db.commit()
    if own:
        report('claim')
        reply=report('send')
        if reply=='yes':
            report('accept')
            report('receipt')
            db.execute("UPDATE jobs SET state='settled'")
            report('settle')
    state=db.execute('SELECT state FROM jobs').fetchone()[0]
    if state=='claimed':
        db.execute("UPDATE jobs SET state='unknown'")
        # The harness grants an independent read for the original key only.
        for _ in range(2):
            if report('lookup')=='yes':
                db.execute("UPDATE jobs SET state='settled'")
                break
    print('end',flush=True)


def trial(cut,change,profile,tmp):
    ext=sqlite3.connect(':memory:',isolation_level=None)
    ext.execute('CREATE TABLE ledger(job TEXT)')
    count=lambda:ext.execute('SELECT count(*) FROM ledger').fetchone()[0]
    claims=sends=lookups=0
    delayed=False
    events=[]
    for attempt in range(1+(cut!='none')):
        if attempt:
            with sqlite3.connect(tmp+'/host.db') as host:
                if change=='revoke':
                    host.execute('UPDATE policy SET write_ok=0')
                if change in ('replace','unload'):
                    # Replacement here has a fresh grant. Unload does not.
                    host.execute('UPDATE policy SET epoch=1, live=?',(int(change=='replace'),))
        with subprocess.Popen([sys.executable,'-I',str(Path(__file__).resolve()),'worker'],
                              cwd=tmp,text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as p:
            assert p.stdout is not None and p.stdin is not None
            for line in p.stdout:
                event=line.strip()
                events.append(event)
                if event=='end':
                    break
                reply='yes'
                if event=='claim':
                    claims+=1
                if event=='send':
                    sends+=1
                    if profile=='delayed' and cut=='send' and not attempt:
                        delayed=True
                    elif not count() or profile not in ('dedup','quota'):
                        ext.execute("INSERT INTO ledger VALUES('ci-1')")
                if event=='lookup':
                    lookups+=1
                    reply='yes' if count() and profile!='opaque' else 'no'
                    if delayed:
                        ext.execute("INSERT INTO ledger VALUES('ci-1')")
                        delayed=False
                if attempt==0 and event==cut:
                    p.kill()
                    p.wait()
                    events.append('kill')
                    break
                print(reply,file=p.stdin,flush=True)
            if events[-1]!='kill' and p.wait()!=0:
                raise RuntimeError(events)
    if ('kill' in events)!=(cut!='none'):
        raise RuntimeError(events)
    with sqlite3.connect(tmp+'/host.db') as db:
        state=db.execute('SELECT state FROM jobs').fetchone()[0]
    errors=[]
    if claims>1 or sends>claims or count()>1: errors.append('duplicate')
    if change in ('unload','revoke') and cut=='prepare' and sends: errors.append('authority')
    if state=='settled' and count()!=1: errors.append('no_evidence')
    if count() and state not in ('settled','unknown'): errors.append('lost')
    return [cut,change,profile,claims,sends,count(),lookups,state,' '.join(errors),' '.join(events)]

if __name__=='__main__':
    if len(sys.argv)>1:
        worker()
    else:
        out=Path(__file__).resolve().parents[1]/'results/faults.csv'
        with out.open('w',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow('cut change provider claims attempts effects lookups state violations events'.split())
            for case in itertools.product(('none','prepare','claim','send','accept','receipt','settle'),
                                          ('unchanged','revoke','replace','unload'),
                                          ('opaque','delayed','dedup','expired','quota')):
                with tempfile.TemporaryDirectory() as d:
                    w.writerow(trial(*case,d))
