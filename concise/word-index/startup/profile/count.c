// Small comparison command for launch diagnostics only. Count the bytes on stdin.
#include <stdint.h>
#include <unistd.h>
#include <errno.h>
#include <signal.h>
static int count_input(void) {
    unsigned char buf[8192];
    char output[21];
    uint64_t total = 0;
    for (;;) {
        ssize_t n = read(STDIN_FILENO, buf, sizeof(buf));
        if (n < 0 && errno == EINTR) continue;
        if (n < 0) return 1;
        if (!n) break;
        if (UINT64_MAX - total < (uint64_t)n) return 1;
        total += n;
    }
    unsigned start = sizeof(output);
    output[--start] = '\n';
    do {
        output[--start] = '0' + total % 10;
        total /= 10;
    } while (total);
    while (start < sizeof(output)) {
        ssize_t n = write(STDOUT_FILENO, &output[start], sizeof(output) - start);
        if (n < 0 && errno == EINTR) continue;
        if (n <= 0) return 1;
        start += n;
    }
    return 0;
}
int main(void) {
    const struct sigaction sa = {.sa_handler = SIG_IGN, .sa_flags = SA_RESTART};
    if (sigaction(SIGPIPE, &sa, 0)) return 1;
    return count_input();
}
