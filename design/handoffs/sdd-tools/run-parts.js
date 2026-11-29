export const meta = {
  name: 'quviz-run-parts',
  description: 'Execute plan parts task-by-task in their worktrees: implement -> review -> fix loop (<=5 rounds)',
  phases: [
    { title: 'Part A' }, { title: 'Part B' }, { title: 'Part C' }, { title: 'Part D' }, { title: 'Part E' },
  ],
}

// Reusable SDD orchestration (first used for the 2026-09-25 Pages/textbook milestone, generalised for M2).
// args: { ws?, wsPosix?, node?, title?, branch?, partBranches?, contracts?, spec?, physicsPages?, physicsDir?,
//         parts: [{ key, wt, wtPosix, plan, base, rulings, integration?, tasks: [{ id, model, reviewModel?, special?, extra? }] }] }
// Every milestone-specific value has an args override; the defaults reproduce the 2026-09-25 run.
// Briefs are read from <ws>/briefs/task-<ID>-brief.md; reports go to <ws>/reports/. The C15_PAGES /
// 'physics-review' special case is textbook-specific. The SKILL path and the TRAILER session URL are
// from the session that wrote this file: update both for a new session.
const ROOT = 'C:\\Users\\SchrodingerFeiFei\\Documents\\GitHub\\QuViz'
const WS = (args && args.ws) || (ROOT + '\\.superpowers\\sdd\\2026-09-25-contracts') // pass args.ws for a new plan
const WSP = (args && args.wsPosix) || '/c/Users/SchrodingerFeiFei/Documents/GitHub/QuViz/.superpowers/sdd/2026-09-25-contracts'
const SKILL = 'C:/Users/SchrodingerFeiFei/.claude/plugins/cache/claude-plugins-official/superpowers/6.4.1/skills/subagent-driven-development'
const NODE = (args && args.node) || '/c/Users/SchrodingerFeiFei/.cache/quviz/node-v22.22.2-win-x64' // portable Node 22.22.2 (engine-strict)
const TRAILER = 'Claude-Session: https://claude.ai/code/session_01E44DEzsc7Av26fc7nZ5rSo'
const TITLE = (args && args.title) || 'Pages textbook + Weather-Lab lab'
const BRANCH = (args && args.branch) || 'feat/pages-textbook-lab'
const PART_BRANCHES = (args && args.partBranches) || 'feat/pages-part-a, feat/pages-part-b, feat/pages-part-c'
const CONTRACTS = (args && args.contracts) || (ROOT + '\\design\\plans\\2026-09-25-contracts.md')
const SPEC = (args && args.spec) || (ROOT + '\\design\\specs\\2026-09-25-pages-textbook-lab-design.md')
const PHYS_DIR = (args && args.physicsDir) || 'docs/textbook'

const IMPL = {
  type: 'object',
  properties: {
    status: { type: 'string', enum: ['DONE', 'DONE_WITH_CONCERNS', 'BLOCKED', 'NEEDS_CONTEXT'] },
    head: { type: 'string', description: 'full SHA of HEAD in the worktree after your commits (git rev-parse HEAD)' },
    commits: { type: 'array', items: { type: 'string' } },
    tests: { type: 'string', description: 'one-line test summary' },
    concerns: { type: 'array', items: { type: 'string' } },
    report_file: { type: 'string' },
  },
  required: ['status', 'head', 'commits', 'tests', 'concerns', 'report_file'],
}
const FINDING = { type: 'object', properties: {
  severity: { type: 'string', enum: ['critical', 'important', 'minor'] },
  where: { type: 'string' }, text: { type: 'string' } }, required: ['severity', 'where', 'text'] }
const REVIEW = {
  type: 'object',
  properties: {
    spec_compliant: { type: 'boolean' },
    quality_approved: { type: 'boolean' },
    spec_issues: { type: 'array', items: { type: 'string' } },
    findings: { type: 'array', items: FINDING },
    cannot_verify: { type: 'array', items: { type: 'string' } },
    report_markdown: { type: 'string', description: 'the full review report in the template output format' },
  },
  required: ['spec_compliant', 'quality_approved', 'spec_issues', 'findings', 'cannot_verify', 'report_markdown'],
}
const REREVIEW = {
  type: 'object',
  properties: {
    verdicts: { type: 'array', items: { type: 'object', properties: { finding: { type: 'string' }, addressed: { type: 'boolean' }, evidence: { type: 'string' } }, required: ['finding', 'addressed', 'evidence'] } },
    new_breakage: { type: 'array', items: FINDING },
    out_of_scope: { type: 'array', items: { type: 'string' } },
  },
  required: ['verdicts', 'new_breakage', 'out_of_scope'],
}

function env(p) {
  if (p.integration) {
    return `## Workspace rules (integration mode, non-negotiable)
- You work in the MAIN checkout ${p.wt} (POSIX ${p.wtPosix}) on branch ${BRANCH}. Merging the named part branches (${PART_BRANCHES}) INTO this branch is allowed when your brief says so; never merge into master, never push, never rebase or rewrite published history, never touch other worktrees' files (../QuViz-wt-*), never delete branches or worktrees.
- Bash: begin every command with \`cd ${p.wtPosix} && \`; node/npm commands also need \`export PATH="${NODE}:$PATH" && \` (portable Node 22.22.2). The main checkout's web/node_modules was installed with the machine's Node 24 earlier; if \`npm --prefix web run test\` fails for an environment reason, run \`npm --prefix web ci --no-audit --no-fund\` with the portable Node first.
- Python: \`uv run --locked ...\`; if the .venv is stale after a merge, run \`uv sync --locked --all-groups\` first.
- Gates (CLAUDE.md): Python changes → ruff check, ruff format --check, mypy, \`uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q\` (>=85%); web changes → \`npm --prefix web run test\` and \`npm --prefix web run typecheck\`; docs → \`uv run --locked --group docs mkdocs build --strict\` + reference/openapi --check. \`npm --prefix web run test:fullstack\` IS allowed in integration mode (only one integration agent runs at a time); \`test:visual\` is not (Linux-only).
- Never skip tests or weaken gates; zero-skip and xfail_strict hold. Commits/merge commits end with a blank line + "${TRAILER}".
- Binding cross-part contracts: ${CONTRACTS} (final "Amendments" section overrides plan text). Spec: ${SPEC}. Controller ledger with all rulings: ${WS}\\progress.md.
- Controller rulings for this step: ${p.rulings || 'none'}`
  }
  return `## Workspace rules (non-negotiable)
- You work ONLY in the git worktree ${p.wt} (POSIX path ${p.wtPosix}), branch of Part ${p.key}. Use absolute paths under it for Read/Edit/Write. NEVER edit files in the main checkout ${ROOT}\\ — the only files you may write outside the worktree are your report file and scratch files under ${WS}.
- Bash: begin EVERY command with \`cd ${p.wtPosix} && \`. For any node/npm/npx command also prefix \`export PATH="${NODE}:$PATH" && \` (portable Node 22.22.2, the repo's pinned version; the machine's global Node 24.14.1 fails engine-strict). \`npm --prefix web run <script>\` works from the worktree root; direct vitest/tsc/vite-node invocations must run with cwd web/ (\`cd ${p.wtPosix}/web && npm exec --no -- vitest run src/x.test.ts\`).
- Python: \`uv run --locked ...\` from the worktree root (it has its own .venv).
- Pre-commit gates (CLAUDE.md): a commit touching src/, tests/ or scripts/ first runs \`uv run --locked ruff check .\`, \`uv run --locked ruff format --check .\`, \`uv run --locked mypy\`, \`uv run --locked --group docs pytest --cov=quviz --cov-report=term-missing -q\` (>=85%); a commit touching web/ first runs \`npm --prefix web run test\` and \`npm --prefix web run typecheck\`; a commit touching docs/ or mkdocs.yml runs \`uv run --locked --group docs mkdocs build --strict\` (plus the reference/openapi --check scripts when relevant). While iterating run only focused tests.
- Do NOT run \`npm run test:fullstack\` or \`npm run test:visual\` in this round (fixed ports collide across parallel worktrees; visual is Linux-only). If your task says to run them, do everything else, and state in your report "fullstack/visual deferred to post-merge integration" with the exact command that must be run later.
- Never skip tests, never weaken a gate to get green, never use --no-verify. Zero-skip policy and xfail_strict hold.
- Commit messages: conventional style; end with a blank line then "${TRAILER}" (use a second -m flag). Do not push, merge, rebase, or touch other branches/worktrees.
- Binding cross-part contracts: ${CONTRACTS} — its final "Amendments" section overrides plan text. Spec (authority): ${SPEC}.
- Controller rulings for Part ${p.key} (override the plan where they conflict): ${p.rulings || 'none'}`
}

function implPrompt(p, t, extra) {
  return `You are implementing Task ${t.id} of Part ${p.key} of the QuViz "${TITLE}" plan.

## Task description
Read your task brief first — it is your requirements, with the exact values to use verbatim (it also carries the part's Global Constraints and Review Focus, which bind you): ${WS}\\briefs\\task-${t.id}-brief.md
Earlier tasks of this part are already committed in the worktree (git log shows them); build on them. If the brief's line numbers are stale because earlier tasks edited a file, locate the code by content.

${env(p)}
${extra || ''}

## Your job
1. Implement exactly what the task specifies (TDD where the brief says: write the failing test, run it, SEE it fail for the expected reason, implement, see it pass).
2. Verify, run the pre-commit gates, commit.
3. Self-review your diff (completeness, quality, YAGNI, tests verify real behaviour, pristine output). Fix what you find.
4. If something is unclear, contradictory or impossible: decide the smallest reasonable interpretation consistent with the spec and contracts, and record it under "Deviations" in the report; if you truly cannot proceed, return BLOCKED with specifics.
You do not dispatch subagents — do all work yourself; never spawn a reviewer.

## Report
Write the full report to ${WS}\\reports\\task-${t.id}-report.md: what you implemented; TDD evidence (RED: command + failing output + why expected; GREEN: command + passing output); gates run with their summary lines; files changed; deviations; self-review findings; concerns.
Then return the structured result (status, head = \`git rev-parse HEAD\` in the worktree, commits as "sha7 subject", one-line tests, concerns, report_file).`
}

function reviewPrompt(p, t, base, head, pkg) {
  return `You are reviewing one task's implementation (Task ${t.id}, Part ${p.key}): first whether it matches its requirements, then whether it is well-built. Task-scoped gate, not a merge review.

## What was requested
Read the task brief: ${WS}\\briefs\\task-${t.id}-brief.md — the "Global Constraints" and "Review Focus" sections at its top bind this task. The binding cross-part contracts are ${CONTRACTS} (the final "Amendments" section overrides plan text). Controller rulings for this part: ${p.rulings || 'none'}.
${t.reviewExtra || ''}

## What the implementer claims
Read the implementer's report: ${WS}\\reports\\task-${t.id}-report.md — treat it as unverified claims.

## Diff under review
Base ${base}, head ${head}, worktree ${p.wt}. First generate the review package (read-only on the checkout):
\`cd ${p.wtPosix} && bash "${SKILL}/scripts/review-package" "${ROOT}/${p.plan.replace(/\\/g, '/')}" ${base} ${head} "${pkg}"\`
then read ${pkg} once. Do not crawl the codebase; inspect code outside the diff only to evaluate a concrete named risk (one focused check per risk; name risk and check). Do not mutate the worktree, index, HEAD or branches.

## Tests
The implementer ran the tests; do not re-run suites. Run a focused test only for a specific doubt (from ${p.wtPosix}; node commands need \`export PATH="${NODE}:$PATH"\`, vitest from cwd web/). Noise/warnings in reported output are findings. Missing TDD evidence where the brief required TDD is a finding.

## Part 1: Spec compliance — Missing / Extra / Misunderstood, with file:line. Items you cannot verify from the diff go to cannot_verify.
## Part 2: Quality — separation of concerns, error handling, DRY, edge cases, tests verify real behaviour (not mocks), structure per plan, file growth. Plan-mandated defects (test that asserts nothing, duplicated logic) are Important, labeled plan-mandated.
Calibration: Critical = broken/unsafe; Important = cannot be trusted until fixed (incorrect/fragile behaviour, missed requirement, gate weakened, maintainability damage you'd block a merge over); Minor = polish. Acknowledge strengths.
You do not dispatch subagents. Return the structured verdicts; put the full report (template format: Spec Compliance / Strengths / Issues Critical-Important-Minor / Assessment) in report_markdown.`
}

function fixPrompt(p, t, open, round, fresh) {
  const findings = open.map(f => `- [${f.severity}] ${f.where}: ${f.text}`).join('\n')
  return `${fresh ? `A prior implementer attempted Task ${t.id} and ${round - 1} fix round(s) did not close the review findings; you own it now. Read the report file for what was tried.` : `You are fixing review findings for Task ${t.id} (fix round ${round}).`}
Task brief: ${WS}\\briefs\\task-${t.id}-brief.md . Report file (append your fix report at the end): ${WS}\\reports\\task-${t.id}-report.md

## Open findings (verbatim)
${findings}

${env(p)}

Fix every finding that is real (verify each against the code first; if a finding is wrong, say so with evidence in the fix report instead of changing code). Re-run the tests covering the amended code (name them), run the pre-commit gates, commit. Append a fix report: what changed per finding, covering tests, the commands and their output. You do not dispatch subagents. Return the structured result (head = new HEAD SHA).`
}

function rereviewPrompt(p, t, open, fixBase, head, pkg) {
  const findings = open.map(f => `- [${f.severity}] ${f.where}: ${f.text}`).join('\n')
  return `You are re-reviewing one fix round for Task ${t.id} (Part ${p.key}). Verdict each finding and inspect the fix diff — nothing else.
Task brief: ${WS}\\briefs\\task-${t.id}-brief.md . Implementer report with appended fix report: ${WS}\\reports\\task-${t.id}-report.md
## Findings under verification
${findings}
## The fix
Fix base ${fixBase}, head ${head}. Generate the package (read-only): \`cd ${p.wtPosix} && bash "${SKILL}/scripts/review-package" "${ROOT}/${p.plan.replace(/\\/g, '/')}" ${fixBase} ${head} "${pkg}"\` and read ${pkg} once.
Scope: the findings and the fix diff. "Attempted" is not addressed — the defect must no longer exist (cite file:line). Report new Critical/Important breakage introduced by the fix. Issues outside the fix diff go to out_of_scope (non-blocking). Confirm the fix report names covering tests and shows output; do not re-run suites. Do not mutate the checkout. You do not dispatch subagents.`
}

function blocking(review) {
  if (!review) return [{ severity: 'critical', where: 'review', text: 'reviewer returned no result' }]
  const out = review.findings.filter(f => f.severity !== 'minor')
  for (const s of review.spec_issues || []) out.push({ severity: 'important', where: 'spec', text: s })
  return out
}

const C15_PAGES = (args && args.physicsPages) || ['00-how-to-use.md', '01-wavefunction.md', '02-hydrogen-levels.md', '03-radial-nodes.md', '04-real-complex.md', '05-electron-cloud.md', '06-isosurface.md', '07-phase-slices.md', '08-probability-current.md', '09-superposition-time.md', '10-experiment.md', '11-symmetry-hybridization.md', 'appendix-a-misconceptions.md', 'appendix-b-notation-units.md']
const PHYS = { type: 'object', properties: { page: { type: 'string' }, no_findings: { type: 'boolean' }, p1: { type: 'number' }, p2: { type: 'number' }, p3: { type: 'number' }, report_file: { type: 'string' } }, required: ['page', 'no_findings', 'p1', 'p2', 'p3', 'report_file'] }

function physicsReviewerPrompt(p, page, t, reverify) {
  return `You are an independent adversarial physics reviewer (Task ${t.id}). Your instructions are the prompt text block inside "Step 2: Dispatch one reviewer per page" of ${WS}\\briefs\\task-${t.id}-brief.md: follow it verbatim, filling {PAGE}=${page} and {SPEC}/{SOURCES} from that page's row of the table just above it. IMPORTANT substitution: the textbook pages exist ONLY in the worktree ${p.wt} — wherever the prompt says the repository is C:\\Users\\SchrodingerFeiFei\\Documents\\GitHub\\QuViz, use ${p.wt} instead (cd ${p.wtPosix} for commands). The recompute kit is in "Step 1" of the same brief. Read-only: do not edit, create or delete any file except your report file. You did not write this page; find errors, do not approve.
${reverify ? `RE-VERIFICATION ROUND: ${reverify}` : ''}
Write your full report (the prompt's Report format: NO FINDINGS + what you checked, or one block per finding) to ${WS}\\c15\\${reverify ? 'reverify' : 'review'}-${page.replace(/\.md$/, '')}.md and return the structured summary.`
}

async function runPhysicsReview(p, t, base) {
  const phase = `Part ${p.key}`
  const kit = await agent(`Task ${t.id} Step 1 only. Read ${WS}\\briefs\\task-${t.id}-brief.md. In the worktree ${p.wtPosix} run the Step 1 recompute kit exactly as written (bash; add python -B), compare every output with the expected text, and create the directory ${WS}\\c15. Edit no repo file. Return ok=true only if every output matches exactly; otherwise list the mismatches.\n${env(p)}`, { label: `c15-kit`, phase, model: 'sonnet', schema: { type: 'object', properties: { ok: { type: 'boolean' }, mismatches: { type: 'array', items: { type: 'string' } } }, required: ['ok', 'mismatches'] } })
  if (!kit || !kit.ok) return { id: t.id, status: 'blocked', base, head: base, detail: kit ? kit.mismatches : ['kit agent died'] }
  const reviews = await parallel(C15_PAGES.map(page => () => agent(physicsReviewerPrompt(p, page, t, null), { label: `phys:${page}`, phase, model: 'opus', schema: PHYS })))
  log(`${t.id}: ${reviews.filter(Boolean).length}/${C15_PAGES.length} physics reviews; P1=${reviews.filter(Boolean).reduce((a, r) => a + r.p1, 0)} P2=${reviews.filter(Boolean).reduce((a, r) => a + r.p2, 0)} P3=${reviews.filter(Boolean).reduce((a, r) => a + r.p3, 0)}`)
  const missing = C15_PAGES.filter((pg, i) => !reviews[i])
  let head = base
  for (let pass = 1; pass <= 3; pass++) {
    const fix = await agent(implPrompt(p, t, `\n## How Task ${t.id} runs in this session\nStep 1 (kit) already passed. Step 2 is done: the controller dispatched one fresh independent reviewer per page; their reports are the files ${WS}\\c15\\review-*.md${pass > 1 ? ` and the re-verification reports ${WS}\\c15\\reverify-*.md (pass ${pass - 1})` : ''}.${missing.length ? ` Reviews missing (reviewer died): ${missing.join(', ')} — record them as "not reviewed" in the record; do not review them yourself.` : ''} You now perform Steps 3–6 and 8 (adjudicate every finding with reproduced evidence, pin, fix, gate, commit) and write the Step 9 review record (one row per page) into your report file. Do NOT dispatch reviewers and do NOT review pages yourself as a substitute for Step 2/7 — the controller runs Step 7 (re-verification) after you return. ${pass > 1 ? 'This is a follow-up pass: address the re-verification reports (unresolved fixes, disputed refutations, new P1/P2 findings) through Steps 3–6 again, and update the record.' : ''} Return head = HEAD after your commit (or the unchanged HEAD if nothing needed fixing).`), { label: `c15-adjudicate${pass}`, phase, model: 'opus', schema: IMPL })
    if (!fix) return { id: t.id, status: 'blocked', base, head, detail: ['adjudicator died'] }
    const fixedHead = fix.head
    if (fixedHead === head && pass > 1) break
    const changed = fixedHead !== head
    head = fixedHead
    if (!changed) break
    // Step 7: re-verify every page whose file changed since base
    const rever = await parallel(C15_PAGES.map(page => () => agent(physicsReviewerPrompt(p, page, t, `First run \`cd ${p.wtPosix} && git diff --quiet ${base} ${head} -- ${PHYS_DIR}/${page}\`; if it exits 0 the page did not change: write a one-line report "UNCHANGED" and return no_findings=true with zero counts. Otherwise: your earlier report is ${WS}\\c15\\review-${page.replace(/\.md$/, '')}.md (a different reviewer may have written it — treat it as the earlier findings); the dispositions are in the review record inside ${WS}\\reports\\task-${t.id}-report.md; the applied corrections are \`git diff ${base} ${head} -- ${PHYS_DIR}/${page}\`. Append the Step 7 re-verification text from the brief to your instructions: confirm each fixed finding is resolved, say whether each refutation convinces you, review every changed line with the same rigour, report new findings in the same format. Set no_findings=true only if all fixes resolve, all refutations convince you and there are no new P1/P2 findings.`), { label: `reverify:${page}`, phase, model: 'opus', schema: PHYS })))
    const bad = rever.filter(r => r && !r.no_findings)
    log(`${t.id}: re-verification pass ${pass}: ${bad.length} page(s) still disputed`)
    if (!bad.length) break
  }
  const pkg = `${WSP}/review-${t.id}-r0.diff`
  if (head === base) return { id: t.id, status: 'complete', base, head, rounds: 0, open: [], minors: [], cannot_verify: [], concerns: ['no fixes needed'] }
  const review = await agent(reviewPrompt(p, t, base, head, pkg), { label: `review:${t.id}`, phase, model: 'opus', schema: REVIEW })
  return { id: t.id, status: blocking(review).length ? 'parked' : 'complete', base, head, rounds: 0, open: blocking(review), minors: review ? review.findings.filter(f => f.severity === 'minor').map(f => `${f.where}: ${f.text}`) : [], cannot_verify: review ? review.cannot_verify : [], concerns: [] }
}

async function runTask(p, t, base) {
  if (t.special === 'physics-review') return runPhysicsReview(p, t, base)
  const phase = `Part ${p.key}`
  let impl = await agent(implPrompt(p, t, t.extra), { label: `impl:${t.id}`, phase, model: t.model, schema: IMPL })
  if (!impl || impl.status === 'BLOCKED' || impl.status === 'NEEDS_CONTEXT') {
    const why = impl ? `The previous implementer returned ${impl.status}: ${impl.concerns.join(' | ')}` : 'The previous implementer died without a result.'
    log(`${t.id}: ${impl ? impl.status : 'no result'} -> re-dispatch on opus`)
    impl = await agent(implPrompt(p, t, `\n## Escalation\n${why}\nRead ${WS}\\reports\\task-${t.id}-report.md if it exists. Resolve the blocker with the smallest change consistent with the spec/contracts (record it under Deviations). Only return BLOCKED if every path forward is a guess.`), { label: `impl2:${t.id}`, phase, model: 'opus', schema: IMPL })
    if (!impl || impl.status === 'BLOCKED' || impl.status === 'NEEDS_CONTEXT') {
      return { id: t.id, status: 'blocked', base, head: base, detail: impl ? impl.concerns : ['no result'] }
    }
  }
  let head = impl.head
  const pkg0 = `${WSP}/review-${t.id}-r0.diff`
  const review = await agent(reviewPrompt(p, t, base, head, pkg0), { label: `review:${t.id}`, phase, model: t.reviewModel || 'opus', schema: REVIEW })
  let open = blocking(review)
  const minors = (review ? review.findings.filter(f => f.severity === 'minor').map(f => `${f.where}: ${f.text}`) : [])
  let round = 0
  let fixBase = head
  while (open.length && round < 5) {
    round++
    const fresh = round >= 4
    const fix = await agent(fixPrompt(p, t, open, round, fresh), { label: `fix${round}:${t.id}`, phase, model: fresh ? 'opus' : t.model, schema: IMPL })
    if (!fix) { log(`${t.id}: fix round ${round} returned nothing`); continue }
    head = fix.head
    const pkg = `${WSP}/review-${t.id}-r${round}.diff`
    let rr
    if (head === fixBase) {
      log(`${t.id}: fix round ${round} made no commit (rebuttal?)`)
      const findings = open.map(f => `- [${f.severity}] ${f.where}: ${f.text}`).join('\n')
      rr = await agent(`You are re-reviewing fix round ${round} of Task ${t.id} (Part ${p.key}). The implementer made NO new commit; the end of the report file ${WS}\\reports\\task-${t.id}-report.md holds its fix report, which should argue (with evidence) why each finding below is invalid or already satisfied. Task brief: ${WS}\\briefs\\task-${t.id}-brief.md. Worktree ${p.wt} at ${head} (read-only; inspect the specific code cited).\n## Findings\n${findings}\nFor each finding (in order) set addressed=true only if the rebuttal is correct on the evidence (cite file:line); otherwise addressed=false. new_breakage must be empty. You do not dispatch subagents.`, { label: `rebuttal${round}:${t.id}`, phase, model: t.reviewModel || 'opus', schema: REREVIEW })
    } else {
      rr = await agent(rereviewPrompt(p, t, open, fixBase, head, pkg), { label: `rereview${round}:${t.id}`, phase, model: t.reviewModel || 'opus', schema: REREVIEW })
    }
    if (rr) {
      const stillOpen = open.filter((f, i) => { const v = rr.verdicts[i]; return !(v && v.addressed) })
      open = stillOpen.concat(rr.new_breakage.filter(f => f.severity !== 'minor'))
      minors.push(...rr.out_of_scope, ...rr.new_breakage.filter(f => f.severity === 'minor').map(f => `${f.where}: ${f.text}`))
    }
    fixBase = head
    log(`${t.id}: fix round ${round}/5 -> ${open.length} open`)
  }
  return { id: t.id, status: open.length ? 'parked' : 'complete', base, head, rounds: round, open, minors, cannot_verify: review ? review.cannot_verify : [], concerns: impl.concerns }
}

async function runPart(p) {
  let base = p.base
  const results = []
  for (const t of p.tasks) {
    const r = await runTask(p, t, base)
    results.push(r)
    log(`${t.id}: ${r.status} (${r.rounds || 0} fix rounds) ${String(r.base).slice(0, 7)}..${String(r.head).slice(0, 7)}`)
    if (r.status === 'blocked' || (r.status === 'parked' && r.open.some(f => f.severity === 'critical'))) {
      log(`Part ${p.key} stopped at ${t.id}`)
      break
    }
    base = r.head
  }
  return { part: p.key, results }
}

return await parallel(args.parts.map(p => () => runPart(p)))
