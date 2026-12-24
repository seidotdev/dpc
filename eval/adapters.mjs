import { Context } from 'cordis'
import { createHost, defineFacet, local, method, obj, str } from '@earendil-works/chord'
import { BACKGROUND_CONTEXT as ctx } from '@earendil-works/chord/context'

const Build = local('dpc.build', {
  version: 1, params: { id: str() },
  members: { send: method(obj({ key: str() }), str()) }
})
const facet = defineFacet(host => host.serve(Build, () => ({
  send: async ({key}) => key
})))
const probe = process.env.DPC_ENGINE
for (const policy of (probe ? ['native'] : ['native','guarded'])) {
  for (const system of (probe ? [probe] : ['cordis','chord'])) {
    const seen = new Set(), delivered = []
    for (const key of (probe ? [process.env.DPC_JOB] : ['a','a','b'])) {
      if (policy === 'guarded' && seen.has(key)) continue
      seen.add(key)
      if (system === 'chord') {
        const host = createHost({onError: err => { throw err }})
        await host.load([{name:'@dpc/build',facet}],ctx)
        const job = await host.get(Build,{id:'ci'},ctx)
        delivered.push(await job.send({key},ctx))
        job.release()
        await host.close(ctx)
      } else {
        const root = new Context()
        const fiber = root.plugin(() => { delivered.push(key) })
        await fiber
        await fiber.dispose()
      }
    }
    console.log(JSON.stringify({system,policy,delivered}))
  }
}
