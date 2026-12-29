// rows — the One Billion Row Challenge at 20 000 000 rows: a text file of lines
// `<station>;<temperature>` read by 4 threads, and for each station its lowest, mean and highest
// temperature, printed in the order of the names.
//
// The file is cut in 4 parts of the same size. A thread opens the file, moves to its part and
// reads the lines that start in it, keeping the figures of each station in a map of its own; at
// the end it adds them to the shared map, under a mutex. A temperature has one decimal: it is
// kept in tenths, as an integer, so every language computes the same mean.
//
// C has no map: one is written here, as small as the program needs it.
#define _POSIX_C_SOURCE 200809L     // fseeko, ftello
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "cthreads.h"

#if defined(_MSC_VER)
#define seek64 _fseeki64
#define tell64 _ftelli64
#else
#define seek64 fseeko
#define tell64 ftello
#endif

typedef struct {
    int min;
    int max;
    int64_t sum;
    int count;
} Stats;

// A map from the name of a station to its figures: a table of chains that doubles when it is full.
typedef struct Entry {
    struct Entry *next;
    uint64_t hash;
    size_t length;
    Stats stats;
    char name[];
} Entry;

typedef struct {
    Entry **slots;
    size_t size, room;
} Map;

static uint64_t hashOf(const char *s, size_t n) {
    uint64_t h = 14695981039346656037u;
    for (size_t i = 0; i < n; i++) {
        h = (h ^ (unsigned char)s[i]) * 1099511628211u;
    }
    return h;
}

static void mapGrow(Map *m) {
    size_t room = m->room == 0 ? 64 : m->room * 2;
    Entry **slots = calloc(room, sizeof *slots);
    for (size_t i = 0; i < m->room; i++) {
        for (Entry *e = m->slots[i]; e != NULL;) {
            Entry *next = e->next;
            e->next = slots[e->hash & (room - 1)];
            slots[e->hash & (room - 1)] = e;
            e = next;
        }
    }
    free(m->slots);
    m->slots = slots;
    m->room = room;
}

// The figures of the station `name` (n bytes), or NULL when the map has none.
static Stats *mapFind(const Map *m, const char *name, size_t n, uint64_t h) {
    if (m->room == 0) {
        return NULL;
    }
    for (Entry *e = m->slots[h & (m->room - 1)]; e != NULL; e = e->next) {
        if (e->hash == h && e->length == n && memcmp(e->name, name, n) == 0) {
            return &e->stats;
        }
    }
    return NULL;
}

static void mapPut(Map *m, const char *name, size_t n, uint64_t h, Stats stats) {
    if (m->size == m->room) {
        mapGrow(m);
    }
    Entry *e = malloc(sizeof *e + n + 1);
    memcpy(e->name, name, n);
    e->name[n] = 0;
    e->length = n;
    e->hash = h;
    e->stats = stats;
    e->next = m->slots[h & (m->room - 1)];
    m->slots[h & (m->room - 1)] = e;
    m->size++;
}

// "-12.3" is -123.
static int parseTenths(const char *s) {
    int negative = 0;
    if (*s == '-') {
        negative = 1;
        s++;
    }
    int value = 0;
    for (; *s; s++) {
        if (*s != '.') {
            value = value * 10 + (*s - '0');
        }
    }
    return negative ? -value : value;
}

// -123 is "-12.3".
static void printTenths(int64_t tenths) {
    if (tenths < 0) {
        putchar('-');
        tenths = -tenths;
    }
    printf("%" PRId64 ".%d", tenths / 10, (int)(tenths % 10));
}

// The lines of the file that start in [start, end), added to stats.
static void readPart(const char *path, int64_t start, int64_t end, Map *stats) {
    FILE *in = fopen(path, "rb");
    if (in == NULL) {
        return;
    }
    char *buffer = malloc(1 << 20);
    setvbuf(in, buffer, _IOFBF, 1 << 20);
    char line[512];
    int64_t pos = start;
    if (start > 0) {
        // The line that holds the byte before start belongs to the part before.
        seek64(in, start - 1, SEEK_SET);
        if (fgets(line, sizeof line, in) != NULL) {
            pos = start - 1 + (int64_t)strlen(line);
        }
    }
    while (pos < end && fgets(line, sizeof line, in) != NULL) {
        size_t n = strlen(line);
        pos += (int64_t)n;
        if (n > 0 && line[n - 1] == '\n') {
            line[n - 1] = 0;
        }
        char *semi = strchr(line, ';');
        if (semi == NULL) {
            continue;
        }
        size_t len = (size_t)(semi - line);
        int tenths = parseTenths(semi + 1);
        uint64_t h = hashOf(line, len);
        Stats *s = mapFind(stats, line, len, h);
        if (s != NULL) {
            if (tenths < s->min) {
                s->min = tenths;
            }
            if (tenths > s->max) {
                s->max = tenths;
            }
            s->sum += tenths;
            s->count++;
        } else {
            Stats first = {tenths, tenths, tenths, 1};
            mapPut(stats, line, len, h, first);
        }
    }
    fclose(in);
    free(buffer);
}

typedef struct {
    const char *path;
    int64_t start, end;
} Part;

static Mutex totalLock;
static Map total;

static ThreadResult worker(void *arg) {
    Part *part = arg;
    Map stats = {NULL, 0, 0};
    readPart(part->path, part->start, part->end, &stats);
    mutexLock(&totalLock);
    for (size_t i = 0; i < stats.room; i++) {
        for (Entry *e = stats.slots[i]; e != NULL;) {
            Entry *next = e->next;
            size_t n = e->length;
            Stats *s = mapFind(&total, e->name, n, e->hash);
            if (s != NULL) {
                if (e->stats.min < s->min) {
                    s->min = e->stats.min;
                }
                if (e->stats.max > s->max) {
                    s->max = e->stats.max;
                }
                s->sum += e->stats.sum;
                s->count += e->stats.count;
            } else {
                mapPut(&total, e->name, n, e->hash, e->stats);
            }
            free(e);
            e = next;
        }
    }
    mutexUnlock(&totalLock);
    free(stats.slots);
    return THREAD_DONE;
}

static int byName(const void *a, const void *b) {
    return strcmp((*(Entry *const *)a)->name, (*(Entry *const *)b)->name);
}

int main(int argc, char **argv) {
    if (argc < 2) {
        return 1;
    }
    enum { workers = 4 };
    FILE *whole = fopen(argv[1], "rb");
    if (whole == NULL) {
        return 1;
    }
    seek64(whole, 0, SEEK_END);
    const int64_t size = tell64(whole);
    fclose(whole);
    mutexInit(&totalLock);

    Thread group[workers];
    Part parts[workers];
    for (int t = 0; t < workers; t++) {
        parts[t].path = argv[1];
        parts[t].start = size * t / workers;
        parts[t].end = size * (t + 1) / workers;
        threadStart(&group[t], worker, &parts[t]);
    }
    for (int t = 0; t < workers; t++) {
        threadJoin(group[t]);
    }

    Entry **names = malloc((total.size + 1) * sizeof *names);
    size_t count = 0;
    for (size_t i = 0; i < total.room; i++) {
        for (Entry *e = total.slots[i]; e != NULL; e = e->next) {
            names[count++] = e;
        }
    }
    qsort(names, count, sizeof *names, byName);
    putchar('{');
    for (size_t i = 0; i < count; i++) {
        const Stats *s = &names[i]->stats;
        // The mean, rounded to the nearest tenth, a half upwards: floor((2 sum + count) / (2 count)).
        int64_t twice = 2 * s->sum + s->count;
        int64_t mean = twice / (2 * s->count);
        if (twice < 0 && twice % (2 * s->count) != 0) {
            mean--;
        }
        if (i > 0) {
            fputs(", ", stdout);
        }
        fputs(names[i]->name, stdout);
        putchar('=');
        printTenths(s->min);
        putchar('/');
        printTenths(mean);
        putchar('/');
        printTenths(s->max);
    }
    puts("}");
    return 0;
}
