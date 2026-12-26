from pathlib import Path
import os,subprocess
p=Path('probe').resolve()
record=p/'saved'
def enc(h):
    g=h^(h>>1)
    return g.to_bytes(4,'big')+(g^0xffffffff).to_bytes(4,'big')
def run(name,action,n=1,durable=True):
    trace=p/str(name)
    trace.unlink(missing_ok=True)
    env=dict(os.environ,ACTION=action,OFFSET=str(7 if name=="volatile" else n),TRACE=str(trace),NEXT=str(n),ASAN_OPTIONS="detect_leaks=0")
    if durable: env['RECORD']=str(record)
    else: env.pop('RECORD',None)
    r=subprocess.run([p/'probe','--gtest_filter=Probe.Single'],cwd='fp/Svc/Ccsds/CfdpManager',env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    assert r.returncode==0 and 'runtime error:' not in r.stdout,r.stdout
    if action in ('reserve','fail'):
        assert not trace.exists()
    else:
        packets=trace.read_text().splitlines()
        data=bytes.fromhex(packets[0])
        a=1+((data[3]>>4)&7)
        b=1+(data[3]&7)
        eid=int.from_bytes(data[4:4+a],'big')
        seq=int.from_bytes(data[4+a:4+a+b],'big')
        assert (eid,seq)==(42,n-1 if action=='directory' else n),(eid,seq)
        print(name,action,len(packets),'PDUs',eid,seq,flush=True)
    if durable and action!='fail': assert record.read_bytes()==enc(n)
record.write_bytes(enc(0))
for i in range(1,7):run(i,'command',i)
run('volatile','command',1,False)
run(7,'command',7)
run('exit','reserve',8)
run(9,'port',9)
run('pb','directory',11)
run(12,'command',12)
for h in [254,255,65535,16777215,2147483647,4294967294]:
    record.write_bytes(enc(h))
    run('boundary'+str(h),'command',h+1)
run('exhausted','fail')
for i in range(32):
    before=(1<<i)-1
    a,b=enc(before),enc(before+1)
    for x in (a[:4]+b[4:], b[:4]+a[4:]):
        record.write_bytes(x)
        run('torn','fail')
print('PASS 64 mixed records refused')
