const test = require('node:test')
const assert = require('node:assert/strict')
const core = require('../core/PaperworkCore.js')

for (const example of require('../core/cases.json')) {
  test(example.name, () => {
    const input = JSON.stringify(example.input)
    const reply = JSON.parse(core.planJSON(input))
    if (example.invalid) {
      assert.throws(() => core.plan(example.input))
      assert.ok(reply.error)
      return
    }
    const job = core.plan(example.input)
    assert.equal(JSON.stringify(example.input), input)
    assert.deepEqual(reply.result, job)
    for (const key of ['format','archive','dpi']) {
      if (key in example) assert.equal(job[key], example[key])
    }
    for (const [key,field] of Object.entries({order:'index', sources:'source', angles:'rotation'})) {
      if (key in example) assert.deepEqual(job.pages.map(p=>p[field]), example[key])
    }
  })
}
