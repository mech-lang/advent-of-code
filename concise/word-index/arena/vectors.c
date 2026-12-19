// Diagnostic builds link this file instead of stages.c alone.
#include "stages.c"
#include <dlfcn.h>
#include <sys/uio.h>

static ssize_t (*send_vector)(int, const struct iovec *, int);
static ssize_t timed_vector(int fd, const struct iovec *vec, int n) {
    uint64_t begin = stamp();
    ssize_t sent = send_vector(fd,vec,n);
    int saved = errno;
    uint64_t end = stamp();
    if (fd==STDOUT_FILENO && sent>0) {
        if (!t.writes++) t.send = begin;
        t.wrote = end;
    }
    errno = saved;
    return sent;
}

// Preserve resolution costs on the call path. The single-threaded probe
// forwards other symbols unchanged and leaves a failed lookup failed.
void *bench_lookup(void *handle, const char *symbol) {
    void *result = dlsym(handle,symbol);
    if (result && strcmp(symbol,"writev")==0) {
        send_vector = result;
        return (void *)timed_vector;
    }
    return result;
}
