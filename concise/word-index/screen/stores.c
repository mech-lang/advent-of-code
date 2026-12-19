// Import-cost probe. Hidden symbols and unspecialized lengths, used only by the diagnostic.
#include <stddef.h>
extern void *memset(void *, int, size_t);
#if MASK & 1
void *memset(void *p, int c, size_t n) {
    unsigned char *q = p;
    for (size_t i=0; i<n; i++) q[i]=(unsigned char)c;
    return p;
}
#endif
#if MASK & 2
void bzero(void *p, size_t n) { (void)memset(p,0,n); }
#endif
#if MASK & 4
void *memcpy(void *restrict p, const void *restrict r, size_t n) {
    unsigned char *q = p;
    const unsigned char *s = r;
    for (size_t i=0; i<n; i++) q[i]=s[i];
    return p;
}
#endif
