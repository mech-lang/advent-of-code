/* Compile-time checks against the installed Darwin headers. */
#include <sys/fcntl.h>
#include <stddef.h>
#include <sys/stat.h>

_Static_assert(F_PREALLOCATE == 42, "preallocate command");
_Static_assert(F_ALLOCATEALL == 4, "all or nothing");
_Static_assert(F_PEOFPOSMODE == 3, "position");
_Static_assert(sizeof(fstore_t) == 32, "Darwin storage ABI");
_Static_assert(offsetof(fstore_t, fst_flags) == 0, "flags");
_Static_assert(offsetof(fstore_t, fst_posmode) == 4, "position mode");
_Static_assert(offsetof(fstore_t, fst_offset) == 8, "offset");
_Static_assert(offsetof(fstore_t, fst_length) == 16, "length");
_Static_assert(offsetof(fstore_t, fst_bytesalloc) == 24, "bytes allocated");
