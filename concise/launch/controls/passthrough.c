// Diagnostic only. Echo a small stream after EOF using only read and write.
#include <unistd.h>

int main(void) {
    static char data[4096];
    size_t used = 0;
    while (used < sizeof data) {
        ssize_t n = read(0, data + used, sizeof data - used);
        if (n < 0) return 1;
        if (n == 0) return write(1, data, used) != (ssize_t)used;
        used += n;
    }
    return 1;
}
