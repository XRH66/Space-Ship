# -*- coding: utf-8 -*-
'''guard.py -- hard stop for any write outside staging3 during parity runs.

The originals include scripts that write textures or save .blend files at
import time or on call.  Two guards are installed before any original is
touched:

* PIL ``Image.Image.save`` raises unless the destination is under staging3;
  every attempt is counted so the report can prove the guard never tripped.
* A ``bpy`` proxy whose ``ops.wm.save_*`` raises.  Assigning
  ``bpy.ops.wm.save_as_mainfile = None`` is a silent no-op in Blender 4.5.12
  (verified), so the proxy is what actually blocks a save.
'''
import os
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
STAGING = os.path.abspath(os.path.join(HERE, '..'))
OUT = os.path.join(HERE, '_out')

_trips = []


def inside_staging(path):
    try:
        p = os.path.abspath(os.fspath(path))
    except TypeError:
        return False
    try:
        return os.path.commonpath([p, STAGING]) == STAGING
    except ValueError:
        return False


def install_image_guard():
    '''Wrap PIL save; returns the current trip count.'''
    from PIL import Image
    if getattr(Image.Image.save, '_staging3_guard', False):
        return len(_trips)
    original = Image.Image.save

    def guarded(self, fp, *args, **kwargs):
        if not inside_staging(fp):
            _trips.append(str(fp))
            raise PermissionError('save outside staging3 blocked: %s' % (fp,))
        return original(self, fp, *args, **kwargs)

    guarded._staging3_guard = True
    Image.Image.save = guarded
    return len(_trips)


def trip_count():
    return len(_trips)


def trips():
    return list(_trips)


class _WmProxy:
    def __init__(self, real, block_open=False):
        self._real = real
        self._block_open = block_open

    def __getattr__(self, name):
        if name == 'open_mainfile' and self._block_open:
            def skipped(*args, **kwargs):
                return {'FINISHED'}
            return skipped
        if name in ('save_as_mainfile', 'save_mainfile'):
            def blocked(*args, **kwargs):
                _trips.append('bpy.ops.wm.%s' % name)
                raise PermissionError('bpy save blocked by parity guard')
            return blocked
        return getattr(self._real, name)


class _OpsProxy:
    def __init__(self, real, block_open=False):
        self._real = real
        self._block_open = block_open

    def __getattr__(self, name):
        if name == 'wm':
            return _WmProxy(self._real.wm, self._block_open)
        return getattr(self._real, name)


def make_bpy_proxy(real_bpy, block_open=False):
    '''Module-like proxy: everything delegates except ops.wm.save_*.'''
    proxy = types.ModuleType('bpy')
    proxy.__path__ = getattr(real_bpy, '__path__', [])

    def _getattr(name):
        if name == 'ops':
            return _OpsProxy(real_bpy.ops, block_open)
        return getattr(real_bpy, name)

    proxy.__getattr__ = _getattr
    return proxy


class use_bpy_proxy:
    '''Temporarily put the proxy in sys.modules so late imports get it.'''

    def __init__(self, proxy):
        self.proxy = proxy
        self.previous = None

    def __enter__(self):
        self.previous = sys.modules.get('bpy')
        sys.modules['bpy'] = self.proxy
        return self.proxy

    def __exit__(self, exc_type, exc, tb):
        if self.previous is not None:
            sys.modules['bpy'] = self.previous
        else:
            sys.modules.pop('bpy', None)
        return False