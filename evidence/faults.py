from pathlib import Path
import subprocess,os
probe=Path('probe').resolve()
work=Path("fp/build-fprime-automatic-native-ut")
(probe/'failure.cpp').write_text("""
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <unistd.h>
extern "C" int __real_fsync(int);
extern "C" int __wrap_fsync(int fd) {
    if (std::getenv("FAIL_FLUSH")) {
        std::fputs("injected fsync failure\\n", stderr);
        errno = EIO;
        return -1;
    }
    return __real_fsync(fd);
}
""")
link=subprocess.check_output(['ninja','-t','commands','Svc_Ccsds_CfdpManager_ut_exe'],cwd=work,text=True).splitlines()[-1]
for name in ['CfdpManagerTester.cpp','CfdpManagerTestMain.cpp']:
    tag='F-Prime/Svc/Ccsds/CfdpManager/CMakeFiles/Svc_Ccsds_CfdpManager_ut_exe.dir/test/ut/'+name+'.o'
    assert tag in link
    link=link.replace(tag,str(probe/(name+'.o')))
link=link.replace('bin/Linux/Svc_Ccsds_CfdpManager_ut_exe',str(probe/'failprobe')+' -Wl,--wrap=fsync '+str(probe/'failure.cpp'))
subprocess.run(link,cwd=work,check=True,shell=True)
record=probe/'failrecord'
trace=probe/'failtrace'
trace.unlink(missing_ok=True)
record.write_bytes(bytes.fromhex('00000000ffffffff'))
env=dict(os.environ,TRACE=str(trace),RECORD=str(record),ACTION='fail',ASAN_OPTIONS='detect_leaks=0',FAIL_FLUSH='1')
r=subprocess.run([probe/'failprobe','--gtest_filter=Probe.Single'],cwd='fp/Svc/Ccsds/CfdpManager',stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env,text=True)
print(r.stdout)
assert r.returncode==0 and 'injected fsync failure' in r.stdout and not trace.exists()
print('PASS no PDU after flush failure')
