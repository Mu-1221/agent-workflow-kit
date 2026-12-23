'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const { reconcile } = require('../tools/reconcile-events');
const job = { scope: 'demo', id: '42', step: 'verify', version: '1' };
const ok = { ...job, status: 'accepted', evidence: 'report/42' };
const check = receipts => reconcile({ expected: [job], receipts });

for (const [label, receipts, reasons] of [
  ['one confirmed result', [ok], []],
  ['worker absent', [], ['missing']],
  ['replay', [ok, ok], ['duplicate']],
  ['wrong scope', [{ ...ok, scope: 'second' }], ['unexpected', 'missing']],
  ['wrong step', [{ ...ok, step: 'run' }], ['unexpected', 'missing']],
  ['changed version', [{ ...ok, version: '2' }], ['version-mismatch']],
  ['exit zero only', [{ ...ok, status: 'returned', exitCode: 0 }], ['not-accepted']],
  ['blank evidence', [{ ...ok, evidence: ' ' }], ['missing-evidence']],
]) {
  test(label, () => {
    const result = check(receipts);
    assert.equal(result.ok, !reasons.length);
    assert.deepEqual(result.issues.map(x => x.reason), reasons);
  });
}
test('reject ambiguous input', () => {
  for (const expected of [[], [job, job], [{}], [{ ...job, version: null }]]) {
    assert.throws(() => reconcile({ expected, receipts: [] }), TypeError);
  }
});
test('order independent across scopes', () => {
  const other = { ...job, scope: 'second' };
  assert.ok(reconcile({ expected: [job, other], receipts: [{ ...ok, ...other }, ok] }).ok);
});
