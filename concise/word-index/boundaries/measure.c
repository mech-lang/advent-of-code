// Diagnostic only. Time application imports and the I/O edges of the invocation.
#include <time.h>
#include <stdint.h>
#include <unistd.h>
#include <errno.h>

struct call { uint64_t id, start, stop; };
static struct {
    uint64_t enter, eof, send, leave, calibration, used;
    struct call calls[128];
} trace;

static uint64_t stamp(void) {
    return clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
}

static void record(uint64_t id, uint64_t start, uint64_t stop) {
    uint64_t slot = trace.used++;
    if (slot < 128) trace.calls[slot] = (struct call){id,start,stop};
}

ssize_t trace_input(int fd, void *dest, size_t n) {
    ssize_t done = read(fd, dest, n);
    if (fd == STDIN_FILENO && done == 0) trace.eof = stamp();
    return done;
}

ssize_t trace_output(int fd, const void *src, size_t n) {
    if (fd == STDOUT_FILENO && !trace.send) trace.send = stamp();
    return write(fd, src, n);
}

extern int main(void);
int trace_main(void) {
    uint64_t start = stamp();
    for (int i = 0; i < 64; ++i) stamp();
    trace.calibration = stamp() - start;
    trace.enter = stamp();
    int code = main();
    trace.leave = stamp();
    if (trace.used > 128 || !trace.eof || !trace.send) return 125;
    size_t length = 6 * sizeof(uint64_t) + trace.used * sizeof(struct call);
    return write(STDERR_FILENO, &trace, length) == (ssize_t)length ? code : 126;
}
