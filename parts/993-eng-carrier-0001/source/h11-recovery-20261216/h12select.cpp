// Candidate H12 packings only. The separate verifier checks all selected stars.
#include "repack.cpp"
#include <cstdint>
#include <array>
#include <numeric>

using Price = std::array<double, 3>;

struct Packing {
    const int64_t *start;
    const int *parents;
    std::vector<int> owner;
    std::vector<uint8_t> selected;
    std::vector<Price> scores;
    std::vector<double> value;
    std::vector<std::array<int,6>> incident;
    std::vector<uint8_t> degree;
    Price coverage{};
    int splits = 0, stars = 0;
    static constexpr double goal = .500010002;
    bool done() const { return *std::min_element(coverage.begin(), coverage.end()) >= goal; }
    int count(int i) const { return int(start[i+1]-start[i]); }
    bool fits(int i) const {
        for (int j=start[i]; j<start[i+1]; ++j)
            if (owner[parents[j]] >= 0) return false;
        return true;
    }
    void set(int i, bool add) {
        int sign=add ? 1:-1;
        for (int j=start[i];j<start[i+1];++j) owner[parents[j]]=add ? i:-1;
        selected[i]=add;
        for (int k=0;k<3;++k) coverage[k]+=sign*scores[i][k];
        splits+=sign*count(i);
        stars+=sign;
    }
    // Try inserting i, dropping the adjacent incumbents, and repacking all
    // newly freed cells in priority order. Revert unless weighted value rises.
    bool exchange(int i, const std::vector<double>& priority) {
        if (selected[i]) return false;
        std::vector<int> old, fresh, options;
        double gain=value[i];
        for(int j=start[i];j<start[i+1];++j){
            int a=owner[parents[j]];
            if (a<0) continue;
            old.push_back(a);
            gain-=value[a];
            set(a,false);
        }
        set(i,true);
        for (int a:old) for (int j=start[a];j<start[a+1];++j) {
            int p=parents[j];
            if (owner[p]>=0) continue;
            for(int k=0;k<degree[p];++k){
                int b=incident[p][k];
                if (b!=a && fits(b)) options.push_back(b);
            }
        }
        std::sort(options.begin(),options.end(),[&](int a,int b){
            return priority[a]==priority[b] ? a<b : priority[a]>priority[b];
        });
        for(int b:options) if(fits(b)){
            gain+=value[b]; fresh.push_back(b); set(b,true);
        }
        if (gain>1e-18) return true;
        set(i,false);
        for(int b:fresh) set(b,false);
        for(int a:old) set(a,true);
        return false;
    }
};

// Returns an exact disjoint roster. No solver-capacity or quality admission.
extern "C" int pack(int m, int cells, const int64_t *starts, const int *parents,
                     const double *weights, const uint8_t *skip, double gravity, double exponent,
                     int focus, int rounds, uint8_t *result, double *trace) {
    try {
        Packing s{starts,parents};
        s.owner.assign(cells,-1);
        s.selected.resize(m);
        s.scores.resize(m);
        s.value.resize(m);
        s.degree.resize(cells);
        s.incident.resize(cells);
        std::vector<double> priority(m);
        std::vector<int> order;
        order.reserve(m);
        for(int i=0;i<m;++i) if(!skip[i]) {
            Price score{};
            for(int j=starts[i];j<starts[i+1];++j) {
                int p=parents[j];
                if (p<0 || p>=cells || s.degree[p]>=6) return 1;
                s.incident[p][s.degree[p]++]=i;
                for(int k=0;k<3;++k) score[k]+=weights[3*p+k];
            }
            s.scores[i]=score;
            s.value[i]=score[0]*gravity+score[1]*(1-gravity);
            priority[i]=s.value[i]/std::pow(double(s.count(i)),exponent);
            order.push_back(i);
        }
        std::sort(order.begin(),order.end(),[&](int a,int b){
            return priority[a]==priority[b] ? a<b : priority[a]>priority[b];
        });
        int total=int(order.size());
        auto note=[&](int j,int changes) {
            trace[6*j]=s.stars; trace[6*j+1]=s.splits; trace[6*j+2]=changes;
            for(int k=0;k<3;++k) trace[6*j+3+k]=s.coverage[k];
        };
        // Repack high-value neighborhoods before moving into the tail.
        int pos=0, step=0;
        for (int end : {std::min(total,focus), total}) {
            if(end<=pos || s.done()) break;
            for(;pos<end && !s.done();++pos) if(s.fits(order[pos])) s.set(order[pos],true);
            note(step++,0);
            for(int pass=0;pass<rounds && !s.done();++pass) {
                int changes=0;
                for(int j=0;j<pos && !s.done();++j)
                    changes+=s.exchange(order[j],priority);
                note(step++,changes);
                if(!changes) break;
            }
        }
        if (s.done()) {
            // Drop low-priority stars whose removal preserves every target.
            for(auto it=order.rbegin();it!=order.rend();++it) if (s.selected[*it]) {
                int i=*it;
                bool keep=false;
                for(int k=0;k<3;++k) keep|=(s.coverage[k]-s.scores[i][k]<s.goal);
                if(!keep) s.set(i,false);
            }
        }
        note(step,0);
        std::copy(s.selected.begin(),s.selected.end(),result);
    } catch (...) { return 2; }
    return 0;
}

// Evaluate both coordinate frames, enforcing the same positive ordering for
// each child. Signed volumes use the same 0.5 mm^3 bound as verify_plan.py.
static int anchor(const Tetrahedron &p, bool same) {
    Matrix d=p.bottomRows<3>().rowwise()-p.row(0);
    double v=d.determinant()/6.;
    if (!(v>0. && v<=.5 && condition(inverse_regular*d)<999999.999)) return 0;
    int good=0;
    for(int j=0;j<4;++j){
        for (int k=0;k<3;++k) d.row(k)=p.row(j^(k+1))-p.row(j);
        if(condition(d)<999999.999) good |= (1<<j);
        if (good && same) break;
    }
    return good;
}

extern "C" void materialize(int lo,int hi,int nodes,const int *tets,const double *v,const double *u,
                            const int64_t *edges,const int64_t *offsets,const int64_t *parents,
                            const int64_t *nums,const int64_t *dens,double *original,double *serialized,
                            int64_t *children,uint8_t *ok) {
    for (int i=lo; i<hi; ++i) {
        int a=edges[2*i], b=edges[2*i+1];
        double *pts[2]={original+3*i,serialized+3*i};
        const double *vertices[2]={v,u};
        bool good=true;
        for(int z=0;z<2;++z) for(int k=0;k<3;++k){
            Axis coord;
            if(!coord.init(vertices[z][3*a+k],vertices[z][3*b+k]) ||
                !coord.eval(int(nums[i]),int(dens[i]),pts[z][k])) good=false;
        }
        for(int j=offsets[i];good && j<offsets[i+1];++j){
            const int *tet=tets+4*parents[j];
            int ia=-1,ib=-1;
            bool same=true;
            for(int k=0;k<4;++k) {
                if(tet[k]==a) ia=k;
                if(tet[k]==b) ib=k;
                int p=3*tet[k];
                if(v[p]!=u[p] || v[p+1]!=u[p+1] || v[p+2]!=u[p+2]) same=false;
            }
            if(ia<0 || ib<0){good=false; break;}
            for(int side=0;side<2;++side) {
                int common=15;
                int index=side?ia:ib;
                for(int z=0;z<(same?1:2);++z){
                    Tetrahedron xyz;
                    for(int k=0;k<4;++k)
                        xyz.row(k)=Eigen::Map<const Vector>(k==index?pts[z]:vertices[z]+3*tet[k]).transpose();
                    common&=anchor(xyz,same);
                }
                if(!common){good=false;break;}
                int pivot=__builtin_ctz((unsigned)common);
                for(int k=0;k<4;++k){
                    int x=k^pivot;
                    children[8*j+4*side+k] = x==index?nodes+i:tet[x];
                }
            }
        }
        ok[i]=good;
    }
}
