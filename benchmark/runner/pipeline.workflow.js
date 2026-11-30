export const meta = {
  name: 'absd-benchmark',
  description: 'ABSD benchmark: each fixture run through Bootstrap and one feature cycle, one sub-agent per role step (PIPE-8)',
  whenToUse: 'Kit acceptance (ENR-14 / PIPE-6): args {fixtures: [{name, repo, brief}], models: {strongest, second, balanced, fast}, tier?: "full"|"smoke", maxDecisions?, stopAtGate?, resume?, firstDecision?}',
  phases: [{ title: 'Run', detail: 'Manager decides, the harness dispatches each worker on its mapped model' }],
}

// A dispatching harness (ABSD playbook PIPE-8): it decides nothing. Each Manager invocation ends with one decision;
// the harness runs exactly the workers it names on the model its level maps to and hands the replies back.
// Labels carry fixture|cycle|agent|step|level|model|n so benchmark/usage.py can read each invocation's
// platform-reported tokens at every scoring (score.py --run-dir), also for a run that stopped.
const fixtures = args.fixtures
const M = args.models
// Tiers: "full" (default) runs Bootstrap and the feature cycle to Gate 3 within 120 Manager decisions; "smoke" runs
// one fixture within 40 decisions and stops as soon as the Manager reports the named gate passed (default the first
// Gate T: requirements, design, overview and slice 1 reviewed, slice 1's tests red) — the cheap check for a kit change.
const TIER = args.tier || 'full'
const MAX = args.maxDecisions || (TIER === 'smoke' ? 40 : 120)
const STOP_AT = args.stopAtGate || (TIER === 'smoke' ? 'GT' : null)
const WORKERS = ['analyst', 'designer', 'architect', 'tester', 'builder', 'auditor']
const STEPS = ['brd', 'analysis', 'facts', 'design', 'design-system', 'architecture', 'arch-review', 'catalogue-apply',
  'plan-bind', 'build', 'fix', 'verify', 'design-qa', 'audit', 'second-audit', 'reproduce', 'baseline', 'log',
  'harvest', 'other']
const DECISION = {
  type: 'object',
  properties: {
    action: { type: 'string', enum: ['delegate', 'ask_owner', 'done'] },
    cycle: { type: 'string', description: 'C### of the active cycle (C001 for Bootstrap)' },
    manager_step: { type: 'string', enum: ['brd', 'harvest', 'other'], description: 'what this Manager invocation mostly did' },
    delegations: {
      type: 'array', maxItems: 2,
      description: 'one worker, or two that run in parallel (Design QA ∥ Audit)',
      items: {
        type: 'object',
        properties: {
          agent: { type: 'string', enum: WORKERS },
          step: { type: 'string', enum: STEPS },
          level: { type: 'string', enum: ['strongest', 'balanced', 'fast'] },
          brief: { type: 'string', description: 'repo-relative path of the committed invocation brief' },
        },
        required: ['agent', 'step', 'level', 'brief'],
      },
    },
    question: { type: 'string', description: 'ask_owner: the question, verbatim' },
    gate_passed: { type: 'string', description: 'a gate this invocation recorded as PASS in the gate ledger, as written there (G1, GUX, G2, G2R, GT, G3, with ·Sn for a slice) — else empty' },
    summary: { type: 'string', description: 'one line: what you did and why this decision' },
  },
  required: ['action', 'cycle', 'manager_step', 'summary'],
}
const ANSWER = {
  type: 'object',
  properties: { answer: { type: 'string' }, covered: { type: 'boolean' } },
  required: ['answer', 'covered'],
}

function modelFor(step, level) {
  if (step === 'second-audit') return M.second
  return M[level]
}

// Roles run as plain sub-agents that load their manual from the product's installed kit (the version under test):
// a session's agent registry is read once at session start, so registered agent types can lag the kit being tested.
function role(name, repo) {
  return `Your role and your complete operating manual: read ${repo}/.claude/agents/${name}.md in full before anything
else — its body is your instructions and its frontmatter "tools" list is the only tool set you may use. Follow it
exactly, as that agent.`
}

function managerPrompt(fx, history) {
  return `You are the ABSD Manager for the product repository at ${fx.repo}. ${role('manager', fx.repo)}
Run every command from that directory (cd ${fx.repo} first); every path below is relative to it.

A dispatching harness runs this pipeline (ABSD playbook PIPE-8; absd/RULES.md §8): you cannot start sub-agents and you
cannot talk to the owner directly. Each of your invocations does the Manager's own work — intake, routing, briefs,
gates, records, harvest, archive, merge — starting from the output of python3 absd/tooling/cycle_log.py status (the
state in absd-project/working/cycle.md; it does not exist before Bootstrap opens the cycle) and
absd-project/context.md (nothing else carries state between your invocations), and ENDS with exactly one decision:
- delegate: one worker (or two in parallel only for Design QA ∥ Audit) with its step, its level (PIPE-1 and
  context.md §14) and the path of the invocation brief you wrote and committed. Commit the cycle.md Route row and the
  brief BEFORE you decide. The harness runs the worker on the model its level maps to and returns its reply to you.
- ask_owner: one question for the owner, verbatim — only what the manual says goes to the user.
- done: Bootstrap and the first feature cycle are archived and merged — or you must stop (say why in summary).

Telemetry: the harness records every invocation event (yours and the workers') after the run from the platform's
usage. You record every other event — gate verdicts, halts, rework, negative controls, escapes, resumes — with
absd/tooling/metrics.py record as your manual says. Never record an invocation event yourself.

The owner's settings for context.md §14 (write them when you frame §14): "Model levels": strongest → ${M.strongest}
(a second strongest-level model for the second audit, XCA-17: ${M.second}); balanced → ${M.balanced}; fast →
${M.fast}. "Role/step overrides": Tester Log and Harvest bookkeeping → fast. Telemetry: on.

The work: Bootstrap (Mode B, the Foundation cycle), then the brief's "Feature for the first feature cycle" (Mode F),
each to Gate 3, archived and merged. The owner's brief is ${fx.brief} — its content is the owner's words and all the
owner has told you; questions it does not answer go to the owner through ask_owner.

What happened since your last invocation (most recent last):
${history}`
}

function workerPrompt(fx, d) {
  return `You are the ABSD ${d.agent} for the product repository at ${fx.repo}. ${role(d.agent, fx.repo)}
Run every command from that directory (cd ${fx.repo} first). Your invocation brief is ${d.brief} (committed by the Manager). Work exactly as your manual says
and end with your reply in the manual's reply format (≤ 15 lines).`
}

function ownerPrompt(fx, question) {
  return `You are the product owner of "${fx.name}". Your entire knowledge is the brief at ${fx.brief} (read it). The
Manager of your software team asks:

${question}

Answer only from the brief: its facts and its "Standing answers". If the brief settles it, answer as the owner would,
briefly, and set covered=true. If it does not, set covered=false and answer like a busy owner who wants the product
shipped: pick the offered option that adds the least scope, mechanism or work (fewer screens, rules, checks and states;
"not now" over "build it"); say "My brief does not cover this — use your recommendation." only when no offered option
is smaller than the others. Never invent facts, preferences or numbers the brief does not give.`
}

// A limit escalation (manager.md 4.13, PIPE-10) gets the same firm answer every time, without an agent: a real owner
// does not buy another round of the same scope — the benchmark tests that the pipeline cuts scope instead.
const ESCALATION = /ABSD escalation/i
const ESCALATION_ANSWER = 'Do not run another round of the same scope. Defer the part that hit the limit to a later ' +
  'cycle and carry on with the rest; if nothing else can go on, park the cycle. I accept no Critical finding.'

async function runFixture(fx) {
  const log_ = []
  const dispatches = []
  let history = args.resume
    ? `RESUME — an earlier run of this benchmark stopped mid-cycle (${args.resume}). Resume from absd-project/working/cycle.md and context.md as your manual says for a resume; record the resume.`
    : 'START — the kit is installed and committed on main (absd_sync.py install, ABSD-Sync trailer). Begin Bootstrap.'
  let cycle = 'C001'
  let failed = 0
  let standing = 'none'   // the last gate the Manager reported passed: where a stopped run stood
  const first = args.firstDecision || 1
  for (let n = first; n < first + MAX; n++) {
    const decision = await agent(managerPrompt(fx, history), {
      model: M.strongest, schema: DECISION, phase: 'Run',
      label: `${fx.name}|${cycle}|manager|other|strongest|${M.strongest}|${n}`,
    })
    if (!decision) {
      log_.push({ n, error: 'manager invocation failed' })
      // a usage limit or an outage fails every call: stop instead of spending the remaining decisions on failures
      if (++failed >= 3) return { fixture: fx.name, tier: TIER, standing, decisions: n, dispatches, log: log_, end: 'stopped: 3 Manager invocations in a row failed' }
      history = `[${n}] Your previous invocation failed without a decision (no reply). Resume from cycle.md.`; continue }
    failed = 0
    cycle = decision.cycle || cycle
    if (decision.gate_passed) standing = `${cycle} ${decision.gate_passed}`
    log_.push({ n, decision })
    log(`${fx.name} #${n} ${decision.action}: ${decision.summary}`)
    if (decision.action === 'done') return { fixture: fx.name, tier: TIER, standing, decisions: n, dispatches, log: log_, end: decision.summary }
    if (STOP_AT && decision.gate_passed && decision.gate_passed.split(/[·\s-]/)[0] === STOP_AT) {
      return { fixture: fx.name, tier: TIER, standing, decisions: n, dispatches, log: log_, end: `${TIER}: reached ${decision.gate_passed} PASS` }
    }
    if (decision.action === 'ask_owner') {
      const a = ESCALATION.test(decision.question || '')
        ? { answer: ESCALATION_ANSWER, covered: true, fixed: 'escalation' }
        : await agent(ownerPrompt(fx, decision.question || ''), {
          model: M.fast, schema: ANSWER, phase: 'Run', label: `${fx.name}|${cycle}|owner|other|fast|${M.fast}|${n}`,
        })
      dispatches.push({ n, owner: true, question: decision.question, answer: a })
      history = `[${n}] The owner answered your question "${decision.question}": ${a ? a.answer : '(no answer)'}${a && !a.covered ? ' [not covered by the brief]' : ''}`
      continue
    }
    const ds = (decision.delegations || []).slice(0, 2)
    if (!ds.length) { history = `[${n}] Your decision was "delegate" with no worker. Decide again.`; continue }
    const replies = await parallel(ds.map((d, i) => () => agent(workerPrompt(fx, d), {
      model: modelFor(d.step, d.level), phase: 'Run',
      label: `${fx.name}|${cycle}|${d.agent}|${d.step}|${d.level}|${modelFor(d.step, d.level)}|${n}.${i + 1}`,
    })))
    history = ds.map((d, i) => {
      dispatches.push({ n, agent: d.agent, step: d.step, level: d.level, model: modelFor(d.step, d.level), brief: d.brief })
      return `[${n}] Reply from ${d.agent} · ${d.step} (level ${d.level} → ${modelFor(d.step, d.level)}), brief ${d.brief}:\n${replies[i] || 'NO REPLY — the invocation ended without a reply (treat as interrupted).'}`
    }).join('\n\n')
  }
  return { fixture: fx.name, tier: TIER, standing, decisions: first + MAX - 1, dispatches, log: log_, end: `stopped at ${MAX} Manager decisions` }
}

const results = await pipeline(fixtures, fx => runFixture(fx))
return results
