// words — 400 texts of 2 000 lines of 10 words, counted by 4 threads.
//
// The main thread sends the number of each text on a queue of 16 places. A worker takes a number,
// builds that text by appending, splits it into lines and words and counts them in a map of its
// own; when the queue is closed it adds its map to the shared one, under a mutex.
//
// C has no string that grows, no list and no map: the three are written here, as small as the
// program needs them. The steps are the ones of the other languages: the text is built whole, a
// line and a word are copies of their own, as the strings a `split` returns.
#define _POSIX_C_SOURCE 200809L
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "cthreads.h"

// A queue with a limit, a mutex and two conditions.
typedef struct {
    Mutex m;
    Condition notFull, notEmpty;
    int queue[16];
    int first, count, closed;
} Channel;

static void channelInit(Channel *c) {
    mutexInit(&c->m);
    conditionInit(&c->notFull);
    conditionInit(&c->notEmpty);
    c->first = 0;
    c->count = 0;
    c->closed = 0;
}

static void channelSend(Channel *c, int v) {
    mutexLock(&c->m);
    while (c->count == 16) {
        conditionWait(&c->notFull, &c->m);
    }
    c->queue[(c->first + c->count) % 16] = v;
    c->count++;
    conditionOne(&c->notEmpty);
    mutexUnlock(&c->m);
}

static int channelReceive(Channel *c, int *v) {
    mutexLock(&c->m);
    while (c->count == 0 && !c->closed) {
        conditionWait(&c->notEmpty, &c->m);
    }
    if (c->count == 0) {
        mutexUnlock(&c->m);
        return 0;
    }
    *v = c->queue[c->first];
    c->first = (c->first + 1) % 16;
    c->count--;
    conditionOne(&c->notFull);
    mutexUnlock(&c->m);
    return 1;
}

static void channelClose(Channel *c) {
    mutexLock(&c->m);
    c->closed = 1;
    conditionAll(&c->notEmpty);
    mutexUnlock(&c->m);
}

// A text that grows by appending.
typedef struct {
    char *data;
    size_t size, room;
} Text;

static void textAppend(Text *t, const char *s, size_t n) {
    if (t->size + n + 1 > t->room) {
        t->room = t->room == 0 ? 64 : t->room * 2;
        while (t->size + n + 1 > t->room) {
            t->room *= 2;
        }
        t->data = realloc(t->data, t->room);
    }
    memcpy(t->data + t->size, s, n);
    t->size += n;
    t->data[t->size] = 0;
}

// "w" and the digits of v, written at the end of `word` (32 bytes); returns where they start.
static char *wordOf(char *word, int64_t v) {
    char *p = word + 31;
    *p = 0;
    do {
        *--p = (char)('0' + v % 10);
        v /= 10;
    } while (v > 0);
    *--p = 'w';
    return p;
}

static Text buildText(int index) {
    Text text = {NULL, 0, 0};
    char word[32];
    int64_t x = index + 1;
    for (int line = 0; line < 2000; line++) {
        for (int w = 0; w < 10; w++) {
            x = x * 48271 % 2147483647;
            if (w > 0) {
                textAppend(&text, " ", 1);
            }
            char *w0 = wordOf(word, x % 200000);
            textAppend(&text, w0, (size_t)(word + 31 - w0));
        }
        textAppend(&text, "\n", 1);
    }
    return text;
}

// The parts of s between the separators, each a copy of its own; the caller frees them.
typedef struct {
    char **items;
    size_t count, room;
} Parts;

static void partsAdd(Parts *p, const char *s, size_t n) {
    if (p->count == p->room) {
        p->room = p->room == 0 ? 16 : p->room * 2;
        p->items = realloc(p->items, p->room * sizeof *p->items);
    }
    char *copy = malloc(n + 1);
    memcpy(copy, s, n);
    copy[n] = 0;
    p->items[p->count++] = copy;
}

static Parts split(const char *s, char sep) {
    Parts parts = {NULL, 0, 0};
    const char *start = s;
    for (const char *end = strchr(start, sep); end != NULL; end = strchr(start, sep)) {
        partsAdd(&parts, start, (size_t)(end - start));
        start = end + 1;
    }
    partsAdd(&parts, start, strlen(start));
    return parts;
}

static void partsFree(Parts *p) {
    for (size_t i = 0; i < p->count; i++) {
        free(p->items[i]);
    }
    free(p->items);
}

// A map from a word to its count: a table of chains that doubles when it is full.
typedef struct Entry {
    struct Entry *next;
    uint64_t hash;
    int count;
    char word[];
} Entry;

typedef struct {
    Entry **slots;
    size_t size, room;
} Map;

static uint64_t hashOf(const char *s) {
    uint64_t h = 14695981039346656037u;
    for (; *s; s++) {
        h = (h ^ (unsigned char)*s) * 1099511628211u;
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

static void mapAddHashed(Map *m, const char *word, uint64_t h, int count) {
    if (m->room > 0) {
        for (Entry *e = m->slots[h & (m->room - 1)]; e != NULL; e = e->next) {
            if (e->hash == h && strcmp(e->word, word) == 0) {
                e->count += count;
                return;
            }
        }
    }
    if (m->size == m->room) {
        mapGrow(m);
    }
    size_t n = strlen(word);
    Entry *e = malloc(sizeof *e + n + 1);
    memcpy(e->word, word, n + 1);
    e->hash = h;
    e->count = count;
    e->next = m->slots[h & (m->room - 1)];
    m->slots[h & (m->room - 1)] = e;
    m->size++;
}

static void mapAdd(Map *m, const char *word, int count) {
    mapAddHashed(m, word, hashOf(word), count);
}

static void countText(const char *text, Map *counts) {
    Parts lines = split(text, '\n');
    for (size_t i = 0; i < lines.count; i++) {
        if (lines.items[i][0] == 0) {
            continue;
        }
        Parts words = split(lines.items[i], ' ');
        for (size_t w = 0; w < words.count; w++) {
            mapAdd(counts, words.items[w], 1);
        }
        partsFree(&words);
    }
    partsFree(&lines);
}

static Channel jobs;
static Mutex totalLock;
static Map total;

static ThreadResult worker(void *arg) {
    (void)arg;
    Map counts = {NULL, 0, 0};
    int index;
    while (channelReceive(&jobs, &index)) {
        Text text = buildText(index);
        countText(text.data, &counts);
        free(text.data);
    }
    mutexLock(&totalLock);
    for (size_t i = 0; i < counts.room; i++) {
        for (Entry *e = counts.slots[i]; e != NULL;) {
            Entry *next = e->next;
            mapAddHashed(&total, e->word, e->hash, e->count);
            free(e);
            e = next;
        }
    }
    mutexUnlock(&totalLock);
    free(counts.slots);
    return THREAD_DONE;
}

int main(void) {
    enum { texts = 400, workers = 4 };
    channelInit(&jobs);
    mutexInit(&totalLock);

    Thread group[workers];
    for (int t = 0; t < workers; t++) {
        threadStart(&group[t], worker, NULL);
    }
    for (int i = 0; i < texts; i++) {
        channelSend(&jobs, i);
    }
    channelClose(&jobs);
    for (int t = 0; t < workers; t++) {
        threadJoin(group[t]);
    }

    int64_t words = 0;
    int64_t squares = 0;
    for (size_t i = 0; i < total.room; i++) {
        for (Entry *e = total.slots[i]; e != NULL; e = e->next) {
            words += e->count;
            squares += (int64_t)e->count * e->count;
        }
    }
    printf("words texts=%d words=%" PRId64 " distinct=%zu squares=%" PRId64 "\n", texts, words, total.size,
           squares);
    return 0;
}
