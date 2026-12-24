import asyncio
import json
import os
from dataclasses import dataclass

from langgraph.graph import StateGraph, START, END
from temporalio import workflow
from temporalio.testing import WorkflowEnvironment
from temporalio.worker import Worker


@workflow.defn(sandboxed=False)
class Build:
    @workflow.run
    async def run(self, key: str) -> str:
        return key


async def trial(system, send):
    for policy in ('native', 'guarded'):
        seen, delivered = set(), []
        for i, key in enumerate(('a', 'a', 'b')):
            if policy == 'guarded' and key in seen:
                continue
            seen.add(key)
            delivered.append(await send(key, f'{policy}-{i}'))
        print(json.dumps(dict(system=system, policy=policy, delivered=delivered)),flush=True)


@dataclass
class Message:
    key: str
    delivery: str = ""


async def graph(key, identifier):
    g = StateGraph(Message)
    g.add_node('send', lambda state: {'delivery': state.key})
    g.add_edge(START, 'send')
    g.add_edge('send', END)
    return (await g.compile().ainvoke(Message(key)))['delivery']


async def main():
    await trial('langgraph', graph)
    async with await WorkflowEnvironment.start_local(
            dev_server_existing_path=os.environ.get('TEMPORAL_BIN')) as env:
        async with Worker(env.client,task_queue='ci',workflows=[Build]):
            async def execute(key,identifier):
                return await env.client.execute_workflow(
                    Build.run,key,id=identifier,task_queue='ci')
            await trial('temporal',execute)


if __name__ == '__main__':
    asyncio.run(main())
