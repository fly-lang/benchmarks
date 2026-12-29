// Threads, a mutex and a condition for the C programs: the threads of C11 (<threads.h>) with the
// compiler of Microsoft, the ones of POSIX elsewhere. C has no other standard way that every system
// offers.
#ifndef CTHREADS_H
#define CTHREADS_H

#if defined(_MSC_VER)

#include <threads.h>

typedef thrd_t Thread;
typedef mtx_t Mutex;
typedef cnd_t Condition;
typedef int ThreadResult;
#define THREAD_DONE 0

static inline void threadStart(Thread *t, ThreadResult (*run)(void *), void *arg) { thrd_create(t, run, arg); }
static inline void threadJoin(Thread t) { thrd_join(t, NULL); }
static inline void mutexInit(Mutex *m) { mtx_init(m, mtx_plain); }
static inline void mutexLock(Mutex *m) { mtx_lock(m); }
static inline void mutexUnlock(Mutex *m) { mtx_unlock(m); }
static inline void conditionInit(Condition *c) { cnd_init(c); }
static inline void conditionWait(Condition *c, Mutex *m) { cnd_wait(c, m); }
static inline void conditionOne(Condition *c) { cnd_signal(c); }
static inline void conditionAll(Condition *c) { cnd_broadcast(c); }

#else

#include <pthread.h>

typedef pthread_t Thread;
typedef pthread_mutex_t Mutex;
typedef pthread_cond_t Condition;
typedef void *ThreadResult;
#define THREAD_DONE NULL

static inline void threadStart(Thread *t, ThreadResult (*run)(void *), void *arg) { pthread_create(t, NULL, run, arg); }
static inline void threadJoin(Thread t) { pthread_join(t, NULL); }
static inline void mutexInit(Mutex *m) { pthread_mutex_init(m, NULL); }
static inline void mutexLock(Mutex *m) { pthread_mutex_lock(m); }
static inline void mutexUnlock(Mutex *m) { pthread_mutex_unlock(m); }
static inline void conditionInit(Condition *c) { pthread_cond_init(c, NULL); }
static inline void conditionWait(Condition *c, Mutex *m) { pthread_cond_wait(c, m); }
static inline void conditionOne(Condition *c) { pthread_cond_signal(c); }
static inline void conditionAll(Condition *c) { pthread_cond_broadcast(c); }

#endif

#endif
