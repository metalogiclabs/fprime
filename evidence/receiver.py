import jpype as j,sys,os,tempfile,time,traceback
from pathlib import Path
from importlib.util import find_spec
jars=list((Path(find_spec('fprime_yamcs_bundle').origin).parent/'lib').glob('*.jar'))
source=Path('probe').resolve()
with tempfile.TemporaryDirectory() as tmp:
 os.chdir(tmp)
 Path('etc').mkdir()
 Path('etc/yamcs.yaml').write_text('services: []\ninstances: [bench]\n')
 Path('etc/yamcs.bench.yaml').write_text('''mdb: []
streamConfig:
  event: [events_realtime]
  sqlFile: etc/streams.sql
services:
  - class: org.yamcs.cfdp.CfdpService
    args:
      localEntities:
        - {name: ground, id: 100}
      remoteEntities:
        - {name: flight, id: 42}
      maxPduSize: 1200
      pendingAfterCompletion: 600000
''')
 Path('etc/streams.sql').write_text(''.join(f'create stream cfdp_{s}(gentime timestamp,entityId long, seqNum int, pdu binary)\n' for s in ['in','out']))
 j.startJVM(classpath=[str(x) for x in jars if not x.name.startswith('yamcs-web')]+[str(Path('etc').resolve())])
 J=j.JClass
 rc=1
 try:
    server=J('org.yamcs.YamcsServer').getServer()
    server.prepareStart()
    server.start()
    svc=server.getService('bench',J('org.yamcs.cfdp.CfdpService').class_)
    print('Yamcs service',svc)
    bucket=server.getBucketManager().getBucket('cfdpDown')
    def deliver(name):
        packets=[bytes.fromhex(s) for s in (source/name).read_text().splitlines()]
        for data in packets:
            pkt=J('org.yamcs.cfdp.pdu.CfdpPacket').getCFDPPacket(J('java.nio.ByteBuffer').wrap(data))
            tid=pkt.getTransactionId()
            tup=pkt.toTuple(J('org.yamcs.utils.TimeEncoding').getWallclockTime())
            tup.setColumn('pdu',j.JArray(j.JByte)(data))
            svc.onTuple(None,tup)
            time.sleep(.035)
        tr=svc.getCfdpTransfer(tid)
        for i in range(100):
            if str(tr.getTransferState()) in ('COMPLETED','FAILED'): break
            time.sleep(.02)
        print(name,tid,tr.getId(),tr.getTransferState(),tr.getTransferredSize(),flush=True)
        assert str(tr.getTransferState())=='COMPLETED'
        objs=bucket.listObjectsAsync().get()
        print('files',len(objs),flush=True)
        assert len(objs)==(6 if name=='volatile' else int(name))
        return tr.getId()
    ids=[deliver(str(i)) for i in range(1,7)]
    reused=deliver("volatile")
    fresh=deliver("7")
    assert len(set(ids))==6 and reused==ids[0] and fresh not in ids
    assert (source/'volatile').read_text().splitlines()[1] != (source/'1').read_text().splitlines()[1]
    assert (source/'volatile').read_text().splitlines()[1][14:] == (source/'7').read_text().splitlines()[1][14:]
    print('PASS distinct new payload, same payload on corrected retry')
    rc=0
 except BaseException as exc:
    traceback.print_exc()
    if hasattr(exc,'stacktrace'): print(exc.stacktrace())
 finally:
    sys.stdout.flush();sys.stderr.flush()
    J('java.lang.Runtime').getRuntime().halt(rc)
