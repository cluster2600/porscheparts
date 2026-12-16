// Verify full face incidence by counting all H12 tetrahedron faces. Full keys
// resolve hash collisions. Every referenced triangle must occur exactly twice.
#include <algorithm>
#include <array>
#include <cstdint>
#include <unordered_map>
#include <vector>
using Face = std::array<int, 3>;
struct Hash {
  size_t operator()(const Face &f) const {
    return uint64_t(f[0]) * 2654435761u ^ uint64_t(f[1]) * 2246822519u ^
           uint64_t(f[2]) * 3266489917u;
  }
};
extern "C" int count_faces(int m, int n, const int *tets, const int64_t *tri) {
  std::unordered_map<Face, int, Hash> counts;
  counts.reserve(n);
  for (int i = 0; i < n; ++i) {
    Face f{int(tri[3 * i]), int(tri[3 * i + 1]), int(tri[3 * i + 2])};
    if (!(f[0] < f[1] && f[1] < f[2]) || !counts.emplace(f, 0).second)
      return 1;
  }
  std::vector<uint8_t> mask(1 << 24);
  for (auto const &item : counts)
    mask[Hash{}(item.first) & 0xffffff] = 1;
  for (int i = 0; i < m; ++i) {
    auto t = tets + 4 * i;
    std::array<int, 4> s{t[0], t[1], t[2], t[3]};
    std::sort(s.begin(), s.end());
    for (int k = 0; k < 4; ++k) {
      Face f{s[k == 0], s[1 + (k <= 1)], s[2 + (k <= 2)]};
      if (!mask[Hash{}(f) & 0xffffff])
        continue;
      auto it = counts.find(f);
      if (it != counts.end())
        ++it->second;
    }
  }
  for (auto const &item : counts)
    if (item.second != 2)
      return 2;
  return 0;
}
