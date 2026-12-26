from pathlib import Path
import subprocess as sp, os, shlex
root=Path('fp').resolve()
build=root/'build-fprime-automatic-native-ut'
src=root/'Svc/Ccsds/CfdpManager/test/ut'
work=Path('probe').resolve()
work.mkdir(exist_ok=True)
commands=sp.check_output(['ninja','-t','commands','Svc_Ccsds_CfdpManager_ut_exe'],cwd=build,text=True).splitlines()
link=commands[-1].replace('bin/Linux/Svc_Ccsds_CfdpManager_ut_exe',str(work/'probe'))
for name in ['CfdpManagerTester.cpp','CfdpManagerTestMain.cpp']:
    s=(src/name).read_text()
    if name=='CfdpManagerTester.cpp':
        s=s.replace('writeBuffer[i] = static_cast<U8>(i);','writeBuffer[i] = static_cast<U8>(i + std::atoi(std::getenv("OFFSET")));')
        method='void CfdpManagerTester::verifyRestartSequence(TransactionSeq expected) {'
        s=s.replace(method,method+'\n'+Path('evidence/bridge.inc').read_text())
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
    if (std::strcmp(action,"fail")==0) tester.verifySequenceRefused();
    else if (std::strcmp(action,"reserve")==0) { tester.verifyReservationOnly(); std::_Exit(::testing::Test::HasFailure()?1:0); }
    else if (std::strcmp(action,"directory")==0) tester.testPlaybackThrottledMetadataYields();
    else if (std::strcmp(action,"port")==0) tester.verifyPortSequence(static_cast<TransactionSeq>(std::strtoul(std::getenv("NEXT"),nullptr,10)));
    else tester.verifyRestartSequence(static_cast<TransactionSeq>(std::strtoul(std::getenv("NEXT"),nullptr,10)));
}

int main(int argc''')
    (work/name).write_text('#include <Fw/Com/ComPacket.hpp>\n#include <cstdio>\n#include <cstdlib>\n#include <cstring>\n'+s)
    cmd=next(line for line in commands if line.endswith(' -c '+str(src/name)))
    obj=cmd.split(' -o ')[1].split()[0]
    new=str(work/(name+'.o'))
    sp.run(cmd.split(' -MD ')[0]+' -I'+str(src)+' -o '+new+' -c '+str(work/name),shell=True,check=True,cwd=build)
    link=link.replace(obj,new)
sp.run(link,cwd=build,check=True,shell=True)
