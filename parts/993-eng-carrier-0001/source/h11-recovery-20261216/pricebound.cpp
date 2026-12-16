// Heuristic pricing only. Python checks the complete inventory independently.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <vector>

extern "C" int optimize(int n, int m, const int64_t *start, const int32_t *rows,
                        const double *weight, int iterations, double threshold,
                        double *output, double *history, float *choice) {
    std::vector<int> map(n, -1);
    std::vector<int> reverse, degree;
    std::vector<float> cost, scale, primal, price, load, step;
    std::vector<int> ptr(1, 0), ids, original;
    const double sc = 1.e9;
    double baseline = 0;
    for (int s = 0; s < m; ++s) {
        double value = 0;
        for (int64_t j = start[s]; j < start[s+1]; ++j) {
            const int i = rows[j];
            value += weight[i] - threshold;
        }
        if (!(value > 0)) continue;
        original.push_back(s);
        const float avg = static_cast<float>(sc * value / (start[s+1]-start[s]));
        for (int64_t j = start[s]; j < start[s+1]; ++j) {
            const int i = rows[j];
            if (map[i] == -1) {
                map[i] = static_cast<int>(degree.size());
                degree.push_back(0); reverse.push_back(i); scale.push_back(0);
            }
            int k = map[i];
            ids.push_back(k);
            degree[k]++;
            scale[k] += avg;
        }
        ptr.push_back(static_cast<int>(ids.size()));
        cost.push_back(static_cast<float>(sc * value));
    }
    const int nc = static_cast<int>(degree.size()), ns = static_cast<int>(cost.size());
    if (nc == 0 || ns == 0) return 1;
    std::printf("active stars %d, participating cells %d, incidences %zu\n", ns, nc, ids.size());
    std::fflush(stdout);
    price.resize(nc); load.resize(nc); primal.resize(ns); step.resize(ns);
    for (int i = 0; i < nc; ++i) {
        const double wt = weight[reverse[i]];
        price[i] = wt >= threshold ? static_cast<float>(sc*(wt-threshold)) : 0;
        scale[i] /= degree[i];
        baseline += price[i];
    }
    // Diagonal scaling. For any z, (sum z_i)^2 <=
    // (sum scale_i)(sum z_i^2 / scale_i) within one star.
    for (int s = 0; s < ns; ++s) {
        float denom = 0;
        int maxdeg = 1;
        for (int j=ptr[s]; j<ptr[s+1]; ++j) {
            const int i = ids[j]; denom += scale[i];
            maxdeg = std::max(maxdeg,degree[i]);
        }
        step[s] = .99f / denom;
        primal[s] = 1.f/maxdeg;
    }
    for(int i = 0; i < nc; ++i) scale[i] *= .99f / degree[i];
    double best = baseline;
    for (int it = 0; it <= iterations; ++it) {
        std::fill(load.begin(),load.end(),-1.f);
        double obj = 0;
        for (int s=0; s<ns; ++s) {
            float paid = 0;
            for (int j=ptr[s]; j<ptr[s+1]; ++j) paid += price[ids[j]];
            const float diff = cost[s]-paid;
            obj += std::max(0.f,diff);
            const float prev = primal[s], now = std::clamp(prev+step[s]*diff,0.f,1.f);
            primal[s] = now;
            for (int j=ptr[s]; j<ptr[s+1]; ++j) load[ids[j]] += 2*now-prev;
        }
        for (float p : price) obj += p;
        history[it] = (baseline-obj)/sc;
        if (obj < best) {
            best = obj;
            for (int i=0; i<nc; ++i) output[reverse[i]] = price[i]/sc;
        }
        if ((it % 25)==0 || it==iterations) {
            std::printf("step %d, best heuristic reduction %.9g\n",it,(baseline-best)/sc);
            std::fflush(stdout);
        }
        for(int i = 0; i < nc; ++i) price[i] = std::max(0.f, price[i]+scale[i]*load[i]);
    }
    for (int s = 0; s < ns; ++s) choice[original[s]] = primal[s];
    return 0;
}
