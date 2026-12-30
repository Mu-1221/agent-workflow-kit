"""Trusted host API. Workers supply JSON data only, never commands or paths."""
import json
import sqlite3
from hashlib import sha256

def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)

class Queue:
    def __init__(self, path):
        self.db = sqlite3.connect(path, timeout=10)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS jobs(
          id TEXT PRIMARY KEY, contract TEXT NOT NULL, deps TEXT NOT NULL,
          state TEXT NOT NULL, artifact TEXT, digest TEXT, report TEXT, note TEXT);
        CREATE TABLE IF NOT EXISTS history(
          seq INTEGER PRIMARY KEY, job TEXT, action TEXT, detail TEXT,
          utc TEXT DEFAULT CURRENT_TIMESTAMP);
        """)

    def get(self, key):
        row = self.db.execute("SELECT * FROM jobs WHERE id=?", (key,)).fetchone()
        if row is None:
            raise KeyError(key)
        return dict(row)

    def move(self, key, allowed, state, detail=''):
        if self.get(key)['state'] not in allowed:
            raise ValueError('invalid transition')
        self.db.execute("UPDATE jobs SET state=? WHERE id=?", (state,key))
        self.db.execute("INSERT INTO history(job,action,detail) VALUES(?,?,?)",
                        (key,state,detail))

    def add(self, key, contract, deps=()):
        if not key.strip() or not contract.strip():
            raise ValueError('empty contract')
        deps = sorted(set(deps))
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            for dep in deps:
                self.get(dep)  # only earlier jobs may be dependencies
            row = self.db.execute("INSERT OR IGNORE INTO jobs(id,contract,deps,state) VALUES(?,?,?,'new')",
                                  (key,contract,encode(deps)))
            if row.rowcount:
                self.move(key, {'new'}, 'ready')
            else:
                job = self.get(key)
                if (job['contract'],job['deps']) != (contract,encode(deps)):
                    raise ValueError('conflicting id')

    def control(self, key, action, note=''):
        transitions = {'pause':({'ready'},'paused'), 'resume':({'paused'},'ready'),
                       'cancel':({'ready','paused','failed','error','review'},'cancelled'),
                       'return':({'failed','error','review'},'returned'),
                       'accept':({'review'},'accepted'),
                       'interrupt':({'running'},'error')}
        allowed,state = transitions[action]
        if action in ('accept','return','interrupt') and not note.strip():
            raise ValueError('evidence required')
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            self.move(key,allowed,state,note)
            self.db.execute("UPDATE jobs SET note=? WHERE id=?", (note,key))

    def verify(self, key, artifact, checker, *, received=False):
        raw = encode(artifact)
        if len(raw.encode()) > 65536:
            raise ValueError('artifact too large')
        digest = sha256(raw.encode()).hexdigest()
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            job = self.get(key)
            if job['digest']:
                if digest != job['digest']:
                    raise ValueError('artifact changed; use new id')
                return job
            if any(self.get(k)['state'] != 'accepted' for k in json.loads(job['deps'])):
                raise ValueError('blocked')
            self.move(key,{'received' if received else 'ready'},'running',digest)
            self.db.execute("UPDATE jobs SET artifact=?,digest=? WHERE id=?", (raw,digest,key))
        try:
            report = checker(json.loads(raw))
            if type(report.get('pass')) is not bool or not report.get('evidence'):
                raise ValueError('invalid report')
            data = encode(report)
            state = 'review' if report['pass'] else 'failed'
        except Exception as exc:
            data,state = encode({'error':type(exc).__name__}),'error'
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            self.move(key,{'running'},state,data)
            self.db.execute("UPDATE jobs SET report=? WHERE id=?", (data,key))
        return self.get(key)


