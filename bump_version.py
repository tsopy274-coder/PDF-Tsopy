import marshal, sys, types, importlib.util
from pathlib import Path
p = Path(sys.argv[1]); old, new = sys.argv[2], sys.argv[3]
d = p.read_bytes(); assert d[:4] == importlib.util.MAGIC_NUMBER
def walk(c):
    out = []
    for k in c.co_consts:
        if k == old: k = new
        elif isinstance(k, types.CodeType): k = walk(k)
        out.append(k)
    return c.replace(co_consts=tuple(out))
code = marshal.loads(d[16:])
p.with_suffix(".pyc.bak").write_bytes(d)
p.write_bytes(d[:16] + marshal.dumps(walk(code)))
print("OK")
