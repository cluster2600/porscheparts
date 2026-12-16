// P1 isotropic elasticity on the independently decoded carrier mesh.
// The factors have anonymous file backing. Keep assertions enabled, including
// the descriptor and allocation checks, in every build of this study binary.
#ifdef NDEBUG
#error "This study requires assertions"
#endif
#include <Accelerate/Accelerate.h>
#include <Eigen/Core>
#include <Eigen/Geometry>
#include <cmath>
#include <cstring>
#include <fcntl.h>
#include <filesystem>
#include <iomanip>
#include <sys/mman.h>
#include <unistd.h>
using V = Eigen::Vector3d;
using M = Eigen::Matrix3d;

#include <algorithm>
#include <cassert>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <vector>
using namespace std;
int main(int argc, char **argv) {
  if (argc != 6)
    return 2;
  if (string(argv[4]) != "metis")
    return 2;
  int nv = atoi(argv[1]), ne = atoi(argv[2]);
  string root = argv[3];
  if (nv < 4 || ne < 1 || nv > 12000000 || ne > 60000000)
    return 2;
  vector<int> fid(nv);
  ifstream fixed(root + "/fixed.bin", ios::binary);
  assert(fixed);
  int k;
  while (fixed.read((char *)&k, 4)) {
    assert(k >= 0 && k < nv && fid[k] == 0);
    fid[k] = -1;
  }
  int n = 0;
  for (int &f : fid)
    if (f >= 0)
      f = n++;
  assert(n > 0 && (nv < 100 || n == nv - 14064));
  ifstream cells(root + "/decoded/cells.npy", ios::binary | ios::ate);
  assert(cells.tellg() == long(ne) * 32 + 128);
  cells.seekg(128);
  vector<long> col(n + 1, 0);
  vector<int> t(4 * ne);
  for (int i = 0; i < ne; i++) {
    int64_t row[4];
    cells.read((char *)row, 32);
    assert(cells);
    for (int j = 0; j < 4; j++) {
      assert(row[j] >= 0 && row[j] < nv);
      t[4 * i + j] = fid[row[j]];
    }
    int *r = t.data() + 4 * i;
    sort(r, r + 4);
    for (int l = 0; l < 3; l++)
      if (r[l] >= 0)
        col[r[l] + 1] += 3 - l;
  }
  for (int i = 0; i < n; i++)
    col[i + 1] += col[i] + 1;
  vector<int> rows(col[n]);
  auto q = col;
  for (int i = 0; i < n; i++)
    rows[q[i]++] = i;
  for (int i = 0; i < ne; i++)
    for (int l = 0; l < 3; l++)
      if (int a = t[4 * i + l]; a >= 0)
        for (int j = l + 1; j < 4; j++)
          rows[q[a]++] = t[4 * i + j];
  long len = 0;
  for (int i = 0; i < n; i++) {
    int *r = rows.data() + col[i], *end = rows.data() + col[i + 1];
    sort(r, end);
    end = unique(r, end);
    col[i] = len;
    for (; r != end; r++)
      rows[len++] = *r;
  }
  col[n] = len;
  rows.resize(len);
  rows.shrink_to_fit();
  t.clear();
  t.shrink_to_fit();
  cout << "free nodes " << n << " lower blocks " << len
       << " input double bytes " << len * 72 << endl;
  // Check the actual full scalar pattern before calling the sparse backend.
  if (9L * (2 * len - n) >= INT32_MAX)
    return 9;
  SparseAttributes_t at{};
  at.kind = SparseSymmetric;
  at.triangle = SparseLowerTriangle;
  SparseMatrixStructure s{n, n, col.data(), rows.data(), at, 3};
  SparseSymbolicFactorOptions cfg{};
  cfg.malloc = malloc;
  cfg.free = free;
  cfg.orderMethod = SparseOrderMetis;
  auto sf = SparseFactor(SparseFactorizationCholesky, s, cfg);
  cout << "status " << sf.status << " factor64 " << sf.factorSize_Double
       << " workspace64 " << sf.workspaceSize_Double << " factor32 "
       << sf.factorSize_Float << " workspace32 " << sf.workspaceSize_Float
       << endl;

  assert(sf.status == SparseStatusOK);
  if (sf.factorSize_Double > 86000000000ull ||
      sf.workspaceSize_Double > 8500000000ull)
    return 10;
  // Reserve room for the anonymous factor and decoded results on this volume.
  if (filesystem::space(filesystem::path(argv[5]).parent_path()).available <
      sf.factorSize_Double + 48ull * nv + (10ull << 30))
    return 10;
  string dest = argv[5];
  assert(filesystem::create_directory(dest));
  string scratch = dest + "/factor.scratch";
  int fd = open(scratch.c_str(), O_CREAT | O_EXCL | O_RDWR, 0600);
  assert(fd >= 0);
  assert(unlink(scratch.c_str()) == 0);
  assert(ftruncate(fd, sf.factorSize_Double) == 0);
  void *back = mmap(NULL, sf.factorSize_Double, PROT_READ | PROT_WRITE,
                    MAP_SHARED, fd, 0);
  assert(back != MAP_FAILED);
  close(fd);
  vector<double> mat(9 * len, 0);
  vector<V> pts(nv);
  ifstream vertices(root + "/decoded/vertices.npy", ios::binary | ios::ate);
  assert(vertices.tellg() == 128L + 24L * nv && sizeof(V) == 24);
  vertices.seekg(128);
  vertices.read(reinterpret_cast<char *>(pts.data()), 24L * nv);
  assert(vertices);
  cells.seekg(128);
  const double E = 107000., nu = .31, mu = E / (2 * (1 + nu)),
               lm = nu * E / ((1 + nu) * (1 - 2 * nu));
  // Each free-node pair contributes one lower-triangular 3 x 3 block.
  // For gradients g_i and g_j, the isotropic block is the volume times
  // mu (g_i dot g_j) I + lambda g_i g_j^T + mu g_j g_i^T.
  for (int z = 0; z < ne; z++) {
    int64_t a[4];
    cells.read((char *)a, 32);
    assert(cells);
    V x = pts[a[1]] - pts[a[0]], y = pts[a[2]] - pts[a[0]],
      zv = pts[a[3]] - pts[a[0]];
    V g[4];
    g[1] = y.cross(zv);
    g[2] = zv.cross(x);
    g[3] = x.cross(y);
    double det = x.dot(g[1]);
    assert(det > 0 && isfinite(det));
    for (int j = 1; j < 4; j++)
      g[j] /= det;
    g[0] = -g[1] - g[2] - g[3];
    for (int b = 0; b < 4; b++) {
      int j = fid[a[b]];
      if (j < 0)
        continue;
      for (int h = 0; h < 4; h++) {
        int i = fid[a[h]];
        if (i < j)
          continue;
        auto it =
            lower_bound(rows.begin() + col[j], rows.begin() + col[j + 1], i);
        assert(it != rows.begin() + col[j + 1] && *it == i);
        Eigen::Map<M> block(mat.data() + (it - rows.begin()) * 9);
        block.noalias() += (det / 6.) * (mu * g[h].dot(g[b]) * M::Identity() +
                                         lm * g[h] * g[b].transpose() +
                                         mu * g[b] * g[h].transpose());
      }
    }
  }
  pts.clear();
  pts.shrink_to_fit();
  cout << "assembled " << ne << " tetrahedra" << endl;
  SparseMatrix_Double stiffness{s, mat.data()};
  SparseNumericFactorOptions opt{SparseDefaultControl, SparseScalingDefault,
                                 nullptr, .01, 1e-4 * __DBL_EPSILON__};
  void *workspace = malloc(sf.workspaceSize_Double);
  assert(workspace);
  auto factor = SparseFactor(sf, stiffness, opt, back, workspace);
  free(workspace);
  cout << "factorization status " << factor.status << endl;
  if (factor.status != SparseStatusOK)
    return 11;
  for (string load : {"gravity", "combined"}) {
    vector<double> f(n * 3, 0);
    ifstream rhs(root + "/" + load + ".rhs");
    assert(rhs);
    int i, j;
    double value;
    while (rhs >> i >> j >> value) {
      assert(i >= 0 && i < nv && fid[i] >= 0 && j >= 0 && j < 3 &&
             isfinite(value));
      f[fid[i] * 3 + j] += value;
    }
    assert(rhs.eof());
    vector<double> u = f;
    SparseSolve(factor, DenseVector_Double{n * 3, u.data()});
    vector<V> output(nv, V::Zero());
    for (int a = 0; a < nv; a++)
      if (fid[a] >= 0)
        output[a] = Eigen::Map<V>(u.data() + 3 * fid[a]);
    long double work = 0;
    for (int b = 0; b < 3 * n; b++) {
      assert(isfinite(u[b]));
      work += u[b] * f[b];
    }
    cout << setprecision(17) << load << " work " << work << endl;
    assert(work > 0);
    ofstream file(dest + "/u" + load + ".bin", ios::binary);
    file.write((char *)output.data(), 24L * nv);
    file.close();
    assert(file.good());
  }
  SparseCleanup(factor);
  munmap(back, sf.factorSize_Double);
  SparseCleanup(sf);
  return 0;
}
