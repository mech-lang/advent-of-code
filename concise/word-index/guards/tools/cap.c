// Non-scored stream-length program to measure eager versus on-demand
// symbol resolution using only the public macOS runtime interfaces.
#include <dlfcn.h>
#include <errno.h>
#include <signal.h>
#include <unistd.h>
#include <stdint.h>
#include <stddef.h>
#ifndef MODE
#define MODE 0
#endif
int main(void) {
    // Resolve before an I/O error might change errno.
    __typeof__(__error) *get_errno = MODE&1 ? dlsym(RTLD_DEFAULT,"__error") : __error;
    __typeof__(sigaction) *set_sig = MODE&2 ? dlsym(RTLD_DEFAULT,"sigaction") : sigaction;
    __typeof__(read) *take = MODE&4 ? dlsym(RTLD_DEFAULT,"read") : read;
    __typeof__(write) *send = MODE&8 ? dlsym(RTLD_DEFAULT,"write") : write;
    struct sigaction sa = {.sa_handler=SIG_IGN, .sa_flags=SA_RESTART};
    if (!get_errno || !set_sig || !take || !send || set_sig(SIGPIPE,&sa,NULL)) return 1;
    uint8_t data[16384];
    size_t n=0;
    for (;;) {
        ssize_t k=take(0,data,sizeof data);
        if (k<0) {
            if (*get_errno()==EINTR) continue;
            // Keep dlsym in all images, including the direct control.
            void (*die)(int) = dlsym(RTLD_DEFAULT,"_exit");
            if (die) die(1);
            return 1;
        }
        if (!k) break;
        if (SIZE_MAX-n < (size_t)k) return 1;
        n+=k;
    }
    char out[32];
    int i=32;
    out[--i]='\n';
    do {out[--i]='0'+n%10; n/=10;} while (n);
    while(i<32) {
        ssize_t k=send(1,out+i,32-i);
        if(k<0 && *get_errno()==EINTR) continue;
        if(k<=0) return 1;
        i+=k;
    }
    return 0;
}
