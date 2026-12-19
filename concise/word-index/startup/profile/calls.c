#include <stdio.h>
#include <stdlib.h>
#include <dlfcn.h>
#include <unistd.h>
static size_t m,f,d,b;
extern int main(void);
void * start_realloc(void *a,size_t n){++m;b+=n;return realloc(a,n);}
void start_free(void *a){++f;free(a);}
void *start_dlsym(void *h,const char*s){++d;return dlsym(h,s);}
int count_main(void){int r=main();fprintf(stderr," %zu %zu %zu %zu\n",m,f,d,b);return r;}
