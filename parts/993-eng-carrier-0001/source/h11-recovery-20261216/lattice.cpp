// Sample the exact dual lattice. Rounding to a lattice point is a search
// heuristic. Every chosen point is rechecked with signed integer arithmetic.
#include "altface.cpp"
#include <numeric>

struct Frame {
  Tetrahedron xx[2][2];
  Coord axes[6];
  bool same;
  int loc[2][3];
  bool init(const int *cells, const int *face, const double *v,
            const double *u) {
    for (auto &q : loc)
      std::fill(q, q + 3, -1);
    for (int t = 0; t < 2; t++)
      for (int j = 0; j < 4; ++j) {
        int n = cells[4 * t + j];
        for (int k = 0; k < 3; k++)
          if (face[k] == n)
            loc[t][k] = j;
        for (int z = 0; z < 2; ++z)
          xx[t][z].row(j) =
              Eigen::Map<const Vector>((z ? u : v) + 3 * n).transpose();
      }
    for (const auto &q : loc)
      if (*std::min_element(q, q + 3) < 0)
        return false;
    same = xx[0][0] == xx[0][1] && xx[1][0] == xx[1][1];
    for (int k = 0; k < (same ? 3 : 6); k++) {
      auto p = (k >= 3 ? u : v) + k % 3;
      if (!axes[k].init(p[3 * face[0]], p[3 * face[1]], p[3 * face[2]]))
        return false;
    }
    return true;
  }
  bool valid(const int64_t *b, double *pt) {
    int64_t d = b[0] + b[1] + b[2], shift = __builtin_ctzll(d),
            odd = d >> shift;
    for (int j = 0; j < (same ? 3 : 6); j++) {
      Int n = 0, k = 0;
      auto &a = axes[j];
      Int coord[] = {a.a, a.b, a.c};
      for (int l = 0; l < 3; l++)
        if (__builtin_mul_overflow(coord[l], Int(b[l]), &k) ||
            __builtin_add_overflow(k, n, &n))
          return false;
      if (odd != 1) {
        if (n % odd)
          return false;
        n /= odd;
      }
      if (n <= -(Int(1) << 125) || n >= (Int(1) << 125))
        return false;
      double f = double(n);
      if (Int(f) != n)
        return false;
      pt[j] = std::ldexp(f, a.exponent - int(shift));
      if (!std::isfinite(pt[j]) ||
          std::ldexp(pt[j], int(shift) - a.exponent) != f)
        return false;
    }
    if (same)
      std::copy(pt, pt + 3, pt + 3);
    if (!token(pt[3]) || !token(pt[4]) || !token(pt[5]))
      return false;
    for (int t = 0; t < 2; t++)
      for (int j = 0; j < 3; j++) {
        int ok = 15;
        for (int z = 0; z < (same ? 1 : 2); ++z) {
          auto xyz = xx[t][z];
          xyz.row(loc[t][j]) = Eigen::Map<Vector>(pt + 3 * z);
          ok &= anchor(xyz, same);
          if (!ok)
            return false;
        }
      }
    return true;
  }
  bool trypt(int64_t d, Int a, Int b, int64_t *answer, double *pt) {
    if (a <= 0 || b <= 0 || a + b >= d)
      return false;
    int64_t g = std::gcd(std::gcd(int64_t(a), int64_t(b)), d);
    int64_t h[] = {(d - int64_t(a + b)) / g, int64_t(a) / g, int64_t(b) / g};
    if (!valid(h, pt))
      return false;
    std::copy(h, h + 3, answer);
    return true;
  }
};
static double halton(int j, int b) {
  double x = 0, s = 1;
  while (j) {
    s /= b;
    x += s * (j % b);
    j /= b;
  }
  return x;
}
extern "C" void trygrid(int lo, int hi, const int *cells, const int *rows,
                        const double *v, const double *u, const int64_t *grids,
                        int64_t *out, double *xyz, int n) {
  for (int q = lo; q < hi; q++) {
    auto g = grids + 5 * q;
    if (!g[0])
      continue;
    Frame f;
    if (!f.init(cells + 8 * q, rows + 5 * q + 2, v, u))
      continue;
    int64_t d = g[0], a = g[1], b = g[2], c = g[3], e = g[4];
    auto answer = out + 3 * q;
    auto pt = xyz + 6 * q;
    double det = double(a) * e - double(b) * c;
    if (!std::isfinite(det) || !det)
      continue;
    for (int j = 1; j <= n && !answer[0]; ++j) {
      double x = halton(j, 2), y = halton(j, 3);
      if (x + y > 1) {
        x = 1 - x;
        y = 1 - y;
      }
      auto r = std::llround(d * (x * e - y * c) / det);
      auto s = std::llround(d * (y * a - x * b) / det);
      Int m = Int(r) * a + Int(s) * c, k = Int(r) * b + Int(s) * e;
      if (f.trypt(d, m, k, answer, pt))
        break;
      if (j <= 4)
        for (int i = -1; i <= 1 && !answer[0]; ++i)
          for (int h = -1; h <= 1 && !answer[0]; ++h)
            f.trypt(d, m + i * a + h * c, k + i * b + h * e, answer, pt);
    }
  }
}
