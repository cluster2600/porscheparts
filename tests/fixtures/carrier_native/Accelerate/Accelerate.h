// Test-only subset of Accelerate for the carrier's tiny CPU fixtures.
// Production sources provide the assembly, constraints and iterative solver.
// Eigen factors only their symmetric 3x3 lower-block CSC matrices.
#pragma once
#include <cmath>
#include <cstdlib>
#include <eigen3/Eigen/Cholesky>

constexpr int SparseStatusOK = 0, SparseSymmetric = 1, SparseLowerTriangle = 2,
              SparseOrderMetis = 3, SparseFactorizationCholesky = 4,
              SparseDefaultControl = 5, SparseScalingDefault = 6;

struct SparseAttributes_t {
  int kind, triangle;
};
struct SparseMatrixStructure {
  int n, cols;
  long *ptr;
  int *row;
  SparseAttributes_t attr;
  int block;
};
struct SparseMatrix_Double {
  SparseMatrixStructure pattern;
  const double *data;
};
struct SparseSymbolicFactorOptions {
  void *(*malloc)(size_t);
  void (*free)(void *);
  int orderMethod;
};
struct SparseNumericFactorOptions {
  int control, scaling;
  void *options;
  double pivot, tolerance;
};
struct DenseVector_Double {
  int n;
  double *data;
};

struct Symbolic {
  int status;
  // Eigen owns its buffers. The caller expects nonempty scratch storage.
  long factorSize_Double = 1, workspaceSize_Double = 1;
};
struct Factor {
  int status = 1;
  Eigen::LLT<Eigen::MatrixXd> llt;
};
inline Symbolic SparseFactor(int method, SparseMatrixStructure p,
                             SparseSymbolicFactorOptions) {
  bool ok = method == SparseFactorizationCholesky && p.n > 0 && p.n <= 64 &&
            p.n == p.cols && p.block == 3 && p.attr.kind == SparseSymmetric &&
            p.attr.triangle == SparseLowerTriangle;
  return {ok ? SparseStatusOK : 1};
}
inline Factor SparseFactor(Symbolic, SparseMatrix_Double matrix,
                           SparseNumericFactorOptions = {}, void * = nullptr,
                           void * = nullptr) {
  Factor f;
  auto p = matrix.pattern;
  Eigen::MatrixXd K = Eigen::MatrixXd::Zero(3 * p.n, 3 * p.n);
  for (int j = 0; j < p.n; j++)
    for (long t = p.ptr[j]; t < p.ptr[j + 1]; t++) {
      int i = p.row[t];
      if (i < j || i >= p.n)
        return f;
      K.block<3, 3>(3 * i, 3 * j) = Eigen::Map<const Eigen::Matrix3d>(matrix.data + 9 * t);
    }
  f.llt.compute(K.selfadjointView<Eigen::Lower>());
  if (f.llt.info() == Eigen::Success)
    f.status = SparseStatusOK;
  return f;
}
inline void SparseSolve(const Factor &f, DenseVector_Double v) {
  Eigen::Map<Eigen::VectorXd> x(v.data, v.n);
  x = f.llt.solve(x).eval();
}
template <class T> void SparseCleanup(const T &) {}

inline double cblas_ddot(int n, const double *x, int sx, const double *y, int sy) {
  double sum = 0;
  for (int i = 0; i < n; i++)
    sum += x[i * sx] * y[i * sy];
  return sum;
}
inline double cblas_dnrm2(int n, const double *x, int sx) {
  return std::sqrt(cblas_ddot(n, x, sx, x, sx));
}
