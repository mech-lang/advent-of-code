// Diagnostic only. Report to stderr after main returns, never during qualification.
#include <sys/resource.h>
#include <libproc.h>
#include <mach/mach_time.h>
#include <stdint.h>
#include <time.h>
#include <unistd.h>

extern int main(void);

int trace_main(void) {
    uint64_t enter = clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
    int rc = main();
    uint64_t leave = clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
    struct rusage_info_v4 r;
    mach_timebase_info_data_t tb;
    if (proc_pid_rusage(getpid(), RUSAGE_INFO_V4, (rusage_info_t *)&r) || mach_timebase_info(&tb)) return 125;
    uint64_t stamps[] = {
        (uint64_t)(((__uint128_t)r.ri_proc_start_abstime * tb.numer) / tb.denom),
        enter, leave, r.ri_user_time, r.ri_system_time, r.ri_pageins, r.ri_instructions, r.ri_cycles
    };
    return write(2, stamps, sizeof stamps) == sizeof stamps ? rc : 126;
}
