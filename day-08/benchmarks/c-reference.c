#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <inttypes.h>
#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

typedef struct {
    const char *bytes;
    size_t size;
} Span;

typedef struct {
    uint64_t source;
    uint64_t remaining;
} Copy;

static bool is_space(unsigned char ch) {
    return ch == ' ' || (ch >= '\t' && ch <= '\r');
}

static bool decimal(Span text, uint64_t *value) {
    if (!text.size) return false;
    while (text.size > 19 && *text.bytes == '0') {
        ++text.bytes;
        --text.size;
    }
    if (text.size > 20) return false;
    uint64_t result = 0;
    for (size_t i = 0; i < text.size; ++i) {
        unsigned digit = (unsigned char)text.bytes[i] - (unsigned)'0';
        if (digit > 9) return false;
        if (i == 19 && result > (UINT64_MAX - digit) / 10) return false;
        result = result * 10 + digit;
    }
    *value = result;
    return true;
}

static bool parse(Span input, Span *seed, uint64_t *start, uint64_t *length) {
    Span fields[3];
    size_t count = 0;
    const char *line = input.bytes;
    const char *end = line + input.size;
    while (line != end) {
        const char *newline = memchr(line, '\n', (size_t)(end - line));
        const char *tail = newline ? newline : end;
        if (tail > line && tail[-1] == '\r') --tail;
        if (tail != line) {
            if (count == 3) return false;
            while (tail > line && is_space((unsigned char)tail[-1])) --tail;
            const char *first = tail;
            while (first > line && !is_space((unsigned char)first[-1])) --first;
            if (first == tail) return false;
            fields[count++] = (Span){first, (size_t)(tail - first)};
        }
        line = newline ? newline + 1 : end;
    }
    if (count != 3) return false;
    *seed = fields[0];
    return decimal(fields[1], start) && decimal(fields[2], length);
}

static Copy copy_source(uint64_t distance) {
    uint64_t n = (uint64_t)sqrt(2.0 * (double)distance);
    // Halve a factor before multiplying so that the boundary fits in u64.
    uint64_t boundary = (n & 1) ? n * ((n + 1) / 2) : (n / 2) * (n + 1);
    if (distance <= boundary) {
        uint64_t remaining = boundary - distance;
        return (Copy){n + remaining, remaining};
    }
    uint64_t used = distance - boundary;
    return (Copy){2 * (n + 1) - used, n + 1 - used};
}

static char indexed(Span seed, uint64_t index) {
    while (index > seed.size) index = copy_source(index - seed.size).source;
    return seed.bytes[index - 1];
}

// Reverse-copy a disjoint block of initialized bytes.
static void reverse_copy(char *out, const char *end, size_t count) {
    while (count >= 8) {
        uint64_t word;
        end -= 8;
        memcpy(&word, end, 8);
        word = __builtin_bswap64(word);
        memcpy(out, &word, 8);
        out += 8;
        count -= 8;
    }
    while (count--) *out++ = *--end;
}

static bool expand(Span seed, size_t first, size_t last, size_t length, bool reverse, char *out) {
    char small[128];
    char *prefix = small;
    size_t size = seed.size;
    size_t capacity = sizeof small;
    if (size > capacity || last > capacity) {
        // The last step adds at most the previous length.
        capacity = last <= SIZE_MAX / 2 ? last * 2 : last;
        if (capacity < size) capacity = size;
        prefix = malloc(capacity);
        if (!prefix) return false;
    }
    memcpy(prefix, seed.bytes, size);
    for (size_t step = 1; size < last; ++step) {
        if (step > capacity - size) {
            size_t next = capacity * 2;
            if (next < capacity) {
                if (prefix != small) free(prefix);
                return false;
            }
            char *grown = prefix == small ? malloc(next) : realloc(prefix, next);
            if (!grown) {
                if (prefix != small) free(prefix);
                return false;
            }
            if (prefix == small) memcpy(grown, small, size);
            prefix = grown;
            capacity = next;
        }
        reverse_copy(prefix + size, prefix + 2 * step - 1, step);
        size += step;
    }
    if (reverse) reverse_copy(out, prefix + last, length);
    else memcpy(out, prefix + first - 1, length);
    if (prefix != small) free(prefix);
    return true;
}

// The same adaptive algorithm as the Mech source, operating on ASCII input.
static __attribute__((noinline)) char *solve(Span text, size_t *output_size) {
    Span seed;
    uint64_t start, length;
    if (!parse(text, &seed, &start, &length) || start == 0 || length >= SIZE_MAX) return NULL;
    if (length && start > UINT64_MAX - (length - 1)) return NULL;
    const uint64_t last = start + (length ? length - 1 : 0);
    if (seed.size == 1 && length && last > 2) return NULL;
    char *out = malloc((size_t)length + 1);
    if (!out) return NULL;
    if (length) {
        uint64_t first = start;
        bool reverse = false;
        if (first / 16 > length) {
            while (first > seed.size) {
                Copy copy = copy_source(first - seed.size);
                if (copy.remaining < length - 1) break;
                first = copy.source - (length - 1);
                reverse = !reverse;
            }
        }
        uint64_t end = first + (length - 1);
        if (first / 16 <= length && end <= UINT32_MAX) {
            if (!expand(seed, (size_t)first, (size_t)end, (size_t)length, reverse, out)) {
                free(out);
                return NULL;
            }
        } else {
            for (uint64_t i = 0; i < length; ++i) out[i] = indexed(seed, start + i);
        }
    }
    out[length] = '\n';
    *output_size = (size_t)length + 1;
    return out;
}

static bool write_all(const char *bytes, size_t size) {
    while (size) {
        ssize_t written = write(STDOUT_FILENO, bytes, size);
        if (written < 0 && errno == EINTR) continue;
        if (written <= 0) return false;
        bytes += written;
        size -= (size_t)written;
    }
    return true;
}

static uint64_t ticks(void) {
    struct timespec time;
    if (clock_gettime(CLOCK_MONOTONIC, &time)) exit(1);
    return (uint64_t)time.tv_sec * UINT64_C(1000000000) + (uint64_t)time.tv_nsec;
}

int main(int argc, char **argv) {
    char small[16384];
    char *input = small;
    size_t size = 0;
    size_t capacity = sizeof small;
    for (;;) {
        if (size == capacity) {
            if (capacity > SIZE_MAX / 2) return 1;
            char *grown = input == small ? malloc(capacity * 2) : realloc(input, capacity * 2);
            if (!grown) return 1;
            if (input == small) memcpy(grown, small, size);
            input = grown;
            capacity *= 2;
        }
        ssize_t count = read(STDIN_FILENO, input + size, capacity - size);
        if (count < 0 && errno == EINTR) continue;
        if (count < 0) return 1;
        if (count == 0) break;
        size += (size_t)count;
    }
    for (size_t i = 0; i < size; ++i) if ((unsigned char)input[i] > 127) return 1;
    Span text = {input, size};
    size_t output_size;
    char *output = solve(text, &output_size);
    if (!output || !write_all(output, output_size)) return 1;
    free(output);
    if (argc == 2) {
        uint64_t batch_size;
        if (!decimal((Span){argv[1], strlen(argv[1])}, &batch_size) || !batch_size) return 1;
        for (unsigned batch = 0; batch < 36; ++batch) {
            uint64_t before = ticks();
            for (uint64_t i = 0; i < batch_size; ++i) {
                // Keep the raw input and returned formatted output observable.
                __asm__ volatile("" : "+r"(text.bytes) : : "memory");
                output = solve(text, &output_size);
                if (!output) return 1;
                __asm__ volatile("" : : "r"(output), "r"(output_size) : "memory");
                free(output);
            }
            uint64_t elapsed = ticks() - before;
            if (batch >= 5) printf("%" PRIu64 "\n", elapsed);
        }
    }
    if (input != small) free(input);
    return 0;
}
