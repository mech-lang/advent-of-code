#include <assert.h>
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <sys/mman.h>
#include <unistd.h>

extern void *trialcpy(void *,const void *,size_t);
extern void *trialset(void *,int,size_t);
extern void trialzero(void *,size_t);
typedef void (*operation)(unsigned char *, const unsigned char *,size_t);
static void copy(unsigned char *d,const unsigned char *s,size_t n){memcpy(d,s,n);}
static void store(unsigned char *d,const unsigned char *s,size_t n){memset(d,*s,n);}
static void zero(unsigned char *d,const unsigned char *s,size_t n){bzero(d,n);}
static void copy1(unsigned char *d,const unsigned char *s,size_t n){trialcpy(d,s,n);}
static void store1(unsigned char *d,const unsigned char *s,size_t n){trialset(d,*s,n);}
static void zero1(unsigned char *d,const unsigned char *s,size_t n){trialzero(d,n);}
static unsigned char *buf(size_t n){
    unsigned pg=getpagesize();
    assert(n%pg==0);
    unsigned char *p=mmap(NULL,n+2*pg,PROT_NONE,MAP_ANON|MAP_PRIVATE,-1,0);
    assert(p!=MAP_FAILED && mprotect(p+pg,n,PROT_READ|PROT_WRITE)==0);
    return p+pg;
}
static uint64_t timeit(operation f,unsigned char *dst,const unsigned char *src, size_t n,size_t reps) {
    uint64_t t=clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
    for(size_t i=0;i<reps;++i) f(dst,src,n);
    return clock_gettime_nsec_np(CLOCK_UPTIME_RAW)-t;
}
int main(void){
    size_t cap=1<<23;
    unsigned char *a=buf(cap),*b=buf(cap),*want=buf(cap);
    for(size_t i=0;i<cap;++i)a[i]=(unsigned char)(i*1211+(i>>4));
    assert(!mprotect(a,cap,PROT_READ));
    unsigned count=0;
    for(size_t n=0;n<=cap;n+=(n<513?1:n<65536?191:63913)){
        for(int k=0;k<(n<513?68:4);k++){
            size_t from=k==0?cap-n:k==1?0:(size_t)(k-2)%32;
            size_t to=k==0?cap-n:k==1?0:(size_t)(k*7+k/32)%32;
            const unsigned char *p=a+from;
            unsigned char *d=b+to;
            size_t lo=to>32?to-32:0,hi=to+n+32<cap?to+n+32:cap;
            memset(b+lo,5,hi-lo);memset(want+lo,5,hi-lo);
            memcpy(want+to,p,n);
            assert(trialcpy(d,p,n)==d && !memcmp(b+lo,want+lo,hi-lo));
            memset(want+to,((int)n-256),n);
            assert(trialset(d,(int)n-256,n)==d && !memcmp(b+lo,want+lo,hi-lo));
            bzero(want+to,n);trialzero(d,n);
            assert(!memcmp(b+lo,want+lo,hi-lo));
            count+=3;
        }
    }
    fprintf(stderr,"checked %u copy, set and zero calls\n",count);
    if(!getenv("SPEED"))return 0;
    operation ops[][2]={{copy,copy1},{store,store1},{zero,zero1}};
    puts("op,n,round,arm,reps,ns");
    for(int r=0;r<16;r++) for(size_t n=1;n<=1048576;n*=2) for(int op=0; op<3; op++) {
        size_t reps=2097152/n;
        if(reps>65536)reps=65536;
        for(int i=0;i<2;i++){
            int arm=i^(r&1);
            size_t x=(r*7)%16;
            uint64_t dur=timeit(ops[op][arm],b+x,a+15-x,n,reps);
            assert(dur);
            printf("%d,%zu,%d,%d,%zu,%llu\n",op,n,r,arm,reps,dur);
        }
    }
}
