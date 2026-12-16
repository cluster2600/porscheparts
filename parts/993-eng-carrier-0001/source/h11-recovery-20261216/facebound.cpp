// Conservative screening, no mesh admission. The only exact arithmetic
// conclusions are the rank-two dyadic congruences in arithmetic().
#include "altface.cpp"
#include <Eigen/Geometry>
#include <array>
#include <cmath>
using Tri = std::array<Vector, 3>;
constexpr double LIMIT = 1000010.;
using I = __int128;
static I gcd128(I a, I b) {
  while (b) {
    I r = a % b;
    a = b;
    b = r;
  }
  return a;
}

// One same-sign coordinate in either frame implies an integral linear
// form r_1 lambda_1 + r_2 lambda_2. For every 2x2 row minor, multiplying
// by its adjugate shows both reduced denominators divide its determinant.
// Entries below 2^61 make each 2x2 determinant safe in signed 128 bits.
static int arithmetic(const Tri *tri, int nf, int cap, Coord *axes,
                      bool &supported) {
  I x[6], y[6], g = 0;
  int n = 0;
  supported = true;
  for (int z = 0; z < nf; z++)
    for (int j = 0; j < 3; ++j) {
      double a = tri[z][0][j], b = tri[z][1][j], c = tri[z][2][j];
      Coord &axis = axes[3 * z + j];
      if (!axis.init(a, b, c) || axis.exponent < -1074) {
        supported = false;
        continue;
      }
      if (!((a > 0 && b > 0 && c > 0) || (a < 0 && b < 0 && c < 0)))
        continue;
      I u = axis.b - axis.a, v = axis.c - axis.a, k = I(1) << 61;
      if (u <= -k || u >= k || v <= -k || v >= k)
        continue;
      for (int h = 0; h < n; ++h) {
        I det = x[h] * v - y[h] * u;
        g = gcd128(g, det < 0 ? -det : det);
      }
      x[n] = u;
      y[n] = v;
      ++n;
    }
  return !g || g > cap ? 0 : int(g);
}

struct Constraint {
  Tri t;
  Tetrahedron whole;
  double radius;
  void init(const Tri &tri, const Vector &a) {
    // Translate before interpolation. Corner bounds must scale with
    // the local simplex, not with distance to the model origin.
    for (int j = 0; j < 3; j++) {
      t[j] = tri[j] - a;
      whole.row(j) = t[j].transpose();
    }
    whole.row(3).setZero();
    radius = 0;
    for (int j = 0; j < 3; ++j)
      radius = std::max(radius, (tri[j] - a).norm());
  }
  // The child replacing corner j leaves the opposite triangle unchanged.
  // The map of a unit regular tetrahedron has norm >= the exact restriction
  // to that triangle. The image of the regular base normal under the
  // transpose has norm child_height / sqrt(2/3), bounding sigma_min.
  double required(int j) const {
    Vector u = t[(j + 1) % 3], v = t[(j + 2) % 3];
    Vector cp = u.cross(v), q = (v - .5 * u) / std::sqrt(.75);
    double a = u.squaredNorm(), b = q.squaredNorm(), c = u.dot(q);
    double stretch = std::sqrt(.5 * (a + b + std::hypot(a - b, 2 * c)));
    double r2 = radius * radius;
    double upper = std::abs(cp.dot(t[j])) + 1.e-13 * r2 * radius;
    double lower = (cp.norm() - 1.e-13 * r2) * (stretch - 1.e-13 * radius);
    double m = std::sqrt(2. / 3.) * lower / (LIMIT * upper);
    if (!(upper > 0 && std::isfinite(m) && cp.norm() > 1.e-13 * r2))
      return 0;
    return std::max(0., m - 1.e-11);
  }
  bool discrete(int j, const Vector &p) const {
    Tetrahedron xyz = whole;
    xyz.row(j) = p.transpose();
    Matrix d = xyz.bottomRows<3>().rowwise() - xyz.row(0);
    double z = condition(inverse_regular * d);
    if (std::isfinite(z) && z > LIMIT)
      return false;
    for (int pivot = 0; pivot < 4; ++pivot) {
      for (int k = 0; k < 3; ++k)
        d.row(k) = xyz.row(pivot ^ (k + 1)) - xyz.row(pivot);
      z = condition(d);
      if (!std::isfinite(z) || z <= LIMIT)
        return true;
    }
    return false;
  }
};

// If all three matrices have a common large projection then every
// convex combination has at least that norm. Use a few power iterations
// for each trial direction. Convergence is not required.
using Family = std::array<Matrix, 3>;
static double projection(const Family &f, double error) {
  Matrix mid = (f[0] + f[1] + f[2]) * (1. / 3);
  int best = 0;
  for (int j = 1; j < 3; ++j)
    if (mid.col(j).squaredNorm() > mid.col(best).squaredNorm())
      best = j;
  Vector v = mid.col(best);
  for (int i = 0; i < 3; ++i)
    v = (mid * (mid.transpose() * v)).eval();
  if (!(v.norm() > 1.e-100))
    return 0;
  v.normalize();
  Vector w = mid.transpose() * v;
  if (!(w.norm() > 1.e-100))
    return 0;
  w.normalize();
  double lo = INFINITY;
  for (const auto &a : f)
    lo = std::min(lo, v.dot(a * w));
  return std::isfinite(lo) ? std::max(0., lo - error) : 0;
}
static bool excluded(const Family &m) {
  // M and cof(M) are affine in a single moving row even after fixed
  // preconditioning. kappa(M)=norm(M)*norm(cof(M))/abs(det(M)).
  Family c;
  double scale = 0, det = 0;
  for (int j = 0; j < 3; ++j) {
    for (int k = 0; k < 3; ++k)
      c[j].row(k) = m[j].row((k + 1) % 3).cross(m[j].row((k + 2) % 3));
    scale = std::max(scale, m[j].norm());
    det = std::max(det, std::abs(m[j].determinant()));
  }
  double a = projection(m, 1.e-13 * scale),
         b = projection(c, 1.e-13 * scale * scale);
  double rhs = LIMIT * (det + 1.e-13 * scale * scale * scale);
  return std::isfinite(a * b) && std::isfinite(rhs) && a * b > rhs;
}
static bool possible(const Constraint *z, int k, const Tri &bary, int depth) {
  if (!depth)
    return true;
  bool corner = true;
  for (int r = 0; r < k; ++r) {
    Tri pt;
    for (int a = 0; a < 3; ++a)
      pt[a] = bary[a][0] * z[r].t[0] + bary[a][1] * z[r].t[1] +
              bary[a][2] * z[r].t[2];
    for (int j = 0; j < 3; ++j) {
      if (!z[r].discrete(j, pt[0])) {
        corner = false;
        // The corner feasibility test is a shortcut to avoid testing
        // every bounding family when a point does pass this child.
        bool raw = false;
        for (int pivot = 0; pivot < 4; ++pivot) {
          Family m;
          for (int a = 0; a < 3; ++a) {
            auto xyz = z[r].whole;
            xyz.row(j) = pt[a].transpose();
            for (int b = 0; b < 3; ++b)
              m[a].row(b) = xyz.row(pivot ^ (b + 1)) - xyz.row(pivot);
          }
          if (!excluded(m))
            raw = true;
          if (!pivot) {
            for (auto &a : m)
              a = inverse_regular * a;
            if (excluded(m))
              return false;
          }
          if (raw)
            break;
        }
        if (!raw)
          return false;
      }
    }
  }
  // A feasible corner provides sufficient optimism. Unknown cells get
  // full credit as soon as the recursion budget is exhausted.
  if (corner)
    return true;
  Tri mid;
  for (int a = 0; a < 3; ++a)
    mid[a] = .5 * (bary[(a + 1) % 3] + bary[(a + 2) % 3]);
  for (int a = 0; a < 3; ++a)
    if (possible(z, k, {bary[a], mid[(a + 1) % 3], mid[(a + 2) % 3]},
                 depth - 1))
      return true;
  return possible(z, k, mid, depth - 1);
}

static int one(const int *face, int a, int b, const double *v, const double *u,
               int cap, int depth) {
  Tri t[2];
  Constraint z[4];
  bool same = true;
  for (int j = 0; j < 2; j++) {
    auto f = j ? u : v;
    for (int k = 0; k < 3; ++k)
      t[j][k] = Eigen::Map<const Vector>(f + 3 * face[k]);
    z[2 * j].init(t[j], Eigen::Map<const Vector>(f + 3 * a));
    z[2 * j + 1].init(t[j], Eigen::Map<const Vector>(f + 3 * b));
    if (j)
      same = z[0].whole == z[2].whole && z[1].whole == z[3].whole;
  }
  int nf = same ? 1 : 2, k = nf * 2;
  // Unknown arithmetic is optimistic. Limit all floating operations to
  // local scale ranges appropriate for the archived millimetre coordinates.
  for (int r = 0; r < k; r++)
    if (!(z[r].radius > 1.e-15 && z[r].radius < 1.e10))
      return 2;
  Vector lambda = Vector::Zero();
  for (int r = 0; r < k; ++r)
    for (int j = 0; j < 3; ++j)
      lambda[j] = std::max(lambda[j], z[r].required(j));
  if (lambda.sum() > 1. + 1.e-10)
    return -2;
  Coord axes[6];
  bool valid = false;
  int d = arithmetic(t, nf, cap, axes, valid);
  if (d && d < 3)
    return -3;
  if (d && valid) {
    for (int i = 1; i < d - 1; ++i)
      for (int j = 1; j < d - i; ++j) {
        int h = d - i - j;
        if (i < d * lambda[0] || j < d * lambda[1] || h < d * lambda[2])
          continue;
        bool ok = true;
        for (int r = 0; r < nf && ok; ++r) {
          Vector p;
          for (int c = 0; c < 3 && ok; ++c)
            ok = axes[3 * r + c].eval(i, j, h, p[c]);
          int opposite[2] = {a, b};
          for (int t = 0; t < 2 && ok; ++t)
            for (int q = 0; q < 3 && ok; ++q)
              ok = z[2 * r + t].discrete(
                  q,
                  p - Eigen::Map<const Vector>((r ? u : v) + 3 * opposite[t]));
        }
        if (ok)
          return 1;
      }
    return -4;
  }
  double slack = 1. - lambda.sum();
  if (depth > 0 && slack > 1.e-10) {
    Tri tri;
    for (int j = 0; j < 3; ++j) {
      tri[j] = lambda;
      tri[j][j] += slack;
    }
    if (!possible(z, k, tri, depth))
      return -5;
  }
  return 2;
}

extern "C" int probe_one(const double *v, const double *u, int cap, int depth) {
  int ids[3] = {0, 1, 2};
  return one(ids, 3, 4, v, u, cap, depth);
}

extern "C" int screen_seeds(int lo, int hi, const int *cells, const double *v,
                            const double *u, const int *offsets, const int *ids,
                            const int *seeds, const uint8_t *locked, int cap,
                            int depth, int8_t *status, int *adjacent) {
  for (int q = lo; q < hi; ++q)
    for (int h = 0; h < 4; ++h) {
      int row = q * 4 + h, p = seeds[q],
          face[3] = {cells[4 * p + (h ^ 1)], cells[4 * p + (h ^ 2)],
                     cells[4 * p + (h ^ 3)]};
      int inc = face[0];
      for (int i : face)
        if (offsets[i + 1] - offsets[i] < offsets[inc + 1] - offsets[inc])
          inc = i;
      int r = -1, b = -1;
      for (int a = offsets[inc]; a < offsets[inc + 1]; ++a) {
        int s = ids[a];
        if (s == p)
          continue;
        int common = 0, opposite = -1;
        for (int i = 0; i < 4; ++i) {
          int j = cells[4 * s + i];
          if (j == face[0] || j == face[1] || j == face[2])
            ++common;
          else
            opposite = j;
        }
        if (common == 3) {
          if (r != -1)
            return 1;
          r = s;
          b = opposite;
        }
      }
      if ((r < 0) || locked[r]) {
        status[row] = -1;
        continue;
      }
      adjacent[row] = r;
      status[row] = one(face, cells[4 * p + h], b, v, u, cap, depth);
    }
  return 0;
}
