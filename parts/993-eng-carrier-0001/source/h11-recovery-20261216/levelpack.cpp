// Candidate packs on a verified source level. Reuse frozen split and geometry
// helpers.
#include "h12select.cpp"

extern "C" int levelpack(int m, int cells, const int64_t *starts,
                         const int *parents, const double *weights,
                         const uint8_t *skip, double gravity, double price,
                         double node, int focus, int rounds, uint8_t *result,
                         double *trace) {
  try {
    Packing s{starts, parents};
    s.owner.assign(cells, -1);
    s.selected.resize(m);
    s.scores.resize(m);
    s.value.resize(m);
    s.degree.resize(cells);
    s.incident.resize(cells);
    std::vector<double> priority(m);
    std::vector<int> order;
    order.reserve(m);
    for (int i = 0; i < m; ++i)
      if (!skip[i]) {
        Price score{};
        for (int j = starts[i]; j < starts[i + 1]; ++j) {
          int p = parents[j];
          if (p < 0 || p >= cells)
            return 1;
          for (int k = 0; k < 3; ++k)
            score[k] += weights[3 * p + k];
        }
        s.scores[i] = score;
        double benefit = score[0] * gravity + score[1] * (1 - gravity);
        double cost = s.count(i) + node;
        s.value[i] = benefit - price * cost;
        priority[i] = benefit / cost;
        if (s.value[i] > 0) {
          // Only positive-utility stars participate in local exchange.
          for (int j = starts[i]; j < starts[i + 1]; ++j) {
            int p = parents[j];
            if (s.degree[p] >= 6)
              return 2;
            s.incident[p][s.degree[p]++] = i;
          }
        }
        order.push_back(i);
      }
    std::sort(order.begin(), order.end(), [&](int a, int b) {
      return priority[a] == priority[b] ? a < b : priority[a] > priority[b];
    });
    int total = int(order.size());
    auto note = [&](int j, int changes) {
      trace[6 * j] = s.stars;
      trace[6 * j + 1] = s.splits;
      trace[6 * j + 2] = changes;
      for (int k = 0; k < 3; ++k)
        trace[6 * j + 3 + k] = s.coverage[k];
    };
    int step = 0, stop = std::min(total, focus);
    int profitable = 0;
    while (profitable < total && s.value[order[profitable]] > 0)
      ++profitable;
    stop = std::min(stop, profitable);
    for (int j = 0; j < stop; ++j) {
      int i = order[j];
      if (s.fits(i))
        s.set(i, true);
    }
    note(step++, 0);
    for (int pass = 0; pass < rounds; ++pass) {
      int changes = 0;
      for (int j = 0; j < stop; ++j)
        changes += s.exchange(order[j], priority);
      note(step++, changes);
      if (!changes)
        break;
    }
    if (!s.done()) {
      for (int j = 0; j < total && !s.done(); ++j)
        if (s.fits(order[j]))
          s.set(order[j], true);
      note(step++, 0);
    }
    if (s.done()) {
      for (auto it = order.rbegin(); it != order.rend(); ++it)
        if (s.selected[*it]) {
          int i = *it;
          bool keep = false;
          for (int k = 0; k < 3; ++k)
            keep |= (s.coverage[k] - s.scores[i][k] < s.goal);
          if (!keep)
            s.set(i, false);
        }
    }
    note(step, 0);
    std::copy(s.selected.begin(), s.selected.end(), result);
  } catch (...) {
    return 3;
  }
  return 0;
}
