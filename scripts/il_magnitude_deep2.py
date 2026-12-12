# -*- coding: utf-8 -*-
"""Разбор SetStat / Stat / FindGSStat / GSStat / RemoveUnusedStats / InitStats."""
import pathlib, re

IL = pathlib.Path(r'D:\AI_Work\OveBar\docs\hudil\Assembly-CSharp.il').read_text(
    encoding='utf-8', errors='replace')


def owner_of(pos):
    pos2 = pos
    while True:
        c = IL.rfind('.class ', 0, pos2)
        if c < 0:
            return '(?)'
        header = IL[c:c + 300].split('{')[0]
        if 'nested' not in header:
            return header.replace('\n', ' ').strip()
        pos2 = c - 1


def dump(sig, title, filt=None, maxlines=200):
    print('\n' + '=' * 78)
    print(title, '::', sig)
    i = IL.find(sig)
    if i < 0:
        print('  НЕ НАЙДЕНО')
        return
    s = IL.rfind('.method', 0, i)
    e = IL.find('// end of method', i)
    print('  owner:', owner_of(s)[:120])
    n = 0
    for ln in IL[s:e].splitlines():
        t = ln.strip()
        if not t.startswith('IL_'):
            continue
        if filt and not any(k in t for k in filt):
            continue
        print('   ', t[:190])
        n += 1
        if n >= maxlines:
            print('    ... (обрезано)')
            break


def class_dump(name_pat, title):
    print('\n' + '=' * 78)
    print(title, '::', name_pat)
    m = re.search(name_pat, IL)
    if not m:
        print('  НЕ НАЙДЕНО')
        return
    s = IL.rfind('.class', 0, m.start())
    e = IL.find('} // end of class', m.end())
    if e < 0:
        e = m.end() + 2500
    print(IL[s:min(e + 25, s + 3500)])


ops = ('ldstr', 'call', 'callvirt', 'ldc.i4', 'ldc.i8', 'ldc.r4', 'ldc.r8',
       'switch', 'newarr', 'stelem', 'ldelem', 'ldfld', 'stfld', 'stsfld',
       'ldsfld', 'bne', 'beq', 'blt', 'bgt', 'ble', 'bge', 'ret', 'ceq',
       'clt', 'cgt', 'conv', 'ldnull', 'ldarg', 'starg', 'newobj', 'box',
       'unbox', 'ldlen', 'add', 'sub', 'mul', 'div', 'rem', 'and', 'or',
       'xor', 'shl', 'shr', 'dup', 'pop', 'br', 'ldloca', 'stloc', 'ldloc',
       'ldind', 'stind', 'isinst', 'castclass', 'neg', 'not')

dump('instance void SetStat (', 'SetStat', ops)
dump('valuetype ItemClass/GSStat ItemClass::FindGSStat (', 'FindGSStat', ops, 300)
dump('instance void RemoveUnusedStats', 'RemoveUnusedStats', ops)
dump('instance void InitStats', 'InitStats', ops)
dump('instance valuetype ItemValue/Stat ItemValue::get_Stat (', 'get_Stat', ops)
dump('instance void set_Stat (', 'set_Stat', ops)

# полный HasAnyBoostedStats (без фильтра)
dump('instance bool HasAnyBoostedStats (', 'HasAnyBoostedStats (full)', None, 60)

class_dump(r'\.class[^\n]*ItemValue/Stat\b', 'структура ItemValue/Stat')
class_dump(r'\.class[^\n]*ItemClass/GSStat\b', 'структура ItemClass/GSStat')
class_dump(r'\.class[^\n]*ItemClass/GSS\b', 'структура ItemClass/GSS')
