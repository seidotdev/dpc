from scale import seed,ROOT
import subprocess, os, sqlite3, tempfile
from contextlib import closing
with tempfile.TemporaryDirectory() as home, subprocess.Popen(
        [(ROOT/'.tools/stale-driver').read_text().strip(),'dpc_stale_driver','--nocapture'],
        env=dict(os.environ,DPC_HOME=home),stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as p:
    assert p.stdout is not None and p.stdin is not None
    assert any('DPC ready' in line for line in p.stdout)
    with closing(sqlite3.connect(home+'/sei.db')) as db:
        seed(db,1,'timer',1)
    text,_=p.communicate('go\n',timeout=20)
    rows=[s.split('TRACE ')[1] for s in text.splitlines() if 'TRACE ' in s]
    assert len(rows)==12 and p.returncode==0,text
    print('epoch,guard,return,accepted,revision',*rows,sep='\n')
