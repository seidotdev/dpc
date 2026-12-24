"""Compare host records with the same records plus one parked task per record."""
import asyncio,csv,sys,psutil,time,subprocess

async def run(n,active):
    proc=psutil.Process()
    db=[(i,'waiting') for i in range(n)]
    gate=asyncio.Event()
    tasks=[asyncio.create_task(gate.wait()) for _ in db] if active else []
    await asyncio.sleep(0)
    rss=proc.memory_info().rss
    c=proc.cpu_times()
    await asyncio.sleep(1)
    used=proc.cpu_times()
    print(n,int(active),rss,(used.user-c.user)+(used.system-c.system),sep=',')
    gate.set()
    if tasks:
        await asyncio.gather(*tasks)

if len(sys.argv)>1:
    asyncio.run(run(int(sys.argv[1]),int(sys.argv[2])))
else:
    print('rep,n,active,rss,idle_cpu')
    for rep in range(3):
        for n in (100,1000,10000):
            for active in (rep%2,1-rep%2):
                print(rep,subprocess.check_output([sys.executable,__file__,str(n),str(active)],text=True).strip(),sep=',')
