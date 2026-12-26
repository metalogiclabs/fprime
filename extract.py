from pathlib import Path
import sys
s=(Path(sys.argv[1])/'Svc/Ccsds/CfdpManager/Engine.cpp').read_text()
start=s.index('bool Engine::openSequence(')
stop=s.index('\n}',s.index('bool Engine::reserveSequence()',start))+2
Path('methods.inc').write_text(s[start:stop].replace('numeric_limits<TransactionSeq>', 'bound'))
start=s.index('void Engine::txFileInitiate(')
stop=s.index('\n}',start)+2
c=(Path(sys.argv[1])/'Svc/Ccsds/CfdpManager/Channel.cpp').read_text()
j=c.index('if (direction == Direction::DIRECTION_TX && !this->m_engine->reserveSequence())')
with open('methods.inc','a') as f:
    f.write('\n'+s[start:stop]+'\n')
    f.write('Transaction* Channel::gate(Direction direction, Transaction* slot) {\n'+c[j:c.index('}',j)+1]+'\nreturn slot;\n}\n')
p=Path('methods.inc')
text=p.read_text()
marker='for (; gray != 0; gray >>= 1) {'
assert text.count(marker)==1
p.write_text(text.replace(marker,'inputToFold=gray; '+marker))
body=marker+'\n        this->m_seqNum ^= gray;\n    }'
assert body in p.read_text()
p.write_text(p.read_text().replace(body,'''unsigned prior=0, remaining=gray;
    for (; gray != 0; gray >>= 1) {
        __CPROVER_assert(remaining==gray,"fold operand");
        prior=this->m_seqNum;
        remaining=gray/2;
        this->m_seqNum ^= gray;
        __CPROVER_assert(this->m_seqNum==(prior^gray),"fold step");
    }
    __CPROVER_assert(remaining==0,"fold complete");'''))
