from pathlib import Path
import subprocess as sp, os, shlex
root=Path('base').resolve()
build=root/'build-fprime-automatic-native-ut'
src=root/'Svc/Ccsds/CfdpManager/test/ut'
work=Path('oldprobe').resolve()
work.mkdir(exist_ok=True)
commands=sp.check_output(['ninja','-t','commands','Svc_Ccsds_CfdpManager_ut_exe'],cwd=build,text=True).splitlines()
link=commands[-1].replace('bin/Linux/Svc_Ccsds_CfdpManager_ut_exe',str(work/'probe'))
for name in ['CfdpManagerTester.cpp','CfdpManagerTestMain.cpp']:
    s=(src/name).read_text()
    if name=='CfdpManagerTester.cpp':
        s=s.replace('writeBuffer[i] = static_cast<U8>(i);','writeBuffer[i] = static_cast<U8>(i + std::atoi(std::getenv("OFFSET")));')
        method='void CfdpManagerTester::verifyRestartSequence(TransactionSeq expected) {'
        s=s.replace(method,method+'\n'+Path('evidence/bridge.inc').read_text().replace('cleanupTestFile(srcName);','cleanupTestFile(srcName); if (!duplicate) this->waitForTransactionRecycle(chan,expected);'))
        start='void CfdpManagerTester::from_dataOut_handler(FwIndexType portNum, Fw::Buffer& fwBuffer) {'
        s=s.replace(start,start+'''
    FILE* trace = std::fopen(std::getenv("TRACE"), "a");
    FW_ASSERT(trace != nullptr);
    for (FwSizeType i=sizeof(FwPacketDescriptorType); i<fwBuffer.getSize(); ++i) {
        std::fprintf(trace, "%02x", fwBuffer.getData()[i]);
    }
    std::fprintf(trace, "\\n");
    std::fclose(trace);
''')
    else:
        s=s.replace('int main(int argc', '''
TEST(Probe, Single) {
    using namespace Svc::Ccsds::Cfdp;
    CfdpManagerTester tester(std::getenv("RECORD"));
    const char* action = std::getenv("ACTION");
    (void)action; const unsigned int count=static_cast<unsigned int>(std::atoi(std::getenv("COUNT")));
    for(unsigned int i=1;i<=count;++i) tester.verifyRestartSequence(i);
}

int main(int argc''')
    (work/name).write_text('#include <Fw/Com/ComPacket.hpp>\n#include <cstdio>\n#include <cstdlib>\n#include <cstring>\n'+s)
    cmd=next(line for line in commands if line.endswith(' -c '+str(src/name)))
    obj=cmd.split(' -o ')[1].split()[0]
    new=str(work/(name+'.o'))
    sp.run(cmd.split(' -MD ')[0]+' -I'+str(src)+' -o '+new+' -c '+str(work/name),shell=True,check=True,cwd=build)
    link=link.replace(obj,new)
sp.run(link,cwd=build,check=True,shell=True)
