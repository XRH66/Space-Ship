# -*- coding: utf-8 -*-
'''Run a staged script with the staging script dirs on sys.path.

Used by run_all.ps1 for --selftest runs.  The scripts themselves import
their dependencies directly; only the staging harness supplies the paths.
'''
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STAGING = os.path.dirname(HERE)
SCRIPTS = os.path.join(STAGING, 'scripts')
STAGING2 = os.path.join(os.path.dirname(STAGING), 'staging2', 'scripts')

sys.path.insert(0, SCRIPTS)
sys.path.insert(0, STAGING2)

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
target = args[0]
sys.argv = [target] + args[1:]
runpy.run_path(target, run_name='__main__')