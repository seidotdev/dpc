"""Cold client retries. A parent observer keeps the evidence of returned calls."""
import asyncio
import csv
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

root=Path(__file__).resolve().parents[1]


def call(*args):
    return subprocess.check_output(args,text=True,timeout=90).strip()


def golem(binary,mode,method,stable=None):
    args=[binary,'actor','invoke','-L','-F','json']
    if stable:
        args.extend(['-i',stable])
    raw=call(*args,f'CounterAgent("retry-{mode}")',method)
    [result]=[json.loads(line) for line in raw.splitlines() if line.startswith('{') and 'agent.invoke' in line]
    return int(result['result'])


async def child(engine,mode,key,index,db,endpoint):
    if mode=='host':
        with sqlite3.connect(db) as tx:
            tx.execute('create table if not exists spent(k text primary key)')
            if not tx.execute('insert or ignore into spent values(?)',(key,)).rowcount:
                return 'held'
    if engine in ('cordis','chord'):
        os.environ.update(DPC_ENGINE=engine,DPC_JOB=key)
        row=json.loads(call('node',root/'eval/adapters.mjs'))
        assert row['delivered']==[key]
    elif engine=='maka':
        os.environ['DPC_JOB']=key
        binary=(root/'.tools/maka-bin').read_text().strip()
        log=call(binary,'dpc_admission_history','--nocapture')
        assert log.count('DPC maka')==1 and f'DPC maka false {key} 42' in log
    elif engine=='golem':
        return str(golem(endpoint,mode,'increment',key if mode=='stable' else None))
    elif engine=='langgraph':
        from adapters import graph
        assert await graph(key,index)==key
    elif engine=='temporal':
        from temporalio.client import Client
        from temporalio.common import WorkflowIDReusePolicy
        from temporalio.exceptions import WorkflowAlreadyStartedError
        client=await Client.connect(endpoint)
        wid=f'{mode}-{key if mode=="stable" else index}'
        try:
            result=await client.execute_workflow('Build',key,id=wid,task_queue='ci',
                id_reuse_policy=WorkflowIDReusePolicy.REJECT_DUPLICATE)
        except WorkflowAlreadyStartedError:
            assert mode=='stable' and index=='1'
            return 'existing'
        assert result==key
    else:
        raise ValueError(engine)
    return 'returned'


def replay(engine,endpoint=''):
    with (root/'results'/f'replay-{engine}.csv').open('w',newline='') as out:
        w=csv.writer(out,lineterminator='\n')
        w.writerow(['policy','attempt','job','reply_seen_by_observer','claims','counter'])
        policies=['fresh','host']
        if engine in ('golem','temporal'):
            policies.append('stable')
        for mode in policies:
            with tempfile.TemporaryDirectory() as home:
                db=home+'/claim.db'
                for i,key in enumerate('aab'):
                    result=call(sys.executable,__file__,'child',engine,mode,key,str(i),db,endpoint)
                    claims=0
                    if mode=='host':
                        with sqlite3.connect(db) as tx:
                            claims=tx.execute('select count(*) from spent').fetchone()[0]
                    counter=golem(endpoint,mode,'value') if engine=='golem' else ''
                    w.writerow([mode,i,key,result,claims,counter])
                    out.flush()
                    if mode=='host':
                        assert claims==[1,1,2][i] and (result=='held')==(i==1)


async def temporal():
    from adapters import Build
    from temporalio.testing import WorkflowEnvironment
    from temporalio.worker import Worker
    async with await WorkflowEnvironment.start_local(
            dev_server_existing_path=os.environ.get('TEMPORAL_BIN')) as env:
        async with Worker(env.client,task_queue='ci',workflows=[Build]):
            await asyncio.to_thread(replay,'temporal',env.client.service_client.config.target_host)


if __name__=='__main__':
    if sys.argv[1]=='child':
        print(asyncio.run(child(*sys.argv[2:])))
    elif sys.argv[1]=='temporal':
        asyncio.run(temporal())
    else:
        replay(*sys.argv[1:])
