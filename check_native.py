from pathlib import Path
import tempfile,os,subprocess
def decode(raw):
    assert len(raw)==8
    a,b=int.from_bytes(raw[:4],'big'),int.from_bytes(raw[4:],'big')
    assert a+b==2**32-1
    for shift in [1,2,4,8,16]: a^=a>>shift
    return a
exe=Path('probe/probe').resolve()
with tempfile.TemporaryDirectory() as w:
    rec=Path(w)/'state'
    rec.write_bytes(bytes.fromhex('00000000ffffffff'))
    issued=set()
    for i in range(1,65):
        action=['command','reserve','port','command'][i%4]
        log=Path(w)/str(i)
        env=dict(os.environ,OFFSET='1',NEXT=str(i),ACTION=action,RECORD=str(rec),TRACE=str(log),ASAN_OPTIONS='detect_leaks=0')
        result=subprocess.run([exe,'--gtest_filter=Probe.Single'],cwd='fp/Svc/Ccsds/CfdpManager',env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=15)
        assert not result.returncode and b'runtime error:' not in result.stdout,result.stdout
        assert decode(rec.read_bytes())==i
        if action=='reserve':
            assert not log.exists()
            continue
        packets=log.read_text().splitlines()
        assert packets
        for packet in packets:
            p=bytes.fromhex(packet)
            start=5+((p[3]>>4)&7)
            ident=int.from_bytes(p[start:start+1+(p[3]&7)],'big')
            assert ident==i and ident not in issued
        issued.add(i)
    assert len(issued)==48
    print('PASS 64 processes, 16 exits before emission, 48 distinct visible reservations')
