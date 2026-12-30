// One CUDA thread per parameter set and experiment. SI except crank speed (rpm).
#define DEVICE __attribute__((device)) inline
struct Case {
    double m, circ, eta, area, roll, rot, grip, torque[9], ratio[6], low[6], high[6];
};
struct Result { double seconds, metres, window; };
struct State { double gear, rpm, speed, time, distance, acceleration, torque, drive, air, rolling; };
const double tau=6.283185307179586, g=9.80665;

DEVICE double torque(const Case& p, double n){
    int j = n<5500 ? int((n-3000)/500) : 5+int((n-5500)/250);
    if (j>7) j=7;
    double u = j<5 ? (n-3000-500*j)/500 : (n-5500-250*(j-5))/250;
    return p.torque[j]+u*(p.torque[j+1]-p.torque[j]);
}

DEVICE State forces(const Case& p, int gear, double v, double rpm, double time, double distance){
    double t = gear ? torque(p,rpm) : 0;
    double f = gear ? t*tau*p.ratio[gear-1]*p.eta/p.circ : 0;
    if(f>p.grip*p.m*g) f=p.grip*p.m*g;
    double air=0.5*1.225*p.area*v*v, roll=p.m*g*p.roll;
    return {double(gear),rpm,v,time,distance,(f-air-roll)/(p.m*(1+p.rot)),t,f,air,roll};
}

// Integrate dt/dn and dx/dn in rising speed. Every torque knot is a bin edge.
DEVICE bool pull(const Case& p, int gear, double start, double stop, int sub,
                 Result& r, State *trace, int& count){
    double k=p.circ/(60*p.ratio[gear-1]);
    if(start<3000-1e-7 || stop>6250+1e-7 || start>=stop) return false;
    double a=start;
    for (int bin=int(start/25)+1; a<stop && bin<=251; ++bin){
        double b = 25*bin<stop ? 25*bin : stop;
        if(b<=a) continue;
        double dn=(b-a)/sub;
        for(int l=0;l<sub;++l){
            double n=a+(l+0.5)*dn, v=k*n;
            State s=forces(p,gear,v,n,0,0);
            if(!(s.acceleration>0)) return false;
            double dt=k*dn/s.acceleration;
            r.seconds+=dt;
            r.metres+=v*dt;
        }
        a=b;
        if(trace && count<1024)
            trace[count++]=forces(p,gear,k*b,b,r.seconds,r.metres);
    }
    return a==stop;
}

extern "C" __attribute__((global)) void simulate(const Case *input, Result *out, State *history,
                                                unsigned cases, int sub, unsigned base){
    unsigned i=__nvvm_read_ptx_sreg_ctaid_x()*__nvvm_read_ptx_sreg_ntid_x()+__nvvm_read_ptx_sreg_tid_x();
    if(i>=cases*7) return;
    unsigned idx=i%cases;
    int mode=i/cases;
    const Case& p=input[idx];
    State *trace=idx==base ? history+mode*1024 : nullptr;
    Result r={0,0,0};
    int count=0;
    bool good=true;
    if(mode){
        int j=mode-1;
        double k=p.circ/(60*p.ratio[j]);
        if(trace) trace[count++]=forces(p,mode,k*4500,4500,0,0);
        good=pull(p,mode,4500,5750,sub,r,trace,count);
        Result window={0,0,0};
        good=good && pull(p,mode,p.low[j]/3.6/k,p.high[j]/3.6/k,sub,window,nullptr,count);
        r.window=window.seconds;
    }else{
        double v=4500*p.circ/(60*p.ratio[0]);
        for(int gear=1;gear<=6 && good;++gear){
            double k=p.circ/(60*p.ratio[gear-1]);
            double start=gear==1 ? 4500 : v/k;
            double stop=gear==6 ? 255/3.6/k : 6250;
            if(trace) trace[count++]=forces(p,gear,v,start,r.seconds,r.metres);
            good=pull(p,gear,start,stop,sub,r,trace,count);
            v=k*stop;
            if(gear==6 || !good) break;
            // 250 ms open clutch. Propagate road load with a midpoint time step.
            double dt=0.25/(10*sub);
            for(int tick=0;tick<10;++tick){
                for(int l=0;l<sub;++l){
                    double mid=v+0.5*dt*forces(p,0,v,0,0,0).acceleration;
                    r.metres+=mid*dt;
                    v+=dt*forces(p,0,mid,0,0,0).acceleration;
                    r.seconds+=dt;
                }
                if(trace && tick<9) trace[count++]=forces(p,0,v,0,r.seconds,r.metres);
            }
        }
        r.window=0;
    }
    if(trace && count<1024) trace[count]={-1};
    if(!good || count>=1024) r.seconds=-1;
    out[i]=r;
}
