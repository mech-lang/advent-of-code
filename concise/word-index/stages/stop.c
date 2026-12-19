// Diagnostic only. Strip the C process finalization path in a local control.
#include <unistd.h>
#include <stdlib.h>

extern int main(void);
int diagnostic_entry(void) {
    int rc=main();
#if defined(QUICK)
    _exit(rc);
#elif defined(LIBC)
    exit(rc);
#else
    return rc;
#endif
}
