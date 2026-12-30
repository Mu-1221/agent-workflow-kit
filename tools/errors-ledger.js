#!/usr/bin/env node
/**
 * errors-ledger —— 错误结构化台账：让「同一现象第 3 次」能被脚本判出来并生成转会任务，不再靠人肉翻 Markdown 表格。
 *
 * 用法：
 *   node "./tools/errors-ledger.js" add <现象> [--job ID] [--layer L1|L2|L3|L4] [--check "<验收命令>"]
 *   node "./tools/errors-ledger.js" list [N]
 *   node "./tools/errors-ledger.js" due
 *   node "./tools/errors-ledger.js" transfer <id>
 *
 * 台账落在 ./notes/errors.jsonl（可用 DSH_ERRORS_LEDGER 覆盖，桩测试用）。
 * 转会任务落在 ./.scratch/workflow/transfers/T-<id>.md（可用 DSH_ERRORS_TRANSFER_DIR 覆盖）。
 * 只写 UTF-8 无 BOM；add 只做「整行重写同一条 + 末尾追加」，不删历史行，坏行原样保留。
 *
 * 层口径：L1=命令可判 / L2=固定动作或检查单 / L3=口语提醒 / L4=没写。次数 >=3 且层仍 L3/L4 即 due。
 */
'use strict';

const fs = require('node:fs');
const path = require('node:path');

const DEFAULT_LEDGER = path.join(process.cwd(), 'notes', 'errors.jsonl');
const DEFAULT_TRANSFER_DIR = path.join(process.cwd(), '.scratch', 'workflow', 'transfers');
const LAYERS = ['L1', 'L2', 'L3', 'L4'];
const WEAK_LAYERS = ['L3', 'L4'];
const DUE_THRESHOLD = 3;

function ledgerPath() {
  const env = process.env.DSH_ERRORS_LEDGER;
  if (typeof env === 'string' && env.trim()) return env.trim();
  return DEFAULT_LEDGER;
}

function transfersDir() {
  const env = process.env.DSH_ERRORS_TRANSFER_DIR;
  if (typeof env === 'string' && env.trim()) return env.trim();
  return DEFAULT_TRANSFER_DIR;
}

// 原样读所有行（保留坏行，add 时不动它们）。
function readRawLines(file) {
  let raw = '';
  try {
    raw = fs.readFileSync(file, 'utf8');
  } catch (e) {
    return [];
  }
  raw = raw.replace(/^\uFEFF/, '');
  if (!raw) return [];
  const lines = raw.split(/\r?\n/);
  if (lines.length && lines[lines.length - 1] === '') lines.pop();
  return lines;
}

function parseLine(line) {
  const t = String(line).trim();
  if (!t) return null;
  try {
    const obj = JSON.parse(t);
    if (obj && typeof obj === 'object' && !Array.isArray(obj)) return obj;
  } catch (e) {
    // 坏行跳过，不影响其它行
  }
  return null;
}

function readEntries(file) {
  const out = [];
  for (const line of readRawLines(file || ledgerPath())) {
    const obj = parseLine(line);
    if (obj) out.push(obj);
  }
  return out;
}

function writeLines(file, lines) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  const body = lines.length ? lines.join('\n') + '\n' : '';
  fs.writeFileSync(file, body, { encoding: 'utf8' });
}

function todayStamp(d) {
  const t = d || new Date();
  const y = t.getFullYear();
  const m = String(t.getMonth() + 1).padStart(2, '0');
  const day = String(t.getDate()).padStart(2, '0');
  return '' + y + m + day;
}

function nextId(entries, stamp) {
  let max = 0;
  const re = new RegExp('^E-' + stamp + '-(\\d+)$');
  for (const e of entries) {
    const m = re.exec(String(e.id || ''));
    if (!m) continue;
    const n = Number(m[1]);
    if (Number.isFinite(n) && n > max) max = n;
  }
  return 'E-' + stamp + '-' + String(max + 1).padStart(3, '0');
}

function normLayer(v) {
  const s = String(v || '').trim().toUpperCase();
  return LAYERS.indexOf(s) >= 0 ? s : '';
}

function isDue(e) {
  const n = Number(e['次数']);
  if (!Number.isFinite(n) || n < DUE_THRESHOLD) return false;
  const layer = normLayer(e['层']) || 'L4';
  return WEAK_LAYERS.indexOf(layer) >= 0;
}

/** 能转会户：次数够了、层还没升、**且有验收命令**。
 * 没有验收命令的户不叫「待转」，叫「还转不了」——转会写不出判据，等于没转。 */
function isTransferable(e) {
  if (!isDue(e)) return false;
  return String(e['验收命令'] || '').trim() !== '';
}

function cmdAdd(rawPhenomenon, flags) {
  const phenomenon = String(rawPhenomenon == null ? '' : rawPhenomenon).trim();
  if (!phenomenon) {
    process.stderr.write('用法：node errors-ledger.js add <现象> [--job ID] [--layer L1|L2|L3|L4] [--check "<验收命令>"]\n');
    return 3;
  }
  const file = ledgerPath();
  const now = new Date();
  const iso = now.toISOString();
  const lines = readRawLines(file);
  const entries = [];
  for (const line of lines) {
    const obj = parseLine(line);
    if (obj) entries.push(obj);
  }

  let hitIndex = -1;
  let record = null;
  for (let i = 0; i < lines.length; i++) {
    const obj = parseLine(lines[i]);
    if (!obj) continue;
    if (String(obj['现象'] || '').trim() === phenomenon) {
      hitIndex = i;
      record = obj;
      break;
    }
  }

  if (record) {
    if (flags.job) {
      const jobs = record.jobs || [];
      if (!Array.isArray(jobs)) return 2;
      if (jobs.includes(flags.job)) {
        process.stdout.write(JSON.stringify(record) + '\n');
        return 0;
      }
      record.jobs = [...jobs, flags.job];
    }
    const n = Number(record['次数']);
    record['次数'] = (Number.isFinite(n) ? n : 0) + 1;
    record['最近'] = iso;
    if (!record['首次']) record['首次'] = iso;
    if (flags.layer) record['层'] = flags.layer;
    if (flags.check != null && flags.check !== '') record['验收命令'] = flags.check;
    lines[hitIndex] = JSON.stringify(record);
  } else {
    record = {
      id: nextId(entries, todayStamp(now)),
      '现象': phenomenon,
      '次数': 1,
      '首次': iso,
      '最近': iso,
      '层': flags.layer || 'L3',
      '验收命令': flags.check || ''
    };
    if (flags.job) record.jobs = [flags.job];
    lines.push(JSON.stringify(record));
  }

  try {
    writeLines(file, lines);
  } catch (e) {
    process.stderr.write('写入台账失败：' + e.message + '\n');
    return 2;
  }
  process.stdout.write(JSON.stringify(record) + '\n');
  return 0;
}

function cmdList(n) {
  const limit = Number.isFinite(Number(n)) && Number(n) > 0 ? Math.floor(Number(n)) : 20;
  const entries = readEntries();
  if (entries.length === 0) {
    process.stdout.write('台账是空的：' + ledgerPath() + '\n');
    return 0;
  }
  for (const e of entries.slice(-limit)) {
    process.stdout.write(
      String(e.id || '?') + '  次数=' + String(e['次数'] == null ? '?' : e['次数']) +
      '  层=' + String(e['层'] || 'L4') +
      '  最近=' + String(e['最近'] || '?') +
      '  ' + String(e['现象'] || '?') + '\n'
    );
  }
  return 0;
}

function cmdDue() {
  const all = readEntries().filter(isDue);
  const hits = all.filter(isTransferable);
  const blocked = all.filter((e) => !isTransferable(e));
  for (const e of blocked) {
    process.stdout.write('转不了 ' + String(e.id || '?') + '  ' + String(e['现象'] || '?') + '（次数=' + String(e['次数']) + '，缺验收命令，先 --check 补上）\n');
  }
  if (hits.length === 0) {
    process.stdout.write('无待转\n');
    return 0;
  }
  for (const e of hits) {
    process.stdout.write(
      String(e.id || '?') + '  次数=' + String(e['次数']) +
      '  层=' + String(e['层'] || 'L4') +
      '  ' + String(e['现象'] || '?') + '\n'
    );
  }
  return 0;
}

function buildTransferMarkdown(e) {
  const cmd = String(e['验收命令'] || '').trim();
  const target = cmd ? 'L1' : 'L2';
  const id = String(e.id || '?');
  const lines = [];
  lines.push('# 转会任务 T-' + id);
  lines.push('');
  lines.push('## 现象');
  lines.push(String(e['现象'] || ''));
  lines.push('');
  lines.push('## 次数');
  lines.push(String(e['次数'] == null ? '?' : e['次数']) + '（首次 ' + String(e['首次'] || '?') + '，最近 ' + String(e['最近'] || '?') + '）');
  lines.push('');
  lines.push('## 当前层');
  lines.push(String(e['层'] || 'L4') + '（层口径：L1=命令可判 / L2=固定动作或检查单 / L3=口语提醒 / L4=没写）');
  lines.push('');
  lines.push('## 要求');
  if (cmd) {
    lines.push('把这条现象从 ' + String(e['层'] || 'L4') + ' 转出到 ' + target + '：验收命令已经有了，改成能被脚本判的那一层，并让这条命令真的拦得住。');
    lines.push('');
    lines.push('验收命令：`' + cmd + '`');
  } else {
    lines.push('把这条现象从 ' + String(e['层'] || 'L4') + ' 转出到 ' + target + '：现在没有验收命令，先补一条能判的（写不出就退到 L2 固定检查单），再改台账的「层」与「验收命令」两个字段。');
    lines.push('');
    lines.push('验收命令：待补（可以是 node 脚本、一条 pwsh，或一条固定检查单）');
  }
  lines.push('');
  lines.push('## 验收判据');
  lines.push('1. `node "./tools/errors-ledger.js" due` 的输出里不再出现 ' + id + '。');
  lines.push('2. `node "./tools/errors-ledger.js" list 50` 里 ' + id + ' 的「层」为 ' + target + '（不是 L3/L4）。');
  lines.push('3. 台账里这条记录的「验收命令」非空，且照抄执行一次 exit 0。');
  lines.push('4. 同一现象再出现时，验收命令能当场判出「又犯了」，而不是靠人回想。');
  lines.push('');
  return lines.join('\n');
}

function cmdTransfer(idArg) {
  const id = String(idArg == null ? '' : idArg).trim();
  if (!id) {
    process.stderr.write('用法：node errors-ledger.js transfer <id>\n');
    return 3;
  }
  const entries = readEntries();
  const rec = entries.find(function (e) { return String(e.id || '') === id; });
  if (!rec) {
    process.stderr.write('台账里没有这条 id：' + id + '\n');
    return 1;
  }
  if (!isTransferable(rec)) {
    process.stderr.write('不该转会：' + id + ' 次数=' + String(rec['次数']) + ' 层=' + String(rec['层'] || 'L4') + '（要次数 >= ' + DUE_THRESHOLD + '、层仍 L3/L4、且验收命令非空）\n');
    return 1;
  }
  const dir = transfersDir();
  const out = path.join(dir, 'T-' + id + '.md');
  try {
    fs.mkdirSync(dir, { recursive: true });
    fs.writeFileSync(out, buildTransferMarkdown(rec), { encoding: 'utf8' });
  } catch (e) {
    process.stderr.write('写转会任务失败：' + e.message + '\n');
    return 2;
  }
  process.stdout.write('已生成转会任务：' + out + '\n');
  // knowledge 回写队列：转会完成后这条经验必须进记忆，否则闭环断在「删台账行」那一步。
  // 队列文件每行一条，模型会话里 flush 进 knowledge 后清空；自检任务会查它是否为空。
  try {
    const q = path.join(path.dirname(ledgerPath()), 'knowledge-queue.jsonl');
    const item = {
      标题: String(rec['现象'] || id),
      正文: '现象：' + String(rec['现象'] || '') + '；次数：' + String(rec['次数']) + '；转会任务：' + out,
      什么时候该想起它: '再遇到「' + String(rec['现象'] || '').slice(0, 30) + '」这类现象、或要给同类错误找落点时。',
      来源: 'errors-ledger transfer ' + id,
      at: new Date().toISOString()
    };
    fs.appendFileSync(q, JSON.stringify(item) + '\n', 'utf8');
    process.stdout.write('已入 knowledge 队列：' + q + '\n');
  } catch (e) {
    process.stderr.write('knowledge 队列写入失败（不影响转会）：' + e.message + '\n');
  }

  return 0;
}

const USAGE = '用法：\n' +
  '  node errors-ledger.js add <现象> [--job ID] [--layer L1|L2|L3|L4] [--check "<验收命令>"]\n' +
  '  node errors-ledger.js list [N]\n' +
  '  node errors-ledger.js due\n' +
  '  node errors-ledger.js transfer <id>\n';

function parseFlags(rest) {
  const flags = { layer: '', check: null };
  for (let i = 0; i < rest.length; i++) {
    const a = rest[i];
    if (a === '--job' || a.startsWith('--job=')) {
      flags.job = a === '--job' ? rest[++i] : a.slice(6);
      if (!/^[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,127}$/.test(flags.job || '')) {
        process.stderr.write('--job 需要独立工单编号\n');
        return {error:true};
      }
    } else if (a === '--layer') {
      const v = normLayer(rest[i + 1]);
      if (!v) {
        process.stderr.write('--layer 只能是 L1|L2|L3|L4\n');
        return { error: true };
      }
      flags.layer = v;
      i++;
    } else if (a === '--check') {
      flags.check = rest[i + 1] == null ? '' : String(rest[i + 1]);
      i++;
    } else if (a.indexOf('--check=') === 0) {
      flags.check = a.slice('--check='.length);
    } else if (a.indexOf('--layer=') === 0) {
      const v = normLayer(a.slice('--layer='.length));
      if (!v) {
        process.stderr.write('--layer 只能是 L1|L2|L3|L4\n');
        return { error: true };
      }
      flags.layer = v;
    }
  }
  return flags;
}

function main(argv) {
  const cmd = argv[2];
  const rest = argv.slice(3);
  if (!cmd || cmd === '--help' || cmd === '-h') {
    process.stdout.write(USAGE);
    return cmd ? 0 : 3;
  }
  if (cmd === 'add') {
    const flags = parseFlags(rest.slice(1));
    if (flags.error) return 3;
    return cmdAdd(rest[0], flags);
  }
  if (cmd === 'list') return cmdList(rest[0]);
  if (cmd === 'due') return cmdDue();
  if (cmd === 'transfer') return cmdTransfer(rest[0]);
  process.stderr.write('未知子命令：' + cmd + '\n' + USAGE);
  return 3;
}

if (require.main === module) {
  process.exitCode = main(process.argv);
}

module.exports = {
  main,
  ledgerPath,
  transfersDir,
  readRawLines,
  readEntries,
  isDue,
  nextId,
  buildTransferMarkdown,
  DUE_THRESHOLD,
  WEAK_LAYERS
};
