// Orthographic STL rasterizer. The caller owns the C-order buffers.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>

namespace {
struct Point {
  double x, y, z;
};
Point diff(Point a, Point b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
Point cross(Point a, Point b) {
  return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}
} // namespace
extern "C" int project(const uint8_t *src, int count, const double *matrix,
                       int width, int height, float *depth, float *normals) {
  if (count <= 0 || width <= 0 || height <= 0)
    return 1;
  for (int i = 0; i < count; i++, src += 50) {
    float xyz[9];
    std::memcpy(xyz, src + 12, sizeof(xyz));
    Point v[3];
    for (int k = 0; k < 3; k++) {
      const float *p = xyz + k * 3;
      auto coord = [&](int j) {
        const double *m = matrix + j * 4;
        return m[0] * p[0] + m[1] * p[1] + m[2] * p[2] + m[3];
      };
      v[k] = {coord(0), coord(1), coord(2)};
      if (!std::isfinite(v[k].x + v[k].y + v[k].z))
        return 2;
    }
    auto a = v[0], u = diff(v[1], a), w = diff(v[2], a), n = cross(u, w);
    if (std::abs(n.z) < 1.e-12)
      continue;
    double inv =
        std::copysign(1 / std::sqrt(n.x * n.x + n.y * n.y + n.z * n.z), n.z);
    auto bounds = [](double x, double y, double z, int n, int &l, int &r) {
      l = int(std::ceil(std::max(0., std::min({x, y, z}))));
      r = int(std::floor(std::min(n - 1., std::max({x, y, z}))));
    };
    int lx, hx, ly, hy;
    bounds(a.x, v[1].x, v[2].x, width, lx, hx);
    bounds(a.y, v[1].y, v[2].y, height, ly, hy);
    for (int j = ly; j <= hy; j++) {
      double y = j - a.y;
      for (int k = lx; k <= hx; k++) {
        double x = k - a.x;
        double s = (x * w.y - y * w.x) / n.z;
        if (s < -1e-8 || s > 1 + 1e-8)
          continue;
        double t = (y * u.x - x * u.y) / n.z;
        if (t < -1e-8 || s + t > 1 + 1e-8)
          continue;
        int pos = j * width + k;
        float q = float(a.z + s * u.z + t * w.z);
        if (q <= depth[pos])
          continue;
        depth[pos] = q;
        if (normals) {
          normals[pos * 3] = n.x * inv;
          normals[pos * 3 + 1] = n.y * inv;
          normals[pos * 3 + 2] = n.z * inv;
        }
      }
    }
  }
  return 0;
}
