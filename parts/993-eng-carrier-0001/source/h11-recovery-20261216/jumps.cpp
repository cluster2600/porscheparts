// 993 carrier C3D4 interior traction-jump ranking. Compile without fast-math.
// See docs/reports/carrier-current-mechanics-20261104.md. Each paired face
// contributes h_f A_f ||(sigma_i - sigma_j) n_f||^2 / (2 E) to each cell.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

namespace {
struct Face {
    uint32_t a, b, c, owner;
    bool operator<(const Face& f) const {
        if (a != f.a) return a < f.a;
        if (b != f.b) return b < f.b;
        return c < f.c;
    }
    bool same(const Face& f) const { return a == f.a && b == f.b && c == f.c; }
};
static_assert(sizeof(Face) == 16);

struct Vec {
    double x, y, z;
    double norm2() const { return x*x + y*y + z*z; }
};

Vec delta(const double* a, const double* b) {
    return {a[0] - b[0], a[1] - b[1], a[2] - b[2]};
}

double squared_jump(const double* u, const double* v, const Vec& normal) {
    double xx = u[0]-v[0], yy = u[1]-v[1], zz = u[2]-v[2];
    double xy = u[3]-v[3], xz = u[4]-v[4], yz = u[5]-v[5];
    Vec r{xx*normal.x + xy*normal.y + xz*normal.z,
          xy*normal.x + yy*normal.y + yz*normal.z,
          xz*normal.x + yz*normal.y + zz*normal.z};
    return r.norm2();
}
}

// Callers supply C-order, zero-based, hash-checked arrays and zeroed outputs.
// Counts: boundary, interior, nonzero gravity faces, nonzero combined faces.
extern "C" int jumps(uint32_t nv, uint32_t ne, const double* vertices, const int64_t* tets,
                     const double* gravity, const double* combined, double modulus,
                     double* g, double* c, uint8_t* degree, uint64_t* counts) {
    if (!ne || !nv || !std::isfinite(modulus) || modulus <= 0) return 1;
    const double* stress[2] = {gravity, combined};
    double* results[2] = {g, c};
    try {
        std::vector<Face> faces;
        faces.reserve(4ULL*ne);
        for (uint32_t i = 0; i < ne; ++i) {
            const int64_t* t = tets + 4ULL*i;
            uint32_t ids[4];
            for (int j = 0; j < 4; ++j) {
                if (t[j] < 0 || t[j] >= nv) return 2;
                ids[j] = uint32_t(t[j]);
            }
            std::sort(ids, ids + 4);
            if (ids[0]==ids[1] || ids[1]==ids[2] || ids[2]==ids[3]) return 3;
            faces.push_back({ids[0], ids[1], ids[2], i});
            faces.push_back({ids[0], ids[1], ids[3], i});
            faces.push_back({ids[0], ids[2], ids[3], i});
            faces.push_back({ids[1], ids[2], ids[3], i});
        }
        std::sort(faces.begin(), faces.end());
        for (size_t p = 0; p < faces.size();) {
            const Face& f = faces[p++];
            if (p == faces.size() || !f.same(faces[p])) { ++counts[0]; continue; }
            uint32_t i = f.owner, j = faces[p++].owner;
            if (i == j || (p < faces.size() && f.same(faces[p]))) return 4;
            ++counts[1];
            ++degree[i]; ++degree[j];
            const double* a = vertices + 3ULL*f.a;
            const double* b = vertices + 3ULL*f.b;
            const double* d = vertices + 3ULL*f.c;
            Vec u = delta(b,a), v = delta(d,a);
            Vec w{u.y*v.z - u.z*v.y, u.z*v.x - u.x*v.z, u.x*v.y - u.y*v.x};
            double norm = std::sqrt(w.norm2());
            double h = std::sqrt(std::max({u.norm2(), v.norm2(), delta(d,b).norm2()}));
            if (!(norm > 0 && h > 0 && std::isfinite(norm) && std::isfinite(h))) return 5;
            Vec normal{w.x/norm, w.y/norm, w.z/norm};
            double weight = h * (norm/2) / (2*modulus);
            for (int k = 0; k < 2; ++k) {
                double term = weight * squared_jump(stress[k] + 6ULL*i, stress[k] + 6ULL*j, normal);
                if (!std::isfinite(term) || term < 0) return 6;
                counts[k+2] += term > 0;
                results[k][i] += term;
                results[k][j] += term;
            }
        }
    } catch (...) { return 7; }
    return 0;
}
