// Three-level geometric preconditioner adapted from nested.cpp and
// three_level.cpp at 4a9e1b41.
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
  // Zero shares one matrix. A variable grid stores a full block per cell.
  long stride = 0;
  const double *block(int e) const { return k + stride * e; }

  void clamp(Vec &x) const {
    for (int i = 0; i < nodes; i++)
      if (fixed[i])
        for (int a = 0; a < 3; a++)
          x[3 * i + a] = 0;
  }
};
#include <dispatch/dispatch.h>

namespace {
struct Grid {
  Fine mesh;
  Vec inverse;
  int ends[9]{};

  Grid(Fine m) : mesh(m), inverse(3 * m.nodes, 0.) {
    for (int e = 0; e < m.elements; e++) {
      auto ke = m.block(e);
      for (int i = 0; i < 8; i++)
        for (int a = 0; a < 3; a++)
          inverse[3 * m.cell[8 * e + i] + a] += ke[25 * (3 * i + a)];
    }
    const double relaxation = m.stride ? .33 : .44;
    for (double &v : inverse)
      v = relaxation / v;
    // In lexicographic node order, no two non-adjacent slabs may share a node.
    // Use two colours. Fall back to one slab for a small or unsorted input.
    for (int i = 0; i <= 8; i++)
      ends[i] = i * m.elements / 8;
    int maxnode = -1;
    for (int i = 0; i < 8; i++) {
      int limit = i < 6 ? m.cell[8 * ends[i + 2]] : m.nodes;
      for (int j = 8 * ends[i]; j < 8 * ends[i + 1]; j++)
        maxnode = std::max(maxnode, m.cell[j]);
      if (maxnode >= limit || m.elements < 10000) {
        std::fill(ends + 1, ends + 9, m.elements);
        break;
      }
    }
  }
  struct Job {
    const Grid *grid;
    const double *x;
    double *y;
    int color;
  };
  static void multiply(void *arg, size_t worker) {
    auto &job = *static_cast<Job *>(arg);
    int slab = job.color + 2 * worker;
    auto &m = job.grid->mesh;
    for (int e = job.grid->ends[slab]; e < job.grid->ends[slab + 1]; e++) {
      auto v = m.cell + 8 * e;
      auto ke = m.block(e);
      // K is symmetric. Accumulating columns enables packed FP64 operations.
      double r[24]{};
      for (int j = 0; j < 24; j++) {
        double s = job.x[3 * v[j / 3] + j % 3];
        for (int i = 0; i < 24; i++)
          r[i] += s * ke[24 * j + i];
      }
      for (int i = 0; i < 24; i++)
        job.y[3 * v[i / 3] + i % 3] += r[i];
    }
  }
  void action(const Vec &x, Vec &y) const {
    std::fill(y.begin(), y.end(), 0.);
    Job job{this, x.data(), y.data(), 0};
    if (ends[1] == mesh.elements)
      multiply(&job, 0);
    else
      for (; job.color < 2; job.color++)
        dispatch_apply_f(4,
                         dispatch_get_global_queue(QOS_CLASS_USER_INITIATED, 0),
                         &job, multiply);
    mesh.clamp(y);
  }
  template <class Solver>
  void cycle(Solver next, const Vec &r, Vec &z, Vec &tmp, Vec &coarse) const {
    auto &m = mesh;
    for (size_t j = 0; j < r.size(); j++)
      z[j] = inverse[j] * r[j];
    action(z, tmp);
    std::fill(coarse.begin(), coarse.end(), 0.);
    for (int i = 0; i < m.nodes; i++)
      if (!m.fixed[i]) {
        double val[3];
        for (int a = 0; a < 3; a++)
          val[a] = (r[3 * i + a] - tmp[3 * i + a]) / m.width[i];
        for (int t = 0; t < m.width[i]; t++)
          if (int k = m.p[8 * i + t]; k >= 0)
            for (int a = 0; a < 3; a++)
              coarse[3 * k + a] += val[a];
      }
    next(coarse);
    for (int i = 0; i < m.nodes; i++)
      if (!m.fixed[i]) {
        double val[3]{};
        for (int t = 0; t < m.width[i]; t++)
          if (int k = m.p[8 * i + t]; k >= 0)
            for (int a = 0; a < 3; a++)
              val[a] += coarse[3 * k + a];
        for (int a = 0; a < 3; a++)
          z[3 * i + a] += val[a] / m.width[i];
      }
    action(z, tmp);
    for (size_t j = 0; j < r.size(); j++)
      z[j] += inverse[j] * (r[j] - tmp[j]);
  }
};

template <class Solver>
int run(Solver factor, int nf, const Grid *middle, const Grid &fine,
        const double *f, double *x, double *record) {
  int n = 3 * fine.mesh.nodes, nm = middle ? 3 * middle->mesh.nodes : 3 * nf;
  Vec coarse(3 * nf), mid(nm), mz(nm), mq(nm), r(n), z(n), d(n), q(n);
  auto direct = [&](Vec &v) {
    SparseSolve(factor, DenseVector_Double{3 * nf, v.data()});
  };
  auto approximate = [&](Vec &v) {
    if (!middle)
      return direct(v);
    middle->cycle(direct, v, mz, mq, coarse);
    v.swap(mz);
  };
  for (int c = 0; c < 2; c++, f += n, x += n, record += 2) {
    double scale = cblas_dnrm2(n, f, 1);
    if (!(scale > 0))
      return 3;
    std::copy(x, x + n, z.begin());
    fine.action(z, q);
    for (int j = 0; j < n; j++)
      r[j] = f[j] - q[j];
    double last = 0;
    for (int iter = 0; iter <= 90; iter++) {
      double residual = cblas_dnrm2(n, r.data(), 1) / scale;
      printf("case %d iteration %d residual %.9g\n", c, iter, residual);
      fflush(stdout);
      if (residual < 1e-9) {
        record[0] = iter;
        record[1] = residual;
        break;
      }
      if (iter == 90)
        return 6;
      fine.cycle(approximate, r, z, q, mid);
      double rho = cblas_ddot(n, r.data(), 1, z.data(), 1);
      if (!(rho > 0))
        return 4;
      double beta = last ? rho / last : 0;
      if (!iter)
        std::fill(d.begin(), d.end(), 0.);
      for (int j = 0; j < n; j++)
        d[j] = z[j] + beta * d[j];
      fine.action(d, q);
      double denom = cblas_ddot(n, d.data(), 1, q.data(), 1);
      if (!(denom > 0))
        return 5;
      double alpha = rho / denom;
      for (int j = 0; j < n; j++) {
        x[j] += alpha * d[j];
        r[j] -= alpha * q[j];
      }
      last = rho;
    }
  }
  return 0;
}
bool validate(const Fine &m, int previous) {
  if (m.nodes < 1 || m.nodes > 8000000 || m.elements < 1 ||
      m.elements > 6000000)
    return false;
  for (int i = 0; i < m.nodes; i++) {
    if (m.width[i] < 1 || m.width[i] > 8)
      return false;
    for (int j = 0; j < m.width[i]; j++)
      if (m.p[8 * i + j] < -1 || m.p[8 * i + j] >= previous)
        return false;
  }
  for (int e = 0; e < m.elements; e++)
    for (int j = 0; j < 8; j++)
      if (m.cell[e * 8 + j] < 0 || m.cell[e * 8 + j] >= m.nodes ||
          (j && m.cell[e * 8 + j] <= m.cell[e * 8 + j - 1]) ||
          (!j && e && m.cell[e * 8] < m.cell[e * 8 - 8]))
        return false;
  return true;
}
} // namespace

static int factorize(int n, int nm, int em, int nf, int ef, long *col, int *row,
                     double *mat, int *cm, double *km, int *pm, int *wm,
                     unsigned char *fm, int *cf, double *kf, int *pf, int *wf,
                     unsigned char *ff, const double *f, double *x,
                     double *record, long stride = 0) {
  Fine mid{nm, em, cm, km, pm, wm, fm}, fine{nf, ef, cf, kf, pf, wf, ff, stride};
  if (n < 1 || n > 250000 || (nm && !validate(mid, n)) ||
      !validate(fine, nm ? nm : n))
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
  if (sf.factorSize_Double + sf.workspaceSize_Double < (5L << 30)) {
    auto factor = SparseFactor(sf, SparseMatrix_Double{pattern, mat});
    if (factor.status == SparseStatusOK) {
      if (nm) {
        Grid middle(mid);
        status = run(factor, n, &middle, Grid(fine), f, x, record);
      } else {
        status = run(factor, n, nullptr, Grid(fine), f, x, record);
      }
    }
    SparseCleanup(factor);
  }
  SparseCleanup(sf);
  return status;
}

extern "C" int three_level(int n, int nm, int em, int nf, int ef, long *col,
                           int *row, double *mat, int *cm, double *km, int *pm,
                           int *wm, unsigned char *fm, int *cf, double *kf,
                           int *pf, int *wf, unsigned char *ff, const double *f,
                           double *x, double *record) {
  return factorize(n, nm, em, nf, ef, col, row, mat, cm, km, pm, wm, fm, cf, kf,
                   pf, wf, ff, f, x, record);
}

extern "C" int two_level(int n, int nf, int ef, long *col, int *row,
                         double *mat, int *cf, double *kf, int *pf, int *wf,
                         unsigned char *ff, const double *f, double *x,
                         double *record) {
  return factorize(n, 0, 0, nf, ef, col, row, mat, nullptr, nullptr, nullptr,
                   nullptr, nullptr, cf, kf, pf, wf, ff, f, x, record);
}

extern "C" int two_variable(int n, int nf, int ef, long *col, int *row,
                            double *mat, int *cf, double *kf, int *pf, int *wf,
                            unsigned char *ff, const double *f, double *x,
                            double *record) {
  return factorize(n, 0, 0, nf, ef, col, row, mat, nullptr, nullptr, nullptr,
                   nullptr, nullptr, cf, kf, pf, wf, ff, f, x, record, 24 * 24);
}
