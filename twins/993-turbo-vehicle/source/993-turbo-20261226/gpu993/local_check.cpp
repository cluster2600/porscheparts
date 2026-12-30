// Compile the kernel mathematics as ordinary C++ on the Mac for edge tests only.
#include <cassert>
#include <initializer_list>
#include <cstdio>
#include <cmath>
unsigned tid;
#define __nvvm_read_ptx_sreg_ctaid_x() 0
#define __nvvm_read_ptx_sreg_ntid_x() 1
#define __nvvm_read_ptx_sreg_tid_x() tid
#include "pull.cu"

int main(){
    static_assert(sizeof(Case)==34*8 && sizeof(State)==10*8 && sizeof(Result)==3*8);
    auto f=fopen("inputs.bin","rb");
    Case p;
    for(int i: {0,3280,6560}){
        fseek(f,i*sizeof(Case),SEEK_SET);
        assert(fread(&p,sizeof(p),1,f)==1);
        State trace[7*1024];
        Result out[7];
        assert(torque(p,6250)==425 && torque(p,6000)==460);
        for(tid=0;tid<7;++tid){
            simulate(&p,out,trace,1,32,0);
            assert(out[tid].seconds>0 && out[tid].metres>0);
            if(tid) assert(out[tid].window>0 && out[tid].window<out[tid].seconds && trace[tid*1024+51].gear==-1);
        }
        printf("Test row %d continuous %.6f s, %.6f m\n",i,out[0].seconds,out[0].metres);
    }
    fclose(f);
}
