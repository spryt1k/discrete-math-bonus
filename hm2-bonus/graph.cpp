// clang++ -O3 -std=c++17 graph.cpp -o graph && ./graph
// ./graph arcs > arcs.csv
#include <algorithm>
#include <cassert>
#include <iomanip>
#include <iostream>
#include <numeric>
#include <random>
#include <set>
#include <string>
#include <vector>
using namespace std;
const int N=10000, M=50000, G=20, L=N/G;
using Arcs=set<pair<int,int>>;
mt19937 rng;
// Rejection makes the number of remaining outcomes divisible by m.
int draw(int m) {
    uint64_t size=uint64_t(1)<<32;
    uint64_t t=size-size%m;
    uint32_t x;
    do { x=rng(); } while (x>=t);
    return x%m;
}
Arcs build(int p,int q) {
    rng.seed(3106);
    Arcs a;
    while (a.size()<M) {
        int x=draw(N), y;
        if (p<0) y=draw(N);
        else {
            int g=x/L;
            if (draw(100)>=p) g=(g+1+draw(G-1))%G;
            y=g*L+(draw(100)<q ? 0 : draw(L));
        }
        if (x!=y) a.emplace(x,y);
    }
    return a;
}
vector<int> hubs(const Arcs& a) {
    vector<int> deg(N), id(N);
    iota(id.begin(),id.end(),0);
    for (auto [u,v]:a) { ++deg[u]; ++deg[v]; }
    stable_sort(id.begin(),id.end(),[&](int i,int j){return deg[i]>deg[j];});
    id.resize(G);
    cout<<"top degrees "<<deg[id[0]]<<".."<<deg[id.back()]<<" ids:";
    for (int x:id) cout<<' '<<x;
    cout<<'\n';
    return id;
}
void stats(const Arcs& a, const vector<int>& removed) {
    vector<bool> off(N,false);
    for (int x:removed) off[x]=true;
    vector<vector<int>> adj(N);
    int live=0, internal=0;
    for (auto [u,v]:a) if (!off[u] && !off[v]) {
        adj[u].push_back(v);
        adj[v].push_back(u);
        ++live;
        internal+=u/L==v/L;
    }
    for (auto& row:adj) {
        sort(row.begin(),row.end());
        row.erase(unique(row.begin(),row.end()),row.end());
    }
    int n=N-removed.size(), largest=0, D=-1, x=-1, y=-1;
    vector<int> d(N), queue(N), comps;
    long long ok=0, reached=0, sum=0, total=1LL*n*(n-1)/2;
    vector<bool> seen(N,false);
    for (int s=0; s<N; ++s) if (!off[s]) {
        fill(d.begin(),d.end(),-1);
        d[s]=0; queue[0]=s;
        int tail=1;
        for (int i=0; i<tail; ++i) {
            int u=queue[i];
            for (int v:adj[u]) if (d[v]<0) {
                d[v]=d[u]+1; queue[tail++]=v;
            }
        }
        if (!seen[s]) {
            comps.push_back(tail);
            largest=max(largest,tail);
            for (int i=0;i<tail;++i) seen[queue[i]]=true;
        }
        for (int i=0;i<tail;++i) {
            int v=queue[i];
            if (s>=v) continue;
            ++reached; sum+=d[v]; ok+=d[v]<=6;
            if (d[v]>D) { D=d[v]; x=s; y=v; }
        }
    }
    long long check=0;
    for (int m:comps) check+=1LL*m*(m-1)/2;
    assert(check==reached);
    sort(comps.rbegin(),comps.rend());
    cout<<"n="<<n<<" arcs="<<live<<" internal="<<internal
        <<" components="<<comps.size()<<" largest="<<largest
        <<" share="<<100.*largest/n<<" D="<<D<<" pair="<<x<<','<<y
        <<" ok="<<ok<<"/"<<total<<" pct="<<100.*ok/total
        <<" mean="<<1.*sum/reached<<" unreachable="<<total-reached<<'\n';
    if (comps.size()>1) cout<<"second largest="<<comps[1]<<'\n';
    cout.flush();
}
int main(int argc, char** argv) {
    if (argc==2 && string(argv[1])=="arcs") {
        cout<<"source,target\n";
        for (auto [u,v]:build(80,20)) cout<<u<<','<<v<<'\n';
        return 0;
    }
    cout<<fixed<<setprecision(6);
    for (auto [p,q]:vector<pair<int,int>>{
            {80,20},{-1,0},{60,20},{95,20},{80,0},{80,40}}) {
        auto a=build(p,q);
        cout<<"p="<<p<<" q="<<q<<'\n';
        auto h=hubs(a);
        stats(a,{});
        stats(a,h);
    }
}
