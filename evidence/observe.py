"""Bind the OpenSysML comparator to actual native sender traces."""
from pathlib import Path
import subprocess,sys
src=Path('probe')
def read(name):
    fields=[]
    for row in (src/name).read_text().splitlines():
        p=bytes.fromhex(row)
        e=1+((p[3]>>4)&7)
        w=1+(p[3]&7)
        number=int.from_bytes(p[4+e:4+e+w],'big')
        assert int.from_bytes(p[4:4+e],'big')==42
        fields.append(number)
    return sorted(set(fields))
obs=[read(str(i)) for i in range(1,7)]
assert obs==[[i] for i in range(1,7)]
last=max(x[0] for x in obs)
bad,good=read('volatile'),read('7')
assert len(bad)==len(good)==1
text=Path('evidence/Restart.sysml').read_text().rstrip()[:-1]
text+=f'''
    constraint observed {{
        nextId(afterBoot({last},false),4294967295) == {bad[0]} and
        nextId(afterBoot({last},true),4294967295) == {good[0]} and
        not accepted({last},{bad[0]}) and accepted({last},{good[0]})
    }}
}}
'''
assert read('9')==[9] and read('pb')==[10,11] and read('12')==[12]
Path('probe/Observed.sysml').write_text(text)
subprocess.run([sys.argv[1],'-constraint','Restart::observed','probe/Observed.sysml'],check=True)
print('Observed volatile',bad,'durable',good,'port',read('9'),'directory',read('pb'),'command',read('12'))
