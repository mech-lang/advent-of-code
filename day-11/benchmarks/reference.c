// Local C17 reference for valid Day 11 programs with signed 64-bit intermediates.
// Each jump changes the multiplicity on the integer line, starting at position p.
#define _POSIX_C_SOURCE 200809L
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

typedef int64_t I;
typedef struct { I p, weight; } Jump;

static I number(const char **cursor) {
    const char *p = *cursor;
    int neg = *p == '-';
    p += neg || *p == '+';
    if (*p < '0' || *p > '9') abort();
    I n = 0;
    do { n = n * 10 + (*p++ - '0'); } while (*p >= '0' && *p <= '9');
    *cursor = p;
    return neg ? -n : n;
}

static void solve(const char *input, char result[64]) {
    I acc = 2026, base = 1;
    size_t count = 0, capacity = 32;
    Jump *edges = malloc(capacity * sizeof *edges);
    if (!edges) abort();
    const char *p = input;
    for (;;) {
        while (*p == '\r' || *p == '\n') ++p;
        if (!*p) break;
        if (strncmp(p, "acc = ", 6)) abort();
        p += 6;
        int add = *p == 'a';
        if (add) {
            if (strncmp(p, "acc + ", 6)) abort();
            p += 6;
        }
        I x = number(&p), offset = x + !add;
        if (!add) {
            if (strncmp(p, " - acc", 6)) abort();
            p += 6;
        }
        int both = *p != ' ', left = 0;
        I cut = 0;
        if (!both) {
            if (strncmp(p, " if acc ", 8) || (p[8] != '<' && p[8] != '>') || p[9] != ' ') abort();
            left = p[8] == '<';
            p += 10;
            cut = number(&p) + !left;
        }
        if (both || (acc < cut) == left) acc = add ? acc + x : x - acc;

        // Track the multiplicities at negative and positive infinity.
        // They always sum to two. Reflection swaps the ends it acts on.
        I carry = base;
        for (size_t i = 0; i < count; ++i) {
            I pos = edges[i].p, w = edges[i].weight;
            carry += pos < cut ? w : 0;
            if (both || (pos < cut) == left) {
                edges[i].p = add ? pos + x : offset - pos;
                edges[i].weight = add ? w : -w;
            }
        }
        if (!add) base = both ? 2 - base : (left ? 0 : 2);
        if (both || !carry) continue;
        if (count == capacity) {
            capacity *= 2;
            edges = realloc(edges, capacity * sizeof *edges);
            if (!edges) abort();
        }
        I delta = left ? carry : -carry;
        edges[count++] = (Jump){cut, delta};
        edges[count++] = (Jump){add ? cut + x : offset - cut, add ? -delta : delta};
    }
    for (size_t i = 0; i < count; ++i)
        if (edges[i].p <= 2026) base += edges[i].weight;
    free(edges);
    snprintf(result, 64, "%" PRId64 "\n%" PRId64 "\n", acc, base);
}

static uint64_t nanos(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint64_t)t.tv_sec * 1000000000 + t.tv_nsec;
}

int main(int argc, char **argv) {
    size_t used = 0, capacity = 8192;
    char *data = malloc(capacity + 1), result[64];
    if (!data) return 1;
    for (;;) {
        used += fread(data + used, 1, capacity - used, stdin);
        if (ferror(stdin)) return 1;
        if (feof(stdin)) break;
        capacity *= 2;
        data = realloc(data, capacity + 1);
        if (!data) return 1;
    }
    data[used] = 0;
    solve(data, result);
    if (argc > 1) {
        int n = atoi(argv[1]);
        solve(data, result);
        uint64_t start = nanos();
        for (int i = 0; i < n; ++i) {
            solve(data, result);
            __asm__ volatile("" : : "r"(result) : "memory");
        }
        fprintf(stderr, "%" PRIu64 "\n", nanos() - start);
    }
    fputs(result, stdout);
    free(data);
    return 0;
}
