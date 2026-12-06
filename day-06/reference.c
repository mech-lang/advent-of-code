#include <ctype.h>
#include <errno.h>
#include <inttypes.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

typedef struct {
    uint64_t label;
    uint32_t neighbors[4];
    uint8_t degree;
    bool queued;
} Light;

typedef struct {
    Light *lights;
    uint32_t *index;
    size_t count, capacity, slots;
} Graph;

static bool read_all(char **data, size_t *length)
{
    size_t capacity = 4096;
    *length = 0;
    *data = malloc(capacity);
    if (*data == NULL)
        return false;
    for (;;) {
        if (*length == capacity) {
            if (capacity > SIZE_MAX / 2)
                return false;
            capacity *= 2;
            char *larger = realloc(*data, capacity);
            if (larger == NULL)
                return false;
            *data = larger;
        }
        ssize_t bytes = read(STDIN_FILENO, *data + *length, capacity - *length);
        if (bytes == 0)
            return true;
        if (bytes < 0) {
            if (errno != EINTR)
                return false;
        } else {
            *length += (size_t)bytes;
        }
    }
}

static size_t slot_for(const Graph *graph, uint64_t label)
{
    uint64_t hash = label * UINT64_C(0x9e3779b97f4a7c15);
    size_t position = (size_t)(hash ^ (hash >> 32)) & (graph->slots - 1);
    while (graph->index[position] && graph->lights[graph->index[position] - 1].label != label)
        position = (position + 1) & (graph->slots - 1);
    return position;
}

static bool reserve_lights(Graph *graph, size_t count)
{
    if (count <= graph->capacity)
        return true;

    size_t capacity = 16;
    while (capacity < count) {
        if (capacity > UINT32_MAX / 2 || capacity > SIZE_MAX / 2)
            return false;
        capacity *= 2;
    }
    if (capacity > SIZE_MAX / sizeof(Light) || capacity > SIZE_MAX / 2 / sizeof(uint32_t))
        return false;
    Light *lights = realloc(graph->lights, capacity * sizeof(*lights));
    if (lights == NULL)
        return false;
    graph->lights = lights;
    uint32_t *index = calloc(capacity * 2, sizeof(*index));
    if (index == NULL)
        return false;
    free(graph->index);
    graph->index = index;
    graph->slots = capacity * 2;
    graph->capacity = capacity;
    for (size_t i = 0; i < graph->count; ++i)
        graph->index[slot_for(graph, graph->lights[i].label)] = (uint32_t)i + 1;
    return true;
}

static bool intern_light(Graph *graph, uint64_t label, uint32_t *index)
{
    size_t slot = slot_for(graph, label);
    if (graph->index[slot]) {
        *index = graph->index[slot] - 1;
        return true;
    }
    if (graph->count == graph->capacity) {
        if (!reserve_lights(graph, graph->count + 1))
            return false;
        slot = slot_for(graph, label);
    }
    *index = (uint32_t)graph->count;
    graph->lights[graph->count++] = (Light){.label = label};
    graph->index[slot] = *index + 1;
    return true;
}

static bool add_wire(Graph *graph, uint32_t a, uint32_t b)
{
    Light *left = &graph->lights[a], *right = &graph->lights[b];
    for (unsigned i = 0; i < left->degree; ++i)
        if (left->neighbors[i] == b)
            return true;
    if (a == b || left->degree == 4 || right->degree == 4)
        return false;
    left->neighbors[left->degree++] = b;
    right->neighbors[right->degree++] = a;
    return true;
}

static bool number(const char **cursor, const char *end, uint64_t *value)
{
    const char *p = *cursor;
    if (p == end || !isdigit((unsigned char)*p))
        return false;
    uint64_t result = 0;
    do {
        unsigned digit = (unsigned char)*p - '0';
        if (result > (UINT64_MAX - digit) / 10)
            return false;
        result = result * 10 + digit;
        ++p;
    } while (p != end && isdigit((unsigned char)*p));
    *cursor = p;
    *value = result;
    return true;
}

static void spaces(const char **cursor, const char *end)
{
    while (*cursor != end && (**cursor == ' ' || **cursor == '\t' || **cursor == '\r'))
        ++*cursor;
}

static bool read_graph(Graph *graph, const char *start, const char *end)
{
    if (!reserve_lights(graph, (size_t)(end - start) / 24 + 1))
        return false;
    while (start != end) {
        spaces(&start, end);
        if (start == end)
            break;
        if (*start == '\n') {
            ++start;
            continue;
        }
        uint64_t label;
        uint32_t origin;
        if (!number(&start, end, &label) || !intern_light(graph, label, &origin))
            return false;
        spaces(&start, end);
        if (start == end || *start++ != '-')
            return false;
        spaces(&start, end);
        while (start != end && *start != '\n') {
            uint32_t destination;
            if (!number(&start, end, &label) ||
                !intern_light(graph, label, &destination) ||
                !add_wire(graph, origin, destination))
                return false;
            spaces(&start, end);
            if (start == end || *start == '\n')
                break;
            if (*start++ != ',')
                return false;
            spaces(&start, end);
            if (start == end || *start == '\n')
                return false;
        }
    }
    return graph->count != 0;
}

static bool center(Graph *graph, uint64_t *label)
{
    uint32_t *queue = malloc(graph->count * sizeof(*queue));
    if (queue == NULL)
        return false;
    size_t head = 0, tail = 0, start = 0;
    for (size_t i = 0; i < graph->count; ++i) {
        if (graph->lights[i].degree < 4) {
            graph->lights[i].queued = true;
            queue[tail++] = (uint32_t)i;
        }
    }
    while (head < tail) {
        start = head;
        size_t end = tail;
        while (head < end) {
            const Light *light = &graph->lights[queue[head++]];
            for (unsigned i = 0; i < light->degree; ++i) {
                uint32_t neighbor = light->neighbors[i];
                if (!graph->lights[neighbor].queued) {
                    graph->lights[neighbor].queued = true;
                    queue[tail++] = neighbor;
                }
            }
        }
    }
    bool unique = tail == graph->count && tail - start == 1;
    if (unique)
        *label = graph->lights[queue[start]].label;
    free(queue);
    return unique;
}

int main(void)
{
    char *input;
    size_t length;
    Graph graph = {0};
    uint64_t label;
    bool ok = read_all(&input, &length) &&
              read_graph(&graph, input, input + length) &&
              center(&graph, &label);
    free(input);
    free(graph.index);
    free(graph.lights);
    if (!ok) {
        fputs("expected a grid with one center\n", stderr);
        return 1;
    }
    printf("%" PRIu64 "\n", label);
    return 0;
}
