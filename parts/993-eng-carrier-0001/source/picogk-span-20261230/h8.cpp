// Copyright (c) 2026 Maxime Grenu. All rights reserved.
// Adapted from this project's picogk-whole-20261216/hexa.cpp (4a9e1b41).
// Scan binary STL and factor the constrained H8 stiffness once for all loads.
#include <Accelerate/Accelerate.h>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <vector>

// The caller provides sorted centre coordinates plus a terminal z sentinel.
// Each vertical scan line must close and its winding number must be 0 or 1.
extern "C" int scan(const uint8_t *src, int count, int nx, int ny, int nz,
                    const double *x, const double *y, const double *z,
                    int32_t *events) {
  for (int t = 0; t < count; t++, src += 50) {
    float v[3][3];
    std::memcpy(v, src + 12, sizeof(v));
    auto low = [&](int k) { return std::min({v[0][k], v[1][k], v[2][k]}); };
    auto high = [&](int k) { return std::max({v[0][k], v[1][k], v[2][k]}); };
    int start = std::lower_bound(x, x + nx, low(0)) - x;
    if (start == nx || x[start] > high(0))
      continue;
    int bottom = std::lower_bound(y, y + ny, low(1)) - y;
    if (bottom == ny || y[bottom] > high(1))
      continue;
    auto edge = [&](int a, int b, double px, double py) {
      return (double(v[b][0]) - v[a][0]) * (py - v[a][1]) -
             (double(v[b][1]) - v[a][1]) * (px - v[a][0]);
    };
    double area = edge(0, 1, v[2][0], v[2][1]);
    if (area == 0)
      continue;
    for (int i = start; i < nx && x[i] <= high(0); i++)
      for (int j = bottom; j < ny && y[j] <= high(1); j++) {
        double h = 0;
        bool hit = true;
        for (int a = 0; a < 3; a++) {
          int b = (a + 1) % 3, c = (a + 2) % 3;
          double w = edge(a, b, x[i], y[j]) / area;
          // Break ties on a projected edge using one common orientation.
          int u = area > 0 ? a : b, d = area > 0 ? b : a;
          if (w < 0 || (w == 0 && (v[u][1] > v[d][1] || (v[u][1] == v[d][1] &&
                                                         v[u][0] > v[d][0])))) {
            hit = false;
            break;
          }
          h += w * v[c][2];
        }
        if (!hit)
          continue;
        int k = std::lower_bound(z, z + nz, h) - z;
        events[(i * ny + j) * (nz + 1) + k] += area < 0 ? 1 : -1;
      }
  }
  for (int line = 0; line < nx * ny; line++) {
    int winding = 0;
    for (int k = 0; k <= nz; k++) {
      auto &q = events[line * (nz + 1) + k];
      winding += q;
      if (winding < 0 || winding > 1 || (k == nz && winding))
        return 1;
      q = winding;
    }
  }
  return 0;
}

// The eight nodes of each brick must be in ascending global grid order.
// Negative entries are prescribed, all remaining entries are free-node IDs.
static int solve_impl(int n, int ne, const int *cells, const double *stiffness,
                      double *rhs, long *size, int cases, long stride) {
  if (cases < 1 || cases > 9 || n <= 0 || n > 333333 || ne <= 0 ||
      ne > 333333)
    return 1;
  std::vector<long> col(n + 1);
  for (int t = 0; t < ne; t++) {
    auto v = cells + 8 * t;
    int prev = -1;
    for (int j = 0; j < 8; j++)
      if (v[j] >= 0) {
        if (v[j] <= prev || v[j] >= n)
          return 2;
        prev = v[j];
        for (int i = j; i < 8; i++)
          if (v[i] >= 0)
            ++col[v[j] + 1];
      }
  }
  for (int i = 0; i < n; i++)
    col[i + 1] += col[i];
  std::vector<int> row(col.back());
  auto pos = col;
  for (int t = 0; t < ne; t++) {
    auto v = cells + 8 * t;
    for (int j = 0; j < 8; j++)
      if (v[j] >= 0)
        for (int i = j; i < 8; i++)
          if (v[i] >= 0)
            row[pos[v[j]]++] = v[i];
  }
  long nnz = 0;
  for (int i = 0; i < n; i++) {
    auto a = row.begin() + col[i], b = row.begin() + col[i + 1];
    if (a == b)
      return 3;
    std::sort(a, b);
    b = std::unique(a, b);
    col[i] = nnz;
    for (; a != b; ++a)
      row[nnz++] = *a;
  }
  col[n] = nnz;
  SparseAttributes_t attr{};
  attr.kind = SparseSymmetric;
  attr.triangle = SparseLowerTriangle;
  SparseMatrixStructure pattern{n, n, col.data(), row.data(), attr, 3};
  SparseSymbolicFactorOptions cfg{};
  cfg.malloc = malloc;
  cfg.free = free;
  cfg.orderMethod = SparseOrderMetis;
  auto sf = SparseFactor(SparseFactorizationCholesky, pattern, cfg);
  if (sf.status != SparseStatusOK)
    return 4;
  size[0] = sf.factorSize_Double;
  size[1] = sf.workspaceSize_Double;
  size[2] = nnz * 72;
  int status = 5;
  if (size[0] + size[1] + size[2] < (long(6) << 30)) {
    std::vector<double> matrix(nnz * 9);
    for (int t = 0; t < ne; t++) {
      auto v = cells + 8 * t;
      auto ke = stiffness + stride * t;
      for (int j = 0; j < 8; j++)
        if (v[j] >= 0)
          for (int i = j; i < 8; i++)
            if (v[i] >= 0) {
              auto k = std::lower_bound(row.begin() + col[v[j]],
                                        row.begin() + col[v[j] + 1], v[i]) -
                       row.begin();
              for (int a = 0; a < 3; a++)
                for (int b = 0; b < 3; b++)
                  matrix[9 * k + 3 * b + a] += ke[24 * (3 * i + a) + 3 * j + b];
            }
    }
    SparseMatrix_Double k{pattern, matrix.data()};
    SparseNumericFactorOptions opts{SparseDefaultControl, SparseScalingDefault,
                                    nullptr, .01, 1e-4 * __DBL_EPSILON__};
    void *factor_data = malloc(size[0]), *work = malloc(size[1]);
    if (!factor_data || !work) {
      free(factor_data);
      free(work);
      SparseCleanup(sf);
      return 7;
    }
    auto factor = SparseFactor(sf, k, opts, factor_data, work);
    free(work);
    status = 6;
    if (factor.status == SparseStatusOK) {
      for (int c = 0; c < cases; c++)
        SparseSolve(factor, DenseVector_Double{3 * n, rhs + 3 * n * c});
      status = 0;
    }
    SparseCleanup(factor);
    free(factor_data);
  }
  SparseCleanup(sf);
  return status;
}

extern "C" int solve(int n, int ne, const int *cells, const double *ke,
                     double *rhs, long *size, int cases) {
  return solve_impl(n, ne, cells, ke, rhs, size, cases, 0);
}

// One contiguous symmetric 24 by 24 block per cell in connectivity order.
extern "C" int solve_variable(int n, int ne, const int *cells, const double *ke,
                              double *rhs, long *size, int cases) {
  return solve_impl(n, ne, cells, ke, rhs, size, cases, 24 * 24);
}
