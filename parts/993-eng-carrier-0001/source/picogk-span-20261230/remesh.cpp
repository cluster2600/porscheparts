// Feature-preserving remesh of a retained binary STL. Run surface.cpp on both
// files independently. The output is a new study geometry, in millimetres.
#include <CGAL/Exact_predicates_inexact_constructions_kernel.h>
#include <CGAL/Polygon_mesh_processing/connected_components.h>
#include <CGAL/Polygon_mesh_processing/detect_features.h>
#include <CGAL/Polygon_mesh_processing/remesh.h>
#include <CGAL/Polygon_mesh_processing/self_intersections.h>
#include <CGAL/Surface_mesh.h>
#include <CGAL/boost/graph/Euler_operations.h>
#include <CGAL/boost/graph/IO/STL.h>
#include <CGAL/version.h>
#include <algorithm>
#include <array>
#include <bit>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
namespace PMP = CGAL::Polygon_mesh_processing;
using K = CGAL::Exact_predicates_inexact_constructions_kernel;
using Point = K::Point_3;
using Mesh = CGAL::Surface_mesh<Point>;
using XYZ = std::array<float, 3>;
static_assert(std::endian::native == std::endian::little && sizeof(XYZ) == 12 &&
              std::numeric_limits<float>::is_iec559);
constexpr double sharpDegrees = 45;

void readMesh(const char *name, Mesh &m) {
  std::ifstream in(name, std::ios::binary | std::ios::ate);
  auto bytes = in.tellg();
  uint32_t count;
  in.seekg(80);
  if (!in.read(reinterpret_cast<char *>(&count), 4) || !count ||
      count > (1u << 30) || bytes != std::streamoff(84 + 50ull * count))
    throw std::runtime_error("Invalid binary STL size");
  in.seekg(0);
  if (!CGAL::IO::read_STL(in, m) || m.number_of_faces() != count)
    throw std::runtime_error("Invalid STL connectivity");
}

struct Stats {
  int64_t chi;
  double minQuality = 1;
  long double quality = 0, volume = 0;
  size_t poor = 0, n;
  explicit Stats(Mesh &m) {
    n = m.number_of_faces();
    chi = int64_t(m.number_of_vertices()) - m.number_of_edges() + n;
    if (!n || n > (1u << 30) || !CGAL::is_triangle_mesh(m) ||
        !CGAL::is_closed(m) || !CGAL::is_valid_polygon_mesh(m))
      throw std::runtime_error("Expected closed triangle mesh");
    auto cc = m.add_property_map<Mesh::Face_index, size_t>("f:cc").first;
    if (PMP::connected_components(m, cc) != 1)
      throw std::runtime_error("Expected one connected shell");
    m.remove_property_map(cc);
    for (auto f : m.faces()) {
      auto h = m.halfedge(f);
      auto &a = m.point(m.source(h)), &b = m.point(m.target(h)),
           &c = m.point(m.target(m.next(h)));
      auto normal = CGAL::cross_product(b - a, c - a);
      double sum = (b - a).squared_length() + (c - a).squared_length() +
                   (c - b).squared_length();
      double q = 2 * std::sqrt(3.0 * normal.squared_length()) / sum;
      if (!(q > 0) || !std::isfinite(q) || CGAL::collinear(a, b, c))
        throw std::runtime_error("Degenerate triangle");
      minQuality = std::min(minQuality, q);
      quality += q;
      poor += q < 0.1;
      volume += (a - CGAL::ORIGIN) * normal;
    }
    quality /= n;
    volume /= 6;
    if (!(volume > 0) || !std::isfinite(volume) || PMP::does_self_intersect(m))
      throw std::runtime_error("Nonpositive volume or crossing triangles");
  }
};

std::ostream &operator<<(std::ostream &s, const Stats &v) {
  return s << "{\"triangles\": " << v.n
           << ", \"euler_characteristic\": " << v.chi
           << ", \"min_quality\": " << v.minQuality
           << ", \"mean_quality\": " << v.quality
           << ", \"quality_below_0_1\": " << v.poor
           << ", \"signed_volume_mm3\": " << v.volume << "}";
}

// Use binary32 coordinates on the exact grid accepted by surface.cpp even
// close to the origin. Check faces on these coordinates before serialization.
float grid(double x) {
  float y = float(std::ldexp(std::round(std::ldexp(x, 40)), -40));
  if (!(std::abs(y) < 4096))
    throw std::runtime_error("Coordinate outside exact audit grid");
  return y;
}

void quantize(Mesh &m) {
  auto p = m.add_property_map<Mesh::Vertex_index, Point>("v:stl").first;
  for (auto v : m.vertices()) {
    const auto &q = m.point(v);
    p[v] = Point(grid(q.x()), grid(q.y()), grid(q.z()));
  }
  for (auto f : m.faces()) {
    auto h = m.halfedge(f);
    auto a = m.source(h), b = m.target(h), c = m.target(m.next(h));
    if (!(CGAL::cross_product(m.point(b) - m.point(a),
                              m.point(c) - m.point(a)) *
              CGAL::cross_product(p[b] - p[a], p[c] - p[a]) >
          0))
      throw std::runtime_error("Rounding flipped or collapsed a triangle");
  }
  for (auto v : m.vertices())
    m.point(v) = p[v];
  m.remove_property_map(p);
}

// A microscopic crease can freeze two slivers during isotropic remeshing.
// Collapse isolated sub-threshold edges only, with a link-condition check
// and positive normal agreement in every surviving triangle of both fans.
size_t collapseShort(Mesh &m, double limit) {
  std::vector<Mesh::Edge_index> candidates;
  auto touched =
      m.add_property_map<Mesh::Vertex_index, bool>("v:touched", false).first;
  for (auto e : m.edges()) {
    auto h = m.halfedge(e);
    auto a = m.source(h), b = m.target(h);
    if ((m.point(a) - m.point(b)).squared_length() >= limit * limit)
      continue;
    if (touched[a] || touched[b])
      throw std::runtime_error("Short edges must have disjoint endpoints");
    touched[a] = touched[b] = true;
    candidates.push_back(e);
  }
  m.remove_property_map(touched);
  for (auto e : candidates) {
    if (m.is_removed(e) || !CGAL::Euler::does_satisfy_link_condition(e, m))
      throw std::runtime_error("Short edge would change topology");
    auto h = m.halfedge(e);
    auto a = m.source(h), b = m.target(h);
    Point mid = CGAL::midpoint(m.point(a), m.point(b));
    Point p(grid(mid.x()), grid(mid.y()), grid(mid.z()));
    for (auto v : {a, b}) {
      for (auto k : CGAL::halfedges_around_target(v, m)) {
        auto x = m.source(k), y = m.target(m.next(k));
        if (x == a || x == b || y == a || y == b)
          continue;
        auto normal = [&](const Point &q) {
          return CGAL::cross_product(m.point(x) - q, m.point(y) - q);
        };
        if (!(normal(m.point(v)) * normal(p) > 0))
          throw std::runtime_error("Short edge would flip a triangle");
      }
    }
    auto survivor = CGAL::Euler::collapse_edge(e, m);
    m.point(survivor) = p;
  }
  m.collect_garbage();
  return candidates.size();
}

void writeMesh(const char *name, const Mesh &m) {
  std::FILE *out = std::fopen(name, "wbx");
  if (!out)
    throw std::runtime_error("Cannot create fresh STL");
  char header[80] = "CGAL remesh | 993 carrier study | mm";
  uint32_t n = m.number_of_faces();
  uint16_t attr = 0;
  auto xyz = [](const auto &p) {
    return XYZ{float(p.x()), float(p.y()), float(p.z())};
  };
  bool ok =
      std::fwrite(header, 80, 1, out) == 1 && std::fwrite(&n, 4, 1, out) == 1;
  for (auto f : m.faces()) {
    auto h = m.halfedge(f);
    auto &a = m.point(m.source(h)), &b = m.point(m.target(h)),
         &c = m.point(m.target(m.next(h)));
    auto normal = CGAL::cross_product(b - a, c - a);
    XYZ record[] = {xyz(normal / std::sqrt(normal.squared_length())), xyz(a),
                    xyz(b), xyz(c)};
    if (!ok || std::fwrite(record, 48, 1, out) != 1 ||
        std::fwrite(&attr, 2, 1, out) != 1) {
      ok = false;
      break;
    }
  }
  if (std::fclose(out) || !ok) {
    std::remove(name);
    throw std::runtime_error("STL write failed");
  }
}
} // namespace

int main(int argc, char **argv) try {
  if (argc < 4 || argc > 6)
    throw std::runtime_error(
        "Usage: remesh ORIGINAL_RETAINED_BINARY_STL "
        "NEW_BINARY_STL TARGET_MM [iterations [collapse_below_mm]] "
        "or remesh INPUT OUTPUT --local-only collapse_below_mm");
  auto positive = [](const char *arg) {
    size_t end;
    double x = std::stod(arg, &end);
    if (arg[end] || !std::isfinite(x) || x <= 0)
      throw std::runtime_error("Expected a positive finite length in mm");
    return x;
  };
  const bool local = std::string(argv[3]) == "--local-only";
  if (local && argc != 5)
    throw std::runtime_error("Expected --local-only collapse_below_mm");
  const double target = local ? 0 : positive(argv[3]);
  int iterations = local ? 0 : 3;
  if (!local && argc >= 5) {
    size_t end;
    iterations = std::stoi(argv[4], &end);
    if (iterations < 1 || argv[4][end])
      throw std::runtime_error("Expected positive integer iterations");
  }
  const double limit =
      local ? positive(argv[4]) : (argc == 6 ? positive(argv[5]) : 0);
  if (!local && limit > target * 0.01)
    throw std::runtime_error("Collapse limit must not exceed 1% of the target");

  Mesh m;
  readMesh(argv[1], m);
  Stats before(m);
  size_t locked = 0;
  std::vector<Mesh::Edge_index> features;
  if (!local) {
    auto sharp =
        m.add_property_map<Mesh::Edge_index, bool>("e:sharp", false).first;
    PMP::detect_sharp_edges(m, sharpDegrees, sharp);
    for (auto e : m.edges())
      if (sharp[e])
        features.push_back(e);
    auto params = CGAL::parameters::edge_is_constrained_map(sharp);
    PMP::split_long_edges(features, target, m, params);
    for (auto e : m.edges())
      if (sharp[e]) {
        ++locked;
        auto h = m.halfedge(e);
        if ((m.point(m.source(h)) - m.point(m.target(h))).squared_length() >
            16 * target * target / 9)
          throw std::runtime_error("Protected edge exceeds CGAL limit");
      }
    PMP::isotropic_remeshing(m.faces(), target, m,
                             params.protect_constraints(true)
                                 .number_of_iterations(iterations)
                                 .number_of_relaxation_steps(2)
                                 .do_project(true));
    m.collect_garbage();
    quantize(m);
  }
  size_t collapsed = limit > 0 ? collapseShort(m, limit) : 0;
  Stats after(m);
  if (before.chi != after.chi || (limit > 0 && after.poor > before.poor))
    throw std::runtime_error("Topology changed or more poor triangles");
  writeMesh(argv[2], m);
  std::cout << std::setprecision(17)
            << "{\n  \"cgal_version_nr\": " << CGAL_VERSION_NR
            << ",\n  \"local_only\": " << std::boolalpha << local
            << ",\n  \"target_mm\": ";
  if (local)
    std::cout << "null";
  else
    std::cout << target;
  std::cout << ",\n  \"iterations\": " << iterations
            << ",\n  \"sharp_degrees\": "
            << (local ? "null" : std::to_string(int(sharpDegrees)))
            << ",\n  \"sharp_edges\": " << features.size()
            << ",\n  \"protected_edges_after_split\": " << locked
            << ",\n  \"collapse_below_mm\": " << limit
            << ",\n  \"collapsed_edges\": " << collapsed
            << ",\n  \"before\": " << before << ",\n  \"after\": " << after
            << ",\n  \"volume_change_percent\": "
            << 100 * (after.volume / before.volume - 1) << "\n}\n";
  return 0;
} catch (const std::exception &e) {
  std::cerr << e.what() << "\n";
  return 2;
}
