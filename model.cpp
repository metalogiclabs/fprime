#define nullptr 0
typedef unsigned int TransactionSeq;
typedef unsigned char U8;
typedef unsigned long FwSizeType;
namespace std { struct bound { static unsigned max(){return 0xffffffffu;} }; }
unsigned nondet(){unsigned x; __CPROVER_havoc_object(&x);return x;}
U8 bytes[8];
unsigned inputToFold; unsigned fault;
bool flushed;
namespace Os {
struct File {
 enum Code { OP_OK, ERROR, OPEN_READ, OPEN_WRITE };
 bool opened;
 Code open(const char*, Code){opened=true;return OP_OK;}
 Code size(FwSizeType& n){n=8;return OP_OK;}
 Code read(U8* p,FwSizeType& n){ for(unsigned i=0;i<8;++i)p[i]=bytes[i];return OP_OK;}
 void close(){opened=false;}
 bool isOpen(){return opened;}
 Code seek_absolute(unsigned){return fault==1?ERROR:OP_OK;}
 Code write(U8* p,FwSizeType& n){
   if(fault==2)return ERROR;
   if(fault==3)n=4;
   for(unsigned i=0;i<n;++i)bytes[i]=p[i];
   return OP_OK;
 }
 Code flush(){if(fault==4)return ERROR; flushed=true;return OP_OK;}
};
}
typedef unsigned EntityId;
struct Class {typedef unsigned T;};
struct Keep {typedef unsigned T;};
struct QueueId {enum {PEND};};
enum class Direction {DIRECTION_TX};
struct Transaction;
struct Engine;
unsigned captured;
bool queued;
struct Channel {
 Engine* m_engine;
 Transaction* gate(Direction,Transaction*);
 void insertSortPrio(Transaction*,int);
};
struct History {unsigned seq_num,src_eid,peer_eid;};
struct Transaction {
 History* m_history; Channel* m_chan;
 void initTxFile(unsigned,unsigned,U8,U8){}
};
void Channel::insertSortPrio(Transaction* t,int){
 captured=t->m_history->seq_num; queued=true;
}
struct Manager{unsigned getLocalEidParam(){return 42;}void log_WARNING_HI_TxSequenceUnavailable(){}};
struct Engine {
 Manager* m_manager;
 unsigned m_seqNum;
 bool m_sequenceFailed;
 Os::File m_sequenceFile;
 bool openSequence(const char*);
 bool reserveSequence();
 void txFileInitiate(Transaction*,unsigned,unsigned,U8,U8,unsigned);
};
#include "methods.inc"
unsigned word(unsigned off){
 unsigned x=0;
 for(unsigned i=0;i<4;i++)x=x*256u+bytes[off+i];
 return x;
}
int main(){
 Manager m;
 Engine e;
 e.m_manager=&m;e.m_seqNum=0;e.m_sequenceFailed=false;
 for(unsigned i=0;i<8;i++)bytes[i]=(U8)nondet();
 unsigned g=word(0);
 bool valid=(word(4)==~g);
 bool loaded=e.openSequence("state");
 __CPROVER_assert(loaded==valid,"accept exactly complemented records");
 if(!loaded)return 0;
 __CPROVER_assert(inputToFold==g,"big endian input to Lean fold");
 unsigned h=nondet(); e.m_seqNum=h;
 fault=nondet();
 __CPROVER_assume(fault<=4);
 Channel c; c.m_engine=&e;
 History hist; Transaction t; t.m_history=&hist; t.m_chan=&c;
 bool ok=c.gate(Direction::DIRECTION_TX,&t)!=nullptr;
 if(ok)e.txFileInitiate(&t,0,0,0,0,7);
 __CPROVER_assert(queued==ok && (!queued || (flushed && captured==h+1)),"TX gate to queue");
 __CPROVER_assert(ok==(h!=0xffffffffu && fault==0),"progress iff capacity and successful storage");
 __CPROVER_assert(flushed==ok,"durable before success");
 if(ok){
  unsigned y=h+1;
  __CPROVER_assert(e.m_seqNum==y && word(0)==(y^(y>>1)) && word(4)==~word(0),"correct next record");
 }else{
  __CPROVER_assert(e.m_seqNum==h && e.m_sequenceFailed,"failure latched");
  fault=0;
  bool again=e.reserveSequence();
  __CPROVER_assert(!again,"latched sender refuses");
 }
}
