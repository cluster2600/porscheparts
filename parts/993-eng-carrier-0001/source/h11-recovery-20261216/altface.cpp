// Local screen of interior face stars only, using the exact source-frame
// pivots.
#include "h12select.cpp"
using Int = __int128;
struct Coord {
  Int a, b, c;
  int exponent;
  bool init(double x, double y, double z) {
    int p[3];
    double v[3] = {x, y, z};
    int lo = 1024, hi = -1024;
    for (int j = 0; j < 3; j++)
      if (v[j]) {
        std::frexp(v[j], p + j);
        lo = std::min(lo, p[j]);
        hi = std::max(hi, p[j]);
      }
    if (hi - lo > 55)
      return false;
    exponent = lo - 53;
    a = Int(std::ldexp(x, -exponent));
    b = Int(std::ldexp(y, -exponent));
    c = Int(std::ldexp(z, -exponent));
    return true;
  }
  bool eval(int i, int j, int k, double &x) const {
    int d = i + j + k, shift = __builtin_ctz((unsigned)d), odd = d >> shift;
    Int n = a * i + b * j + c * k;
    if (odd != 1) {
      if (n % odd)
        return false;
      n /= odd;
    }
    double f = double(n);
    if (Int(f) != n)
      return false;
    x = std::ldexp(f, exponent - shift);
    return true;
  }
};

extern "C" int probe(int lo, int hi, const int *tets, const double *v,
                     const double *u, const int *offsets, const int *ids,
                     const int *seeds, const uint8_t *locked, const int *ratios,
                     int count, int *out, double *xyz) {
  const double *frames[2] = {v, u};
  for (int q = lo; q < hi; ++q)
    for (int h = 0; h < 4; ++h) {
      int row = 4 * q + h, *res = out + row * 7;
      int p = seeds[q], face[3] = {tets[4 * p + (h ^ 1)], tets[4 * p + (h ^ 2)],
                                   tets[4 * p + (h ^ 3)]};
      if (locked[p] & 1)
        continue;
      std::sort(face, face + 3);
      int r = -1, inc = face[0];
      for (int i : face)
        if (offsets[i + 1] - offsets[i] < offsets[inc + 1] - offsets[inc])
          inc = i;
      for (int a = offsets[inc]; a < offsets[inc + 1]; ++a) {
        int s = ids[a];
        if (s == p)
          continue;
        int common = 0;
        for (int i = 0; i < 4; i++) {
          int j = tets[4 * s + i];
          common += j == face[0] || j == face[1] || j == face[2];
        }
        if (common == 3) {
          if (r != -1)
            return 1;
          r = s;
        }
      }
      if (r < 0 || (locked[r] & 1) || ((locked[r] & 2) && r < p))
        continue;
      int parent[2] = {p, r};
      bool same = true;
      Tetrahedron original[2][2];
      for (int t = 0; t < 2; t++)
        for (int i = 0; i < 4; i++) {
          int j = tets[4 * parent[t] + i];
          for (int z = 0; z < 2; z++) {
            original[t][z].row(i) = Eigen::Map<const Vector>(frames[z] + 3 * j);
          }
          for (int k = 0; k < 3; k++)
            same &= v[3 * j + k] == u[3 * j + k];
        }
      res[0] = p;
      res[1] = r;
      res[2] = face[0];
      res[3] = face[1];
      res[4] = face[2];
      Coord coord[6];
      bool valid = true;
      for (int i = 0; i < (same ? 3 : 6); i++) {
        const double *w = frames[i / 3] + i % 3;
        valid &= coord[i].init(w[3 * face[0]], w[3 * face[1]], w[3 * face[2]]);
      }
      if (!valid)
        continue;
      for (int k = 0; k < count; k++) {
        const int *b = ratios + 3 * k;
        double pt[6];
        valid = true;
        for (int j = 0; valid && j < (same ? 3 : 6); j++)
          valid = coord[j].eval(b[0], b[1], b[2], pt[j]);
        if (!valid)
          continue;
        if (same)
          std::copy(pt, pt + 3, pt + 3);
        if (!token(pt[3]) || !token(pt[4]) || !token(pt[5]))
          continue;
        res[6] = 1;
        for (int t = 0; t < 2 && valid; t++)
          for (int j = 0; j < 4 && valid; j++) {
            int id = tets[4 * parent[t] + j];
            if (id != face[0] && id != face[1] && id != face[2])
              continue;
            int mask = 15;
            for (int z = 0; z < (same ? 1 : 2); z++) {
              Tetrahedron child = original[t][z];
              child.row(j) = Eigen::Map<Vector>(pt + 3 * z);
              mask &= anchor(child, same);
            }
            valid = mask != 0;
          }
        if (!valid)
          continue;
        res[5] = k;
        std::copy(pt, pt + 6, xyz + 6 * row);
        break;
      }
    }
  return 0;
}
