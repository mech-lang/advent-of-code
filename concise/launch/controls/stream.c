// Diagnostic only. Echo a small stream after EOF. Never a solver.
#include <unistd.h>
#include <signal.h>
#include <errno.h>

int main(void) {
    if (signal(SIGPIPE, SIG_IGN) == SIG_ERR) return 1;
    char data[4096];
    size_t used = 0;
    for (;;) {
        if (used == sizeof data) return 1;
        ssize_t n = read(0, data + used, sizeof data - used);
        if (n < 0 && errno == EINTR) continue;
        if (n < 0) return 1;
        if (n == 0) break;
        used += n;
    }
    for (size_t done = 0; done < used;) {
        ssize_t n = write(1, data + done, used - done);
        if (n < 0 && errno == EINTR) continue;
        if (n <= 0) return 1;
        done += n;
    }
    return 0;
}
