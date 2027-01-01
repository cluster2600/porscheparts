// Serial worker execution for tiny Linux test problems.
#pragma once
#include <cstddef>

#ifndef __APPLE__
constexpr int QOS_CLASS_USER_INITIATED = 0;
#endif
inline int dispatch_get_global_queue(int, int) { return 0; }
inline void dispatch_apply_f(size_t count, int, void *context,
                             void (*worker)(void *, size_t)) {
  for (size_t i = 0; i < count; i++)
    worker(context, i);
}
