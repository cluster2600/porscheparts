// H11 candidate generation only. verify_plan.py checks the final partition,
// connected edge links and both actual child orderings independently.
#include <Eigen/Core>
#include <Eigen/LU>
#include <Eigen/SVD>
#include <algorithm>
#include <charconv>
#include <cmath>
#include <vector>

static_assert(sizeof(int) == 4);

// Preserve ascending parent order while indexing the full H10 connectivity.
extern "C" void incidence(const int *cells, int count, int *cursor,
                          int *indices) {
  for (int i = 0; i < count; i++)
    for (int j = 0; j < 4; j++)
      indices[cursor[cells[4 * i + j]]++] = i;
}

extern "C" int stars(const int *cells, const int *edges, int count,
                     const int *offsets, const int *indices, int *starts,
                     int *parents, int capacity) {
  int used = 0;
  for (int i = 0; i < count; i++) {
    int a = edges[2 * i], b = edges[2 * i + 1];
    if (offsets[a + 1] - offsets[a] > offsets[b + 1] - offsets[b])
      std::swap(a, b);
    for (int j = offsets[a]; j < offsets[a + 1]; j++) {
      int p = indices[j];
      const int *row = cells + p * 4;
      if (row[0] == b || row[1] == b || row[2] == b || row[3] == b) {
        if (used >= capacity)
          return -1;
        parents[used++] = p;
      }
    }
    starts[i + 1] = used;
  }
  return 0;
}

using Vector = Eigen::Vector3d;
using Tetrahedron = Eigen::Matrix<double, 4, 3, Eigen::RowMajor>;
using Matrix = Eigen::Matrix3d;
static const Matrix inverse_regular =
    (Matrix() << 1, 0, 0, .5, std::sqrt(.75), 0, .5, 1 / std::sqrt(12.),
     std::sqrt(2. / 3.))
        .finished()
        .inverse();

static double condition(const Matrix &m) {
  Eigen::JacobiSVD<Matrix> svd(m);
  return svd.singularValues()[0] / svd.singularValues()[2];
}

static bool shape(const Tetrahedron &p) {
  Matrix d = p.bottomRows<3>().rowwise() - p.row(0);
  if (!(condition(inverse_regular * d) < 999999.999))
    return false;
  for (int j = 0; j < 4; j++) {
    for (int k = 0; k < 3; k++)
      d.row(k) = p.row((j + 1 + k) % 4) - p.row(j);
    if (condition(d) < 999999.999)
      return true;
  }
  return false;
}

// Put both endpoints on one integer grid. Dividing a weighted sum must
// cancel the odd denominator and leave a binary64-exact significand.
struct Axis {
  using Integer = __int128;
  Integer a, b;
  int exponent;
  bool init(double x, double y) {
    int ex = 0, ey = 0;
    double mx = std::frexp(x, &ex), my = std::frexp(y, &ey);
    if (!x)
      ex = ey;
    if (!y)
      ey = ex;
    if (std::abs(ex - ey) > 55)
      return false;
    int s = std::min(ex, ey);
    exponent = s - 53;
    a = Integer(std::ldexp(mx, 53)) * (Integer(1) << (ex - s));
    b = Integer(std::ldexp(my, 53)) * (Integer(1) << (ey - s));
    return true;
  }
  bool eval(int n, int d, double &x) const {
    Integer num = (d - n) * a + n * b;
    int shift = __builtin_ctz((unsigned)d);
    int odd = d >> shift;
    if (odd != 1) {
      if (num % odd)
        return false;
      num /= odd;
    }
    double val = double(num);
    if (Integer(val) != num)
      return false;
    x = std::ldexp(val, exponent - shift);
    return true;
  }
};

static bool token(double x) {
  char buf[64];
  auto w = std::to_chars(buf, buf + 64, x, std::chars_format::general);
  if (w.ptr - buf - (std::abs(x) < 1.) <= 20)
    return true;
  w = std::to_chars(buf, buf + 64, x, std::chars_format::fixed);
  return w.ec == std::errc{} && w.ptr - buf - (std::abs(x) < 1.) <= 20;
}

// Each output is a fraction index or -1 if the candidate is inadmissible.
// An unsupported endpoint range stops the entire replay.
extern "C" int fractions(const int *cells, const double *original,
                         const double *serialized, const int *edges,
                         const int *offsets, const int *parents, int count,
                         const int *choices, int nchoices, int *out) {
  for (int i = 0; i < count; i++) {
    int a = edges[2 * i], b = edges[2 * i + 1], start = offsets[i],
        k = offsets[i + 1] - start;
    out[i] = -1;
    if (k < 3)
      continue;
    std::vector<int> link, ia(k), ib(k);
    for (int j = 0; j < k; j++)
      for (int l = 0; l < 4; l++) {
        int x = cells[4 * parents[j + start] + l];
        if (x == a)
          ia[j] = l;
        else if (x == b)
          ib[j] = l;
        else
          link.push_back(x);
      }
    std::sort(link.begin(), link.end());
    bool ok = link.size() == 2 * k;
    for (int j = 0; ok && j < 2 * k; j += 2)
      if (link[j] != link[j + 1] || (j > 0 && link[j] == link[j - 1]))
        ok = false;
    if (!ok)
      continue;
    Axis axes[6];
    int axis = 0;
    for (auto frame : {original, serialized})
      for (int j = 0; j < 3; j++)
        if (!axes[axis++].init(frame[3 * a + j], frame[3 * b + j]))
          return -1;
    bool same = true;
    for (int j = 0; j < k; j++)
      for (int l = 0; l < 4; l++) {
        int x = cells[4 * parents[j + start] + l];
        if (Eigen::Map<const Vector>(original + 3 * x) !=
            Eigen::Map<const Vector>(serialized + 3 * x))
          same = false;
      }
    for (int f = 0; f < nchoices; f++) {
      int num = choices[2 * f], den = choices[2 * f + 1];
      Vector points[2];
      ok = true;
      for (int z = 0; ok && z < (same ? 3 : 6); z++)
        if (!axes[z].eval(num, den, points[z / 3][z % 3]))
          ok = false;
      if (!ok)
        continue;
      for (int z = 0; z < 3; z++)
        if (!token(points[same ? 0 : 1][z]))
          ok = false;
      for (int j = 0; ok && j < k; j++)
        for (int z = 0; ok && z < (same ? 1 : 2); z++) {
          Tetrahedron left;
          for (int l = 0; l < 4; l++)
            left.row(l) =
                Eigen::Map<const Vector>((z ? serialized : original) +
                                         3 * cells[4 * parents[j + start] + l])
                    .transpose();
          auto right = left;
          left.row(ib[j]) = points[z].transpose();
          right.row(ia[j]) = points[z].transpose();
          if (!shape(left) || !shape(right))
            ok = false;
        }
      if (ok) {
        out[i] = f;
        break;
      }
    }
  }
  return 0;
}
