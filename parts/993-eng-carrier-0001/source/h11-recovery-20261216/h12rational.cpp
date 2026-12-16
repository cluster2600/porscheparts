// Superset of the numerical edge-star operator for every binary64-exact
// rational edge position. Decimal and common-anchor checks are relaxed.
#include "repack.cpp"
#include <cstdint>
#include <numeric>

using Wide = Axis::Integer;
static Wide gcd_wide(Wide a, Wide b) {
  while (b) {
    Wide next = a % b;
    a = b;
    b = next;
  }
  return a;
}

// A same-sign coordinate never gets closer to zero than its nearer endpoint.
// In units of that endpoint's binary64 spacing, every representable point
// is an integer. A reduced denominator therefore divides (b-a). Crossings
// of zero yield no restriction here. Both coordinate frames must agree on t.
static Wide grid(const double *left, const double *right, Axis *axes) {
  Wide D = 0;
  for (int j = 0; j < 6; j++) {
    double x = left[j], y = right[j];
    if (!axes[j].init(x, y))
      return 0;
    if ((x > 0 && y > 0) || (x < 0 && y < 0)) {
      Wide delta = axes[j].b - axes[j].a;
      D = gcd_wide(D, delta < 0 ? -delta : delta);
    }
  }
  return D;
}

extern "C" int test_grid(const double *left, const double *right) {
  Axis axes[6];
  Wide d = grid(left, right, axes);
  return d > 2147483647 ? -1 : int(d);
}

// Allow an extra full unit around 1e6. Non-finite diagnostics cannot
// justify pruning. The ideal regular Jacobian is invariant to the choice
// of the first vertex. The raw Jacobian needs the best of four anchors.
static bool relaxed(const Tetrahedron &p) {
  Matrix d = p.bottomRows<3>().rowwise() - p.row(0);
  double norm = condition(inverse_regular * d);
  if (std::isfinite(norm) && norm > 1000001.)
    return false;
  for (int j = 0; j < 4; j++) {
    for (int k = 0; k < 3; k++)
      d.row(k) = p.row((j + 1 + k) % 4) - p.row(j);
    double raw = condition(d);
    if (!std::isfinite(raw) || raw <= 1000001.)
      return true;
  }
  return false;
}

// Result codes: -2 = open or invalid, -1 = no qualifying fraction, 0 =
// optimistic unrestricted credit. Positive n,d are one surviving position.
extern "C" void rational(const int *t, const double *v, const double *u,
                         const int *edges, const int *starts,
                         const int *parents, int count, int cap, int *out) {
  for (int i = 0; i < count; i++) {
    int a = edges[2 * i], b = edges[2 * i + 1], start = starts[i],
        k = starts[i + 1] - start;
    int *answer = out + 2 * i;
    answer[0] = -2;
    answer[1] = 0;
    if (k < 3)
      continue;
    std::vector<int> link, ia(k), ib(k);
    bool same = true;
    for (int j = 0; j < k; j++)
      for (int l = 0; l < 4; l++) {
        int x = t[4 * parents[start + j] + l];
        if (x == a)
          ia[j] = l;
        else if (x == b)
          ib[j] = l;
        else
          link.push_back(x);
        if (Eigen::Map<const Vector>(v + 3 * x) !=
            Eigen::Map<const Vector>(u + 3 * x))
          same = false;
      }
    std::sort(link.begin(), link.end());
    bool ok = link.size() == 2 * k;
    for (int j = 0; ok && j < 2 * k; j += 2)
      if (link[j] != link[j + 1] || (j > 0 && link[j] == link[j - 1]))
        ok = false;
    if (!ok)
      continue;
    double x[6], y[6];
    for (int j = 0; j < 6; j++) {
      const double *frame = (j < 3 ? v : u);
      x[j] = frame[3 * a + j % 3];
      y[j] = frame[3 * b + j % 3];
    }
    Axis axes[6];
    Wide D = grid(x, y, axes);
    if (!D || D > cap) {
      answer[0] = 0;
      continue;
    }
    answer[0] = -1;
    int d = int(D);
    // Visit midpoint first, then alternate lower and higher positions.
    // Even d: m, m-1, m+1, ... ; odd d: m, m+1, m-1, m+2, ...
    for (int step = 0; step < d - 1; step++) {
      int n =
          d / 2 + ((step % 2 ? -(step + 1) / 2 : step / 2) * (d % 2 ? -1 : 1));
      Vector points[2];
      ok = true;
      for (int j = 0; ok && j < (same ? 3 : 6); j++)
        if (!axes[j].eval(n, d, points[j / 3][j % 3]))
          ok = false;
      if (!ok)
        continue;
      for (int j = 0; ok && j < k; j++)
        for (int z = 0; ok && z < (same ? 1 : 2); z++) {
          Tetrahedron left;
          for (int l = 0; l < 4; l++)
            left.row(l) = Eigen::Map<const Vector>(
                              (z ? u : v) + 3 * t[4 * parents[start + j] + l])
                              .transpose();
          auto right = left;
          left.row(ib[j]) = points[z].transpose();
          right.row(ia[j]) = points[z].transpose();
          if (!relaxed(left) || !relaxed(right))
            ok = false;
        }
      if (ok) {
        int common = std::gcd(n, d);
        answer[0] = n / common;
        answer[1] = d / common;
        break;
      }
    }
  }
}
