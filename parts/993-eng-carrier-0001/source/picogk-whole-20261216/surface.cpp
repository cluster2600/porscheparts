// Audit a little-endian PicoGK binary STL. No welding tolerance or mesh repair.
// Audit-only mode rejects collapsed faces. With a fresh output path, success
// means the retained STL passed after dropping repeated corners only.
#include <CGAL/Exact_predicates_inexact_constructions_kernel.h>
#include <CGAL/Polygon_mesh_processing/self_intersections.h>
#include <CGAL/version.h>
#include <algorithm>
#include <array>
#include <bit>
#include <boost/container_hash/hash.hpp>
#include <boost/multiprecision/cpp_int.hpp>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <numeric>
#include <stdexcept>
#include <unordered_map>
#include <vector>

namespace {
using Point = CGAL::Exact_predicates_inexact_constructions_kernel::Point_3;
using Wide = boost::multiprecision::int256_t;
using Id = uint32_t;
using Face = std::array<Id, 3>;
using XYZ = std::array<float, 3>;
static_assert(std::endian::native == std::endian::little && sizeof(XYZ) == 12 &&
              std::numeric_limits<float>::is_iec559);
struct Hash {
  size_t operator()(const XYZ &p) const {
    size_t h = 0;
    for (float x : p)
      boost::hash_combine(h, x == 0 ? 0u : std::bit_cast<Id>(x));
    return h;
  }
};

// Scaled coordinates must fit 52 bits exactly. Six products per triangle
// and at most 2^30 triangles need at most 189 bits in the signed sum.
constexpr int shift = 40;
using Integer = std::array<int64_t, 3>;
Integer exact(const XYZ &p) {
  Integer result;
  for (int d = 0; d < 3; ++d) {
    double x = std::ldexp(double(p[d]), shift);
    if (!(std::abs(x) < 0x1p52) || std::trunc(x) != x)
      throw std::runtime_error("Coordinate outside exact audit grid");
    result[d] = int64_t(x);
  }
  return result;
}
Wide det(const Integer &a, const Integer &b, const Integer &c) {
  Wide sum = 0;
  for (int i = 0; i < 3; ++i) {
    int j = (i + 1) % 3, k = (i + 2) % 3;
    sum += Wide(a[i]) * (Wide(b[j]) * c[k] - Wide(b[k]) * c[j]);
  }
  return sum;
}

struct Sets {
  std::vector<Id> parent;
  size_t count;
  explicit Sets(size_t n) : parent(n), count(n) {
    std::iota(parent.begin(), parent.end(), 0u);
  }
  Id root(Id a) {
    while (a != parent[a]) {
      parent[a] = parent[parent[a]];
      a = parent[a];
    }
    return a;
  }
  void join(Id a, Id b) {
    a = root(a);
    b = root(b);
    if (a != b) {
      parent[a] = b;
      --count;
    }
  }
};

struct Topology {
  size_t edges = 0, boundary = 0, overused = 0, conflicts = 0, components = 0,
         fans = 0;
  explicit Topology(const std::vector<Face> &faces) {
    // Each face corner starts a directed halfedge. Joining corresponding
    // corners across paired edges counts separate fans at pinched vertices.
    struct Edge {
      Id lo, hi, corner;
    };
    std::vector<Edge> edgesByPair;
    edgesByPair.reserve(3 * faces.size());
    for (Id f = 0; f < faces.size(); ++f)
      for (Id i = 0; i < 3; ++i) {
        Id a = faces[f][i], b = faces[f][(i + 1) % 3];
        edgesByPair.push_back({std::min(a, b), std::max(a, b), 3 * f + i});
      }
    std::sort(edgesByPair.begin(), edgesByPair.end(), [](auto a, auto b) {
      return a.lo < b.lo || (a.lo == b.lo && a.hi < b.hi);
    });
    Sets patches(faces.size()), corners(3 * faces.size());
    auto start = [&](Id i) { return faces[i / 3][i % 3]; };
    auto next = [](Id i) { return i % 3 == 2 ? i - 2 : i + 1; };
    for (size_t i = 0, j; i < edgesByPair.size(); i = j) {
      ++edges;
      auto e = edgesByPair[i];
      for (j = i + 1; j < edgesByPair.size() && edgesByPair[j].lo == e.lo &&
                      edgesByPair[j].hi == e.hi;
           ++j)
        patches.join(e.corner / 3, edgesByPair[j].corner / 3);
      if (j - i == 1)
        ++boundary;
      else if (j - i > 2)
        ++overused;
      else {
        Id a = e.corner, b = edgesByPair[i + 1].corner;
        if (start(a) == start(b)) {
          ++conflicts;
          corners.join(a, b);
          corners.join(next(a), next(b));
        } else {
          corners.join(a, next(b));
          corners.join(next(a), b);
        }
      }
    }
    components = patches.count;
    fans = corners.count;
  }
};
} // namespace

int main(int argc, char **argv) try {
  if (argc != 2 && argc != 3)
    throw std::runtime_error("Usage: surface INPUT.stl [NEW.stl]");
  std::ifstream in(argv[1], std::ios::binary | std::ios::ate);
  auto bytes = in.tellg();
  char header[80];
  Id n;
  in.seekg(0);
  if (!in.read(header, 80) || !in.read(reinterpret_cast<char *>(&n), 4) || !n ||
      n > (1u << 30) || bytes != std::streamoff(84 + 50ull * n))
    throw std::runtime_error("Invalid binary STL size");

  std::vector<Point> points;
  std::vector<Face> faces;
  std::vector<std::array<char, 50>> retained;
  if (argc == 3)
    retained.reserve(n);
  points.reserve(n / 2);
  faces.reserve(n);
  size_t repeated = 0, collinear = 0, small = 0, normals = 0;
  double minArea = INFINITY;
  long double area = 0;
  Wide sixVol = 0;
  {
    std::unordered_map<XYZ, Id, Hash> ids;
    ids.reserve(n / 2);
    for (Id i = 0; i < n; ++i) {
      std::array<char, 50> record;
      if (!in.read(record.data(), 50))
        throw std::runtime_error("Short STL read");
      XYZ q[4];
      std::memcpy(q, record.data(), 48);
      auto a = exact(q[1]), b = exact(q[2]), c = exact(q[3]);
      if (a == b || b == c || c == a) {
        ++repeated;
        continue;
      }
      Face f;
      for (int j = 0; j < 3; ++j) {
        auto &p = q[j + 1];
        auto [it, inserted] = ids.emplace(p, Id(points.size()));
        if (inserted)
          points.emplace_back(p[0], p[1], p[2]);
        f[j] = it->second;
      }
      const auto &p = points[f[0]], &r = points[f[1]], &s = points[f[2]];
      if (CGAL::collinear(p, r, s))
        ++collinear;
      const auto normal = CGAL::cross_product(r - p, s - p);
      double dot =
          normal.x() * q[0][0] + normal.y() * q[0][1] + normal.z() * q[0][2];
      if (!(dot > 0) || !std::isfinite(dot))
        ++normals;
      double m = 0.5 * std::sqrt(normal.squared_length());
      area += m;
      minArea = std::min(minArea, m);
      small += m > 0 && m <= 1e-6;
      sixVol += det(a, b, c);
      faces.push_back(f);
      if (argc == 3)
        retained.push_back(record);
    }
  }
  if (faces.empty())
    throw std::runtime_error("All faces collapsed");
  Topology t(faces);
  int64_t chi =
      int64_t(points.size()) - int64_t(t.edges) + int64_t(faces.size());
  // Every edge must have two opposite uses and every vertex one connected fan.
  bool closed =
      !t.boundary && !t.overused && !t.conflicts && t.fans == points.size();
  std::vector<std::pair<size_t, size_t>> hits;
  CGAL::Polygon_mesh_processing::triangle_soup_self_intersections(
      points, faces, std::back_inserter(hits),
      CGAL::parameters::maximum_number(64));
  bool pass = closed && !collinear && !normals && hits.empty() &&
              t.components == 1 && sixVol > 0 && chi <= 2 && chi % 2 == 0;
  if (pass && argc == 3) {
    std::FILE *file = std::fopen(argv[2], "wbx");
    if (!file)
      throw std::runtime_error("Cannot create fresh STL");
    Id count = Id(faces.size());
    bool ok = std::fwrite(header, 80, 1, file) == 1 &&
              std::fwrite(&count, 4, 1, file) == 1 &&
              std::fwrite(retained.data(), 50, count, file) == count;
    if (std::fclose(file) || !ok)
      throw std::runtime_error("STL write failed");
  }
  using boost::multiprecision::cpp_rational;
  cpp_rational volume =
      cpp_rational(sixVol) / cpp_rational(Wide(6) << (3 * shift));
  std::cout << std::boolalpha << std::setprecision(17)
            << "{\n  \"cgal_version_nr\": " << CGAL_VERSION_NR
            << ",\n  \"input_triangles\": " << n
            << ",\n  \"removed_repeated_corner_faces\": " << repeated
            << ",\n  \"triangles\": " << faces.size()
            << ",\n  \"vertices\": " << points.size()
            << ",\n  \"edges\": " << t.edges
            << ",\n  \"edge_connected_shells\": " << t.components
            << ",\n  \"boundary_edges\": " << t.boundary
            << ",\n  \"overused_edges\": " << t.overused
            << ",\n  \"orientation_conflicts\": " << t.conflicts
            << ",\n  \"extra_vertex_fans\": " << t.fans - points.size()
            << ",\n  \"inconsistent_normals\": " << normals
            << ",\n  \"retained_collinear_faces\": " << collinear
            << ",\n  \"self_intersection_pairs_capped_64\": " << hits.size()
            << ",\n  \"euler_characteristic\": " << chi << ",\n  \"genus\": "
            << (pass ? std::to_string(1 - chi / 2) : "null")
            << ",\n  \"surface_area_mm2\": " << area
            << ",\n  \"minimum_area_mm2\": " << minArea
            << ",\n  \"positive_area_le_1e_6_mm2\": " << small
            << ",\n  \"signed_volume_mm3\": " << volume.convert_to<double>()
            << ",\n  \"exact_signed_volume_mm3\": \"" << volume << "\""
            << ",\n  \"retained_surface_pass\": " << pass
            << ",\n  \"input_surface_pass\": " << (pass && !repeated)
            << "\n}\n";
  return pass && (argc == 3 || !repeated) ? 0 : 1;
} catch (const std::exception &e) {
  std::cerr << e.what() << "\n";
  return 2;
}
