import subprocess,queue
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

    replies=queue.Queue()
    def take(stream,tup):
        replies.put(bytes(tup.getColumn("pdu")))
    sub=j.JProxy("org.yamcs.yarch.StreamSubscriber",dict(onTuple=take))
    ydb=J("org.yamcs.yarch.YarchDatabase").getInstance("bench")
    ydb.getStream("cfdp_out").addSubscriber(sub)
    record=source/'live-record'
    record.write_bytes(bytes.fromhex('00000000ffffffff'))
    def deliver(n,duplicate=False,old=False):
        trace=source/'live-trace'
        trace.write_text('')
        env=dict(os.environ,TRACE=str(trace),NEXT=str(1 if duplicate else n),OFFSET=str(n),ACTION='send',LIVE='1',ASAN_OPTIONS='detect_leaks=0')
        if duplicate:
            env.pop('RECORD',None)
            env['DUP']='1'
        else: env['RECORD']=str(record)
        exe=source/'probe'
        if old:
            exe=source.parent/'oldprobe'/'probe'
            env['COUNT']=str(1 if duplicate else n)
            env.pop('RECORD',None)
        proc=subprocess.Popen([exe,'--gtest_filter=Probe.Single'],env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,cwd=source.parent/'fp/Svc/Ccsds/CfdpManager')
        seen=0
        ids=[]
        got=[]
        lines=[]
        for line in proc.stdout:
            if not line.startswith('@tick'):
                lines.append(line)
                continue
            fresh=trace.read_text().splitlines()[seen:]
            seen+=len(fresh)
            for packet in fresh:
                data=bytes.fromhex(packet)
                pkt=J('org.yamcs.cfdp.pdu.CfdpPacket').getCFDPPacket(J('java.nio.ByteBuffer').wrap(data))
                tid=pkt.getTransactionId()
                if str(tid) not in ids: ids.append(str(tid))
                tup=pkt.toTuple(J('org.yamcs.utils.TimeEncoding').getWallclockTime())
                tup.setColumn('pdu',j.JArray(j.JByte)(data))
                ydb.getStream('cfdp_in').emitTuple(tup)
            time.sleep(.25 if fresh else (.015 if duplicate else .08))
            packets=[]
            while not replies.empty(): packets.append(replies.get())
            got.extend(packets)
            print(len(packets),*(str(len(b))+' '+b.hex(' ') for b in packets),file=proc.stdin,flush=True)
        code=proc.wait()
        if code: print(''.join(lines),flush=True)
        assert code==0
        print('TX IDs',ids,'receiver packets',[b.hex() for b in got],flush=True)
        if old and not duplicate: assert ids==['42_'+str(i) for i in range(1,7)]
        if duplicate: assert ids==['42_1']
        tr=svc.getCfdpTransfer(tid)
        count=len(bucket.listObjectsAsync().get())
        print(n,'duplicate' if duplicate else 'fresh',tid,tr.getId(),tr.getTransferState(),count,'files',seen,'TX',len(got),'RX','status',code,flush=True)
        if code: print(''.join(lines),[b.hex() for b in got])
        assert code==0 and count==(6 if duplicate else n) and str(tr.getTransferState())=='COMPLETED'
        return tr.getId()
    import hashlib
    assert deliver(6,old=True)==5
    assert deliver(7,True,True)==0
    failed=trace_data=(source/'live-trace').read_text().splitlines()
    # Reconcile the last issued watermark for upgrade of the original sender.
    record.write_bytes(bytes.fromhex('00000005fffffffa'))
    assert deliver(7)==6
    retry=(source/'live-trace').read_text().splitlines()
    assert [p[14:] for p in failed]==[p[14:] for p in retry[:len(failed)]]
    print('PASS same packet bodies on retry, original timeout and recovered delivery')
    rc=0
 except BaseException as exc:
    traceback.print_exc()
    if hasattr(exc,'stacktrace'): print(exc.stacktrace())
 finally:
    sys.stdout.flush();sys.stderr.flush()
    J('java.lang.Runtime').getRuntime().halt(rc)
