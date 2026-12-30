import {execFileSync} from 'node:child_process';
import {mkdtempSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
const dir=mkdtempSync(join(tmpdir(),'errors-fixture-'));
try {
  const env={...process.env,DSH_ERRORS_LEDGER:join(dir,'errors.jsonl')};
  const file=fileURLToPath(new URL('./tools/errors-ledger.js',import.meta.url));
  const add=(...args)=>JSON.parse(execFileSync(process.execPath,[file,'add','fixture',...args],{env,encoding:'utf8'}));
  assert.equal(add('--job','a').次数,1);
  assert.equal(add('--job=a').次数,1);
  assert.equal(add('--job','b').次数,2);
  assert.equal(add('--job','a').次数,2);
  assert.equal(add('--job','c').次数,3);
  assert.equal(add().次数,4);
  console.log('job dedup passed');
} finally {rmSync(dir,{recursive:true,force:true});}
