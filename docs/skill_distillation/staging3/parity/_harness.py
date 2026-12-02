# -*- coding: utf-8 -*-
"""_harness.py -- shared plumbing for the parity tests.

Each test compares the staged script against the project original **imported
read-only**.  Four modes are used, and every case records which one it used:

* ``imported`` -- the original module was imported and its function called.
* ``ast``      -- the original function was lifted out of a script that cannot
  be imported (module-level drawing / file writes) and exec'd in isolation.
* ``copy``     -- the original logic is inline inside a file-writing function,
  so the test carries a verbatim copy of those few lines.
* ``spec``     -- no callable original exists (e.g. a number measured by hand);
  the case asserts a documented value.

``imported`` / ``ast`` cases must match within the given tolerance; ``copy``
cases reproduce the same arithmetic and are expected to match exactly; ``spec``
cases are tagged so nobody mistakes them for differential evidence.
"""
import ast
import json
import os
import sys
import time

import _guard

HERE = os.path.dirname(os.path.abspath(__file__))
STAGING = os.path.dirname(HERE)
SCRIPTS = os.path.join(STAGING, 'scripts')
STAGING2 = os.path.join(os.path.dirname(STAGING), 'staging2', 'scripts')
PROJECT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
OUT = os.path.join(HERE, '_out')


def setup():
    """Put the project, its modules dir and the staged scripts on sys.path."""
    for p in (PROJECT, os.path.join(PROJECT, 'modules'), SCRIPTS, STAGING2):
        if p not in sys.path:
            sys.path.insert(0, p)
    os.makedirs(OUT, exist_ok=True)
    return PROJECT, SCRIPTS


def _module_constants(tree):
    """Literal module-level assignments, so a lifted function finds its globals."""
    out = {}
    for item in tree.body:
        if not isinstance(item, ast.Assign) or len(item.targets) != 1:
            continue
        try:
            value = ast.literal_eval(item.value)
        except (ValueError, SyntaxError):
            continue
        target = item.targets[0]
        if isinstance(target, ast.Name):
            out[target.id] = value
        elif isinstance(target, (ast.Tuple, ast.List)):
            names = [t.id for t in target.elts if isinstance(t, ast.Name)]
            if isinstance(value, (tuple, list)) and len(names) == len(value):
                for k, v in zip(names, value):
                    out[k] = v
    return out


def load_function(relpath, name, extra_ns=None):
    """Lift one function (plus literal module constants) out of a script."""
    path = os.path.join(PROJECT, relpath)
    with open(path, 'r', encoding='utf-8') as f:
        src = f.read()
    tree = ast.parse(src)
    node = None
    for item in tree.body:
        if isinstance(item, ast.FunctionDef) and item.name == name:
            node = item
            break
    if node is None:
        raise LookupError('%s not found in %s' % (name, relpath))
    snippet = ast.get_source_segment(src, node)
    ns = _module_constants(tree)
    if extra_ns:
        ns.update(extra_ns)
    exec(compile(snippet, '%s:%s' % (relpath, name), 'exec'), ns)
    return ns[name]


def load_function_ns(relpath, name, extra_ns=None):
    """Like ``load_function`` but also returns the extracted constant namespace."""
    path = os.path.join(PROJECT, relpath)
    with open(path, 'r', encoding='utf-8') as f:
        src = f.read()
    tree = ast.parse(src)
    node = None
    for item in tree.body:
        if isinstance(item, ast.FunctionDef) and item.name == name:
            node = item
            break
    if node is None:
        raise LookupError('%s not found in %s' % (name, relpath))
    ns = _module_constants(tree)
    if extra_ns:
        ns.update(extra_ns)
    exec(compile(ast.get_source_segment(src, node), '%s:%s' % (relpath, name), 'exec'), ns)
    return ns[name], ns


class Result:
    """Collects cases and writes ``_out/<script>.json``."""

    def __init__(self, script):
        self.script = script
        self.cases = []
        self.t0 = time.time()

    def add(self, name, mode, status, compared=0, max_diff=None, detail=''):
        self.cases.append({
            'name': name,
            'mode': mode,
            'status': status,
            'compared': int(compared),
            'max_abs_diff': max_diff,
            'detail': detail,
        })

    def ok(self, name, mode, compared=1, max_diff=0.0, detail=''):
        self.add(name, mode, 'pass', compared, max_diff, detail)

    def fail(self, name, mode, detail='', compared=0, max_diff=None):
        self.add(name, mode, 'fail', compared, max_diff, detail)
        print('  FAIL [%s] %s %s' % (mode, name, detail))

    def expect(self, name, mode, cond, detail='', compared=1, max_diff=0.0):
        if cond:
            self.ok(name, mode, compared, max_diff, detail)
        else:
            self.fail(name, mode, detail)
        return bool(cond)

    def close(self, name, mode, a, b, tol, detail=''):
        """Compare two flat numeric sequences."""
        a = list(a)
        b = list(b)
        if len(a) != len(b):
            return self.expect(name, mode, False, 'length %d vs %d %s' % (len(a), len(b), detail),
                               compared=max(len(a), len(b)))
        worst = 0.0
        for x, y in zip(a, b):
            worst = max(worst, abs(float(x) - float(y)))
        return self.expect(name, mode, worst <= tol, 'max %.3e > %.3e %s' % (worst, tol, detail),
                           compared=len(a), max_diff=worst)

    def points(self, name, mode, a, b, tol, detail=''):
        """Compare sequences of n-tuples (order as given)."""
        a = [tuple(p) for p in a]
        b = [tuple(p) for p in b]
        if len(a) != len(b):
            return self.expect(name, mode, False, 'count %d vs %d %s' % (len(a), len(b), detail),
                               compared=max(len(a), len(b)))
        worst = 0.0
        for pa, pb in zip(a, b):
            if len(pa) != len(pb):
                return self.expect(name, mode, False, 'arity %d vs %d' % (len(pa), len(pb)))
            for x, y in zip(pa, pb):
                worst = max(worst, abs(float(x) - float(y)))
        return self.expect(name, mode, worst <= tol, 'max %.3e > %.3e %s' % (worst, tol, detail),
                           compared=len(a), max_diff=worst)

    def report(self):
        failed = [c for c in self.cases if c['status'] == 'fail']
        modes = {}
        for c in self.cases:
            modes[c['mode']] = modes.get(c['mode'], 0) + 1
        doc = {
            'script': self.script,
            'status': 'pass' if not failed else 'fail',
            'save_guard_tripped': _guard.trip_count(),
            'cases': len(self.cases),
            'failed': len(failed),
            'modes': modes,
            'seconds': round(time.time() - self.t0, 2),
            'detail': self.cases,
        }
        path = os.path.join(OUT, self.script + '.json')
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(doc, f, ensure_ascii=False, indent=1)
        print('PARITY %s %s  %d cases (%d failed)  %s'
              % (self.script, doc['status'].upper(), doc['cases'], doc['failed'], path))
        return doc