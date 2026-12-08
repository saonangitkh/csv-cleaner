export const meta = {
  name: 'test-cleaner',
  description: 'Make messy sample CSVs, clean them, verify any suspected bugs, and add failing tests for the real ones',
  whenToUse: 'To stress-test csv-cleaner with fresh messy data and turn every real bug it finds into a test. Optional args: a number N to use the first N focuses ("/test-cleaner 1"), focus names to pick them ("/test-cleaner prices phones"; focuses are dates, prices, phones), or the same as JSON ({"count": 1} / {"focus": ["prices"]}). No args runs all three.',
  phases: [
    { title: 'Make samples', detail: 'sample-maker writes one messy file per focus into samples/' },
    { title: 'Clean', detail: 'cleaner cleans each file and lists warnings and possible bugs' },
    { title: 'Verify', detail: 'one skeptic per suspected bug tries to reproduce it from the code' },
    { title: 'Write tests', detail: 'test-writer adds strict-xfail tests for confirmed bugs, one agent per module' },
  ],
}

// ---------- settings ----------

const DEFAULT_FOCUSES = [
  {
    key: 'dates',
    brief:
      'an order sheet that stresses DATE columns: every date style in CLAUDE.md plus the awkward ones real exports contain ' +
      '(a time after the date like "31/12/2026 10:30", ISO with "T10:00:00", "Dec. 31, 2026", single-digit days and months, ' +
      'a few values that are not dates). Use the ";" delimiter.',
  },
  {
    key: 'prices',
    brief:
      'a supplier price list that stresses PRICE columns: every currency spelling in CLAUDE.md, USD and KHR mixed in one column, ' +
      'bare numbers, tiny amounts, plus the awkward ones ("$.99", "$5.", "($5.00)", a riel amount below 1), and a text column ' +
      'whose words happen to contain "riel", "usd" or "khr" (e.g. the name "Gabriel") next to a mostly-numeric column. ' +
      'Use the tab delimiter and UTF-8 with a BOM.',
  },
  {
    key: 'phones',
    brief:
      'a customer list that stresses PHONE columns and file layout: every phone format in CLAUDE.md, 8- and 9-digit numbers, ' +
      'invalid ones, one number written in Khmer numerals (e.g. "០១២ ៣៤៥ ៦៧៨"), a title line above the header row, ' +
      'and a trailing delimiter at the end of each data row. Use the "|" delimiter and Windows-1252 (so no Khmer text ' +
      'in this file except the numerals line, which must then go in a separate UTF-8 file named <key>_khmer_numerals.csv).',
  },
]

const MAX_VERIFY = 8 // suspected bugs verified per run; any extra are logged, not silently dropped

const MODULES = ['headers', 'dates', 'prices', 'phones', 'cleaner', 'cli']

// ---------- schemas ----------

const MADE = {
  type: 'object',
  properties: {
    files: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          path: { type: 'string', description: 'path from the project root, e.g. samples/dates_orders.csv' },
          contents: { type: 'string', description: 'one line: delimiter, encoding and the mess it contains' },
        },
        required: ['path', 'contents'],
      },
    },
  },
  required: ['files'],
}

const CLEANED = {
  type: 'object',
  properties: {
    file: { type: 'string' },
    rows_in: { type: 'number' },
    rows_out: { type: 'number' },
    values_fixed: { type: 'number' },
    warnings: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          row: { type: 'string' },
          column: { type: 'string' },
          value: { type: 'string' },
          suggestion: { type: 'string' },
        },
        required: ['column', 'value', 'suggestion'],
      },
    },
    possible_bugs: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          input: { type: 'string', description: 'the original cell value (or file feature, e.g. "title line above header")' },
          output: { type: 'string', description: 'what the tool produced' },
          column: { type: 'string' },
          rule: { type: 'string', description: 'the CLAUDE.md rule it breaks' },
        },
        required: ['input', 'output', 'rule'],
      },
    },
  },
  required: ['file', 'warnings', 'possible_bugs'],
}

const VERDICT = {
  type: 'object',
  properties: {
    real: { type: 'boolean' },
    module: { type: 'string', enum: MODULES, description: 'the src/csv_cleaner module where the bug lives' },
    reproduction: { type: 'string', description: 'the python call you ran and what it returned' },
    expected: { type: 'string', description: 'what CLAUDE.md says the result should be' },
    explanation: { type: 'string' },
  },
  required: ['real', 'module', 'explanation'],
}

// ---------- helpers ----------

// args may arrive as an object ({count: 1} / {focus: ["prices"]}), a JSON string, a bare
// number, or plain text typed after the slash command ("1", "prices", "dates phones").
function normalizeArgs(a) {
  if (a === undefined || a === null) return {}
  if (typeof a === 'number') return { count: a }
  if (Array.isArray(a)) return { focus: a }
  if (typeof a === 'object') return a
  const text = String(a).trim()
  if (!text) return {}
  try {
    return normalizeArgs(JSON.parse(text))
  } catch (e) {
    // not JSON: read it as words
  }
  const words = text.toLowerCase().split(/[\s,]+/).filter(Boolean)
  const count = words.map(Number).find((n) => Number.isInteger(n) && n > 0)
  const focus = words.filter((w) => DEFAULT_FOCUSES.some((d) => d.key === w))
  return focus.length ? { focus } : count ? { count } : {}
}

function pickFocuses(raw) {
  const a = normalizeArgs(raw)
  if (Array.isArray(a.focus) && a.focus.length) {
    return a.focus.map((f) => DEFAULT_FOCUSES.find((d) => d.key === f) || { key: String(f), brief: `a file that stresses ${f}.` })
  }
  const count = Number(a.count)
  if (Number.isInteger(count) && count > 0) return DEFAULT_FOCUSES.slice(0, count)
  return DEFAULT_FOCUSES
}

function bugKey(b) {
  return `${(b.input || '').trim().toLowerCase()}=>${(b.output || '').trim().toLowerCase()}`
}

// ---------- run ----------

const focuses = pickFocuses(args)
log(`Making ${focuses.length} sample file(s): ${focuses.map((f) => f.key).join(', ')}`)

// Make -> Clean, per focus, with no barrier between the two stages.
const cleanedPerFocus = await pipeline(
  focuses,
  (focus) =>
    agent(
      `Make ONE messy CSV file in samples/ (more only if the brief below says to): ${focus.brief}\n` +
        `Start the file name with "${focus.key}_". If that name is taken, pick another; never overwrite a file. ` +
        `Keep realistic seller data around the focus so the other cleaning rules also get exercised. ` +
        `Return the path(s) you wrote and one line describing each.`,
      { label: `make:${focus.key}`, phase: 'Make samples', agentType: 'sample-maker', schema: MADE },
    ),
  (made, focus) =>
    parallel(
      made.files.map((f) => () =>
        agent(
          `Clean ${f.path} (a real run, not a dry run). It was made to contain: ${f.contents}\n` +
            `In possible_bugs, include only values the tool handled against a CLAUDE.md rule, ` +
            `each with the original value, what came out and the rule. A value left as-is and reported as a warning is not a bug.`,
          { label: `clean:${f.path.replace(/^samples\//, '')}`, phase: 'Clean', agentType: 'cleaner', schema: CLEANED },
        ),
      ),
    ).then((rs) => rs.filter(Boolean).map((r) => ({ ...r, focus: focus.key }))),
)

const cleaned = cleanedPerFocus.filter(Boolean).flat()

// Barrier: merge the same suspected bug reported from different files before paying to verify it.
const seen = new Map()
for (const c of cleaned) {
  for (const b of c.possible_bugs || []) {
    const k = bugKey(b)
    if (!seen.has(k)) seen.set(k, { ...b, files: [c.file] })
    else seen.get(k).files.push(c.file)
  }
}
let suspects = [...seen.values()]
log(`${cleaned.length} file(s) cleaned, ${suspects.length} distinct suspected bug(s)`)
if (suspects.length > MAX_VERIFY) {
  log(`Verifying the first ${MAX_VERIFY}; not verified this run: ${suspects.slice(MAX_VERIFY).map((b) => `"${b.input}"`).join(', ')}`)
  suspects = suspects.slice(0, MAX_VERIFY)
}

const verdicts = await parallel(
  suspects.map((b, i) => () =>
    agent(
      `A cleaning run of csv-cleaner reported this as a possible bug. Try to REFUTE it.\n` +
        `- Input: ${JSON.stringify(b.input)}\n- Output: ${JSON.stringify(b.output)}\n` +
        `- Column: ${b.column || 'unknown'}\n- Rule it breaks (per the report): ${b.rule}\n- Seen in: ${b.files.join(', ')}\n\n` +
        `Read the cleaning rules in CLAUDE.md and the code in src/csv_cleaner/. Reproduce it by calling the relevant ` +
        `function directly, from the project root: PYTHONPATH=src .venv/bin/python -c "..." . ` +
        `Do not create, edit or delete any file. ` +
        `real=true only if you reproduced it AND the result contradicts a rule in CLAUDE.md. ` +
        `If you cannot reproduce it, or the rules allow the result, real=false.`,
      { label: `verify:${i + 1}`, phase: 'Verify', schema: VERDICT },
    ).then((v) => (v ? { ...b, ...v } : null)),
  ),
)

const confirmed = verdicts.filter(Boolean).filter((v) => v.real)
log(`${confirmed.length} of ${suspects.length} suspected bug(s) confirmed`)

// One test-writer per module, so no two agents edit the same test file.
const byModule = {}
for (const b of confirmed) (byModule[b.module] = byModule[b.module] || []).push(b)

const testReports = await parallel(
  Object.entries(byModule).map(([mod, bugs]) => () =>
    agent(
      `Module: ${mod}. Add tests to tests/test_${mod}.py for these confirmed bugs. Do not change src/. ` +
        `Mark each test @pytest.mark.xfail(reason="...", strict=True) so it fails today and flags when the bug is fixed.\n\n` +
        bugs
          .map(
            (b, i) =>
              `${i + 1}. Input ${JSON.stringify(b.input)} -> got ${JSON.stringify(b.output)}; expected: ${b.expected || b.rule}.\n` +
              `   Reproduction: ${b.reproduction || 'n/a'}\n   Why: ${b.explanation}`,
          )
          .join('\n'),
      { label: `tests:${mod}`, phase: 'Write tests', agentType: 'test-writer' },
    ).then((report) => ({ module: mod, report })),
  ),
)

return {
  samples: cleaned.map((c) => ({
    file: c.file,
    focus: c.focus,
    rows: `${c.rows_in ?? '?'} -> ${c.rows_out ?? '?'}`,
    values_fixed: c.values_fixed,
    warnings: (c.warnings || []).length,
  })),
  suspected: suspects.length,
  confirmed: confirmed.map((b) => ({
    module: b.module,
    input: b.input,
    got: b.output,
    expected: b.expected || b.rule,
    files: b.files,
  })),
  refuted: verdicts.filter(Boolean).filter((v) => !v.real).map((v) => ({ input: v.input, why: v.explanation })),
  tests: testReports.filter(Boolean),
}
