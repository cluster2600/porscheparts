#include "h12select.cpp"
// Build the six children per face, using the sorted face order on each side.
extern "C" int make_faces(int n, int start, const int *cells, const double *v,
                          const double *u, const int64_t *p, const int64_t *f,
                          const double *pt, const double *st,
                          int64_t *children) {
  for (int i = 0; i < n; ++i)
    for (int side = 0; side < 2; ++side) {
      int j = 2 * i + side;
      const int *t = cells + 4 * p[j];
      for (int a = 0; a < 3; ++a) {
        int b = 0;
        while (b < 4 && t[b] != f[3 * i + a])
          ++b;
        if (b == 4)
          return 1;
        int common = 15;
        for (int z = 0; z < 2; ++z) {
          Tetrahedron xyz;
          for (int k = 0; k < 4; ++k) {
            const double *r =
                (k == b) ? (z ? st : pt) + 3 * i : (z ? u : v) + 3 * t[k];
            xyz.row(k) = Eigen::Map<const Vector>(r).transpose();
          }
          common &= anchor(xyz, false);
        }
        if (!common)
          return 2;
        int pivot = __builtin_ctz((unsigned)common);
        for (int k = 0; k < 4; ++k)
          children[12 * j + 4 * a + k] =
              (k ^ pivot) == b ? start + i : t[k ^ pivot];
      }
    }
  return 0;
}
