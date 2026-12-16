// Continuous numerical exclusion of entire split-position intervals.
#include "h12rational.cpp"
#include <Eigen/Geometry>
#include <array>

static Matrix cofactor(const Matrix &d) {
  Matrix c;
  for (int i = 0; i < 3; i++)
    c.row(i) = d.row((i + 1) % 3).cross(d.row((i + 2) % 3));
  return c;
}

// A moving edge point is a rank-one update. The matrix, all its minors
// and the determinant are affine over [0,1]. The spectral norm is bounded
// below on each subinterval by its center minus the Frobenius radius.
// We use scale-relative allowances rather than calling SVD interval-exact.
struct Affine {
  Matrix A, B, C, D;
  double slope, cslope, scale, det0, det1;
  void init(const Matrix &left, const Matrix &right) {
    A = left;
    B = right - left;
    C = cofactor(left);
    D = cofactor(right) - C;
    slope = B.norm();
    cslope = D.norm();
    scale = std::max(left.norm(), right.norm());
    det0 = left.determinant();
    det1 = right.determinant();
  }
  bool impossible(double mid, double radius) const {
    double dmax = std::abs((1 - mid) * det0 + mid * det1) +
                  radius * std::abs(det1 - det0) +
                  4e-14 * scale * scale * scale;
    Matrix m = A + mid * B, c = C + mid * D;
    double a = Eigen::JacobiSVD<Matrix>(m).singularValues()[0] -
               radius * slope - 4e-14 * scale;
    double b = Eigen::JacobiSVD<Matrix>(c).singularValues()[0] -
               radius * cslope - 4e-14 * scale * scale;
    return a > 0 && b > 0 && std::isfinite(a * b) && a * b > 1000001. * dmax;
  }
};

struct Child {
  std::array<Affine, 5> q;
  Child(Tetrahedron whole, int a, int b, bool left) {
    auto x = whole, y = whole;
    if (left)
      x.row(b) = whole.row(a);
    else
      y.row(a) = whole.row(b);
    for (int anchor = 0; anchor < 4; anchor++) {
      Matrix d, e;
      for (int k = 0; k < 3; k++) {
        d.row(k) = x.row((anchor + 1 + k) % 4) - x.row(anchor);
        e.row(k) = y.row((anchor + 1 + k) % 4) - y.row(anchor);
      }
      if (!anchor)
        q[0].init(inverse_regular * d, inverse_regular * e);
      q[anchor + 1].init(d, e);
    }
  }
  bool impossible(double mid, double radius) const {
    if (q[0].impossible(mid, radius))
      return true;
    for (int j = 1; j <= 4; j++)
      if (!q[j].impossible(mid, radius))
        return false;
    return true;
  }
};

static bool possible(const std::vector<Child> &children, int lo, int hi,
                     int denom, int &visits) {
  ++visits;
  if (visits > 2048)
    return true;
  double mid = (lo + hi) * .5 / denom, radius = (hi - lo) * .5 / denom;
  for (const auto &c : children)
    if (c.impossible(mid, radius))
      return false;
  if (hi - lo <= 1)
    return true;
  int cut = (lo + hi) / 2;
  return possible(children, lo, cut, denom, visits) ||
         possible(children, cut, hi, denom, visits);
}

extern "C" void continuous(const int *cells, const double *v, const double *u,
                           const int *edges, const int *offset,
                           const int *parents, int count, int *out) {
  for (int i = 0; i < count; i++) {
    int a = edges[2 * i], b = edges[2 * i + 1];
    std::vector<Child> tests;
    for (int j = offset[i]; j < offset[i + 1]; j++) {
      const int *row = cells + 4 * parents[j];
      int ia = -1, ib = -1;
      Tetrahedron p, s;
      for (int k = 0; k < 4; k++) {
        if (row[k] == a)
          ia = k;
        if (row[k] == b)
          ib = k;
        p.row(k) = Eigen::Map<const Vector>(v + 3 * row[k]).transpose();
        s.row(k) = Eigen::Map<const Vector>(u + 3 * row[k]).transpose();
      }
      if (ia < 0 || ib < 0)
        std::abort();
      for (bool left : {true, false}) {
        tests.emplace_back(p, ia, ib, left);
        if (p != s)
          tests.emplace_back(s, ia, ib, left);
      }
    }
    int visits = 0;
    bool retain = possible(tests, 0, 65536, 65536, visits);
    out[i] = retain ? visits : -visits;
  }
}
