"""bake.py 的断点：每做完一大步就把全部状态存盘，断电或中断后再跑同样的命令会从最后一步接着做。
只要 tools/map 里任何脚本或数据变了，旧断点就作废，从头生成。存在 tools/map/_ckpt/，只留最近一份；整张地图写完后删掉。"""
import glob
import hashlib
import marshal
import os
import pickle
import shutil
import sys
import time
import types

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = HERE + '/_ckpt'


def _digest():
    h = hashlib.sha256(sys.version.encode())
    for p in sorted(glob.glob(HERE + '/*.py') + glob.glob(HERE + '/*.json') + glob.glob(HERE + '/*.npz')):
        h.update(os.path.basename(p).encode())
        h.update(open(p, 'rb').read())
    return h.hexdigest()


def _mk(code, mod, name, cells):
    return types.FunctionType(marshal.loads(code), sys.modules[mod].__dict__, name, None, cells)


def _setf(f, st):
    f.__defaults__, f.__kwdefaults__ = st[:2]
    f.__dict__.update(st[2])


def _cell():
    return types.CellType()


def _setc(c, st):
    if st:
        c.cell_contents = st[0]


class _P(pickle.Pickler):
    """普通 pickle 存不了 lambda 和函数里的函数，这里连代码带闭包一起存"""

    def reducer_override(s, x):
        if isinstance(x, types.FunctionType):
            q = sys.modules.get(x.__module__)
            for a in x.__qualname__.split('.'):
                q = getattr(q, a, None)
            if q is x:
                return NotImplemented
            return _mk, (marshal.dumps(x.__code__), x.__module__, x.__name__, x.__closure__), (x.__defaults__, x.__kwdefaults__, dict(x.__dict__)), None, None, _setf
        if isinstance(x, types.CellType):
            try:
                st = (x.cell_contents,)
            except ValueError:
                st = ()
            return _cell, (), st, None, None, _setc
        if isinstance(x, types.ModuleType):
            return sys.modules.__getitem__, (x.__name__,)
        return NotImplemented


def _mods():
    """本目录的脚本：它们的全局数据在生成过程里会被改，要一起存"""
    out = {}
    for n, m in list(sys.modules.items()):
        f = getattr(m, '__file__', None)
        if f and os.path.dirname(os.path.abspath(f)) == HERE and n != '__mp_main__' and m.__dict__.get('__name__') != __name__:
            out[n] = m
    return out


def _data(m):
    return {k: v for k, v in vars(m).items() if not k.startswith('__') and not isinstance(v, (types.ModuleType, type, types.BuiltinFunctionType))
            and not (isinstance(v, types.FunctionType) and '<' not in v.__qualname__)}


class Ckpt:
    def __init__(s, on=True):
        s.on, s.key = on, _digest() if on else ''

    def load(s):
        """返回 (做完了第几步, 变量)"""
        if not s.on:
            return 0, {}
        fs = sorted(glob.glob(DIR + '/step*.pkl'), key=os.path.getmtime)
        for p in fs[::-1]:
            try:
                with open(p, 'rb') as f:
                    if pickle.load(f) != s.key:
                        continue
                    names = pickle.load(f)
                    for n in names:
                        __import__(n)
                    n, glo, v = pickle.load(f)
            except Exception as e:
                print('断点读不出来，从头做', os.path.basename(p), repr(e)[:200], flush=True)
                continue
            for k, d in glo.items():
                vars(sys.modules[k]).update(d)
            print('从断点接着做：第 %d 步已经做完' % n, flush=True)
            return n, v
        return 0, {}

    def save(s, n, **v):
        if not s.on:
            return
        t = time.time()
        os.makedirs(DIR, exist_ok=True)
        p = '%s/step%d.pkl' % (DIR, n)
        ms = _mods()
        if shutil.disk_usage(DIR).free < 4e9:                        # 盘快满时宁可不存：0.24.0 有一次就是断点把盘写满，地图没写出来
            print('第 %d 步不存断点：磁盘剩余不到 4 GB' % n, flush=True)
            return
        try:
            with open(p + '.tmp', 'wb') as f:
                pickle.dump(s.key, f)
                pickle.dump([k for k in ms if k != '__main__'], f)
                _P(f, 5).dump((n, {k: _data(m) for k, m in ms.items()}, v))
                f.flush()
                os.fsync(f.fileno())
            os.replace(p + '.tmp', p)
        except Exception as e:                                    # 存不了不影响生成，但要说出来
            print('第 %d 步的断点没存上' % n, repr(e)[:300], flush=True)
            if os.path.exists(p + '.tmp'):
                os.remove(p + '.tmp')
            return
        for q in glob.glob(DIR + '/step*.pkl*'):
            if os.path.abspath(q) != os.path.abspath(p):
                os.remove(q)
        print('断点：第 %d 步已存盘 %.0f MB，用了 %.0f 秒' % (n, os.path.getsize(p) / 1e6, time.time() - t), flush=True)

    def done(s):
        for q in glob.glob(DIR + '/step*.pkl*') if s.on else ():
            os.remove(q)
