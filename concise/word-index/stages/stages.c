// Diagnostic host only. Report after the real main returns.
#include <time.h>
#include <unistd.h>
#include <errno.h>
#include <stdint.h>
#include <mach/mach_time.h>
#include <sys/resource.h>
#include <libproc.h>
#include <string.h>

struct sample {
    uint64_t entry, first_start, first_done, body_done, eof, send, wrote, leave;
    uint64_t bytes, reads, writes, instructions, cycles, birth;
};
static struct sample t;
static inline uint64_t stamp(void) {
    return clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
}

ssize_t bench_input(int fd, void *buf, size_t n) {
    uint64_t start = stamp();
    ssize_t count = read(fd, buf, n);
    int saved_errno = errno;
    uint64_t done = stamp();
    if (fd==STDIN_FILENO && count>=0) {
        if (!t.reads++) {
            t.first_start = start;
            t.first_done = done;
        }
        if (count==0) t.eof = done;
        else {
            t.body_done = done;
            t.bytes += count;
        }
    }
    errno = saved_errno;
    return count;
}

ssize_t bench_output(int fd, const void *buf, size_t n) {
    uint64_t start = stamp();
    ssize_t count = write(fd, buf, n);
    int saved_errno = errno;
    uint64_t done = stamp();
    if (fd==STDOUT_FILENO && count>0) {
        if (!t.writes++) t.send = start;
        t.wrote = done;
    }
    errno = saved_errno;
    return count;
}

extern int main(void);
int trace_main(void) {
    t.entry = stamp();
    int status = main();
    t.leave = stamp();
    struct rusage_info_v4 r;
    mach_timebase_info_data_t tb;
    if (proc_pid_rusage(getpid(), RUSAGE_INFO_V4, (rusage_info_t *)&r) ||
        mach_timebase_info(&tb)) return 125;
    t.birth = (uint64_t)(((__uint128_t)r.ri_proc_start_abstime * tb.numer) / tb.denom);
    t.instructions = r.ri_instructions;
    t.cycles = r.ri_cycles;
    return write(STDERR_FILENO,&t,sizeof t)==sizeof t ? status : 126;
}
