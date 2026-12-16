// Two-grid preconditioned CG for nested regular hexahedra.
// clang++ -O3 -std=c++17 -dynamiclib -framework Accelerate nested.cpp -o
// nested.dylib
#define ACCELERATE_NEW_LAPACK
#include <Accelerate/Accelerate.h>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <vector>
using Vec = std::vector<double>;

struct Fine {
  int nodes, elements;
  const int *cell;
  const double *k;
  const int *p;
  const int *width;
  const unsigned char *fixed;
  void action(const Vec &x, Vec &y) const {
    std::fill(y.begin(), y.end(), 0.);
    for (int e = 0; e < elements; e++) {
      const int *v = cell + 8 * e;
      double u[24];
      for (int j = 0; j < 8; j++)
        for (int a = 0; a < 3; a++)
          u[3 * j + a] = x[3 * v[j] + a];
      for (int j = 0; j < 8; j++)
        for (int a = 0; a < 3; a++) {
          double sum = 0;
          const double *r = k + 24 * (j * 3 + a);
          for (int l = 0; l < 24; l++)
            sum += r[l] * u[l];
          y[3 * v[j] + a] += sum;
        }
    }
    clamp(y);
  }
  void clamp(Vec &x) const {
    for (int i = 0; i < nodes; i++)
      if (fixed[i])
        for (int a = 0; a < 3; a++)
          x[3 * i + a] = 0;
  }
  template <class Solver>
  int cg(Solver factor, Vec &coarse, const double *f, double *out,
         double *record) const {
    int n = 3 * nodes;
    Vec diag(n), r(n), x(out, out + n), z(n), d(n), q(n);
    for (int e = 0; e < elements; e++)
      for (int j = 0; j < 8; j++)
        for (int a = 0; a < 3; a++) {
          int id = 3 * j + a;
          diag[3 * cell[e * 8 + j] + a] += k[id * 25];
        }
    auto dot = [&](const Vec &u, const Vec &v) {
      return cblas_ddot(n, u.data(), 1, v.data(), 1);
    };
    auto smooth = [&](const Vec &r, Vec &z) {
      // Symmetric V cycle: pre/post damped Jacobi and an exact Galerkin
      // correction.
      for (int j = 0; j < n; j++)
        z[j] = .44 * r[j] / diag[j];
      action(z, q);
      std::fill(coarse.begin(), coarse.end(), 0.);
      for (int i = 0; i < nodes; i++)
        if (!fixed[i]) {
          for (int t = 0; t < width[i]; t++)
            if (int j = p[i * 8 + t]; j >= 0) {
              for (int a = 0; a < 3; a++)
                coarse[3 * j + a] += (r[3 * i + a] - q[3 * i + a]) / width[i];
            }
        }
      SparseSolve(factor,
                  DenseVector_Double{int(coarse.size()), coarse.data()});
      for (int i = 0; i < nodes; i++)
        if (!fixed[i]) {
          for (int t = 0; t < width[i]; t++)
            if (int j = p[i * 8 + t]; j >= 0) {
              for (int a = 0; a < 3; a++)
                z[3 * i + a] += coarse[3 * j + a] / width[i];
            }
        }
      action(z, q);
      for (int j = 0; j < n; j++)
        z[j] += .44 * (r[j] - q[j]) / diag[j];
    };
    double scale = cblas_dnrm2(n, f, 1);
    if (!(scale > 0))
      return 3;
    action(x, q);
    for (int j = 0; j < n; j++)
      r[j] = f[j] - q[j];
    double last = 0;
    for (int iter = 0; iter <= 90; iter++) {
      double error = std::sqrt(dot(r, r)) / scale;
      if (iter % 5 == 0 || error < 1e-9) {
        printf("iteration %d relative residual %.8g\n", iter, error);
        fflush(stdout);
      }
      if (error < 1e-9) {
        std::copy(x.begin(), x.end(), out);
        record[0] = iter;
        record[1] = error;
        return 0;
      }
      smooth(r, z);
      double rho = dot(r, z);
      if (!(rho > 0))
        return 4;
      for (int j = 0; j < n; j++)
        d[j] = z[j] + (last ? rho / last : 0) * d[j];
      action(d, q);
      double denom = dot(d, q);
      if (!(denom > 0))
        return 5;
      double step = rho / denom;
      for (int j = 0; j < n; j++) {
        x[j] += step * d[j];
        r[j] -= step * q[j];
      }
      last = rho;
    }
    return 6;
  }
};

extern "C" int refine(int n, int nodes, int elements, long *col, int *row,
                      double *matrix, const int *cell, const double *k,
                      const int *p, const int *width,
                      const unsigned char *fixed, const double *rhs,
                      double *out, double *record) {
  if (n <= 0 || n > 250000 || nodes < 1 || nodes > 1500000 || elements < 1 ||
      elements > 1200000)
    return 1;
  for (int i = 0; i < nodes; i++) {
    if (width[i] < 1 || width[i] > 8)
      return 1;
    for (int j = 0; j < width[i]; j++)
      if (p[i * 8 + j] < -1 || p[i * 8 + j] >= n)
        return 1;
  }
  for (int i = 0; i < 8 * elements; i++)
    if (cell[i] < 0 || cell[i] >= nodes)
      return 1;
  SparseAttributes_t attr{};
  attr.kind = SparseSymmetric;
  attr.triangle = SparseLowerTriangle;
  SparseMatrixStructure pattern{n, n, col, row, attr, 3};
  SparseSymbolicFactorOptions cfg{};
  cfg.malloc = malloc;
  cfg.free = free;
  cfg.orderMethod = SparseOrderMetis;
  auto sf = SparseFactor(SparseFactorizationCholesky, pattern, cfg);
  if (sf.status != SparseStatusOK)
    return 2;
  int status = 2;
  if (sf.factorSize_Double + sf.workspaceSize_Double < (3L << 30)) {
    auto factor = SparseFactor(sf, SparseMatrix_Double{pattern, matrix});
    if (factor.status == SparseStatusOK) {
      Fine grid{nodes, elements, cell, k, p, width, fixed};
      Vec coarse(3 * n);
      for (int c = 0; c < 2; c++) {
        status = grid.cg(factor, coarse, rhs + c * 3 * nodes,
                         out + c * 3 * nodes, record + c * 2);
        if (status)
          break;
      }
    }
    SparseCleanup(factor);
  }
  SparseCleanup(sf);
  return status;
}
