// Measure delivery and receipt on dedicated file descriptors. Python
// supervises the process, applies the timeout and checks the output.
#include <stdint.h>
#include <time.h>
#include <errno.h>
#include <pthread.h>
#include <unistd.h>
#define CAP 65536
typedef struct {
    uint64_t started, count, length;
    uint64_t done[CAP];
    uint32_t ends[CAP];
    char bytes[CAP+1];
} Trace;
static Trace run;
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t changed = PTHREAD_COND_INITIALIZER;
static pthread_t reader;
static int stage, fd;
static uint64_t now(void) { return clock_gettime_nsec_np(CLOCK_UPTIME_RAW); }
static void *observe(void *unused) {
    (void)unused;
    for (;;) {
        pthread_mutex_lock(&lock);
        while(stage!=1) pthread_cond_wait(&changed, &lock);
        int input=fd;
        stage=2;
        pthread_cond_broadcast(&changed);
        pthread_mutex_unlock(&lock);
        uint64_t count=0;
        size_t got=0;
        while(got<=CAP) {
            ssize_t n=read(input, run.bytes+got, CAP+1-got);
            uint64_t stamp=now();
            if(n<0 && errno==EINTR) continue;
            if(n==0)break;
            if(n<0 || (got+=n)>CAP) {got=CAP+1;break;}
            run.ends[count]=(uint32_t)got;
            run.done[count++]=stamp;
        }
        pthread_mutex_lock(&lock);
        run.count=count;
        run.length=got;
        stage=3;
        pthread_cond_broadcast(&changed);
        pthread_mutex_unlock(&lock);
    }
    return 0;
}
int meter_start(void) { return pthread_create(&reader,0,observe,0); }
uint64_t meter_send(int output,int sink,const char *input,size_t n) {
    pthread_mutex_lock(&lock);
    if(stage!=0){pthread_mutex_unlock(&lock);return 0;}
    fd=output;
    stage=1;
    pthread_cond_broadcast(&changed);
    while(stage==1)pthread_cond_wait(&changed,&lock);
    pthread_mutex_unlock(&lock);
    run.started=now();
    while(n) {
        ssize_t k=write(sink,input,n);
        if(k<0 && errno==EINTR) continue;
        if(k<=0) break;
        n-=k;input+=k;
    }
    close(sink);
    return n ? 0 : run.started;
}
Trace* meter_result(void) {
    pthread_mutex_lock(&lock);
    while(stage!=3) pthread_cond_wait(&changed,&lock);
    stage=0;
    pthread_mutex_unlock(&lock);
    return &run;
}
