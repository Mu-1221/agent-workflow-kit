'use strict';

const fs = require('node:fs');

function key(row) {
  const fields = ['scope', 'id', 'step'];
  if (!row || !fields.every(k => typeof row[k] === 'string' && row[k].trim())) {
    throw new TypeError('Each row needs a non-empty scope, id and step');
  }
  return JSON.stringify(fields.map(k => row[k]));
}

// Both lists must cover the same closed batch. Retries belong in a separate
// attempt log. A receipt here represents one committed result.
function reconcile({ expected, receipts }) {
  if (!Array.isArray(expected) || !expected.length || !Array.isArray(receipts)) {
    throw new TypeError('Expected a non-empty expected array and a receipts array');
  }
  const jobs = new Map();
  const seen = new Set();
  const issues = [];
  for (const job of expected) {
    const k = key(job);
    if (jobs.has(k)) throw new TypeError('Duplicate expected key');
    if (typeof job.version !== 'string' || !job.version.trim()) {
      throw new TypeError('Expected version is required');
    }
    jobs.set(k, job);
  }
  for (const receipt of receipts) {
    const k = key(receipt);
    const job = jobs.get(k);
    const report = reason => issues.push({ key: JSON.parse(k), reason });
    if (seen.has(k)) report('duplicate');
    seen.add(k);
    if (!job) {
      report('unexpected');
      continue;
    }
    if (job.version !== receipt.version) report('version-mismatch');
    if (receipt.status !== 'accepted') report('not-accepted');
    if (typeof receipt.evidence !== 'string' || !receipt.evidence.trim()) report('missing-evidence');
  }
  for (const k of jobs.keys()) {
    if (!seen.has(k)) issues.push({ key: JSON.parse(k), reason: 'missing' });
  }
  return { ok: !issues.length, expected: jobs.size, received: receipts.length, issues };
}

module.exports = { reconcile };
if (require.main === module) {
  try {
    const input = fs.readFileSync(process.argv[2] || 0, 'utf8').replace(/^\uFEFF/, '');
    const result = reconcile(JSON.parse(input));
    console.log(JSON.stringify(result, null, 2));
    process.exitCode = result.ok ? 0 : 1;
  } catch (error) {
    console.error(error.message);
    process.exitCode = 2;
  }
}
