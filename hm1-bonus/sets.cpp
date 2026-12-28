// clang++ -std=c++17 -O3 sets.cpp -o sets
// ./sets            ./sets bench            ./sets 3 'A-B=A' fast
#include <algorithm>
#include <array>
#include <cassert>
#include <chrono>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
using namespace std;
using Mask = uint32_t;
using Env = array<Mask,26>;

bool subset(Mask a, Mask b) { return (a & ~b) == 0; }
int card(Mask a) { return __builtin_popcount(a); }
vector<Mask> power(Mask a) {
    vector<Mask> p;
    for (Mask b=a;; b=(b-1)&a) {
        p.push_back(b);
        if (!b) return p;
    }
}

struct Parser {
    string s;
    size_t pos=0;
    string vars;
    explicit Parser(string input): s(input) {}
    char peek() {
        while (pos<s.size() && isspace((unsigned char)s[pos])) ++pos;
        return pos<s.size() ? s[pos] : '\0';
    }
    [[noreturn]] void error(string msg) {
        throw invalid_argument("Position "+to_string(pos+1)+": "+msg);
    }
    string atom() {
        char c=peek();
        if (c=='!') { ++pos; return atom()+"!"; }
        if (c=='(') {
            ++pos;
            string t=expr();
            if (peek()!=')') error("expected ')'");
            ++pos;
            return t;
        }
        if (c<'A' || c>'Z') error("expected A..Z, '!' or '('");
        if (vars.find(c)==string::npos) vars+=c;
        ++pos;
        return string(1,c);
    }
    int prec(char c) {
        return c=='|' ? 1 : c=='^' ? 2 : c=='&'||c=='-' ? 3 : 0;
    }
    string expr(int minp=1) {
        string out=atom();
        while (prec(peek())>=minp) {
            char op=s[pos++];
            out+=expr(prec(op)+1);
            out+=op;
        }
        return out;
    }
    string parse() {
        string lhs=expr();
        if (peek()==')') error("extra ')'");
        if (peek()!='=') error("expected '='");
        ++pos;
        string rhs=expr();
        if (peek()==')') error("extra ')'");
        if (peek()) error("unexpected character after expression");
        sort(vars.begin(),vars.end());
        return lhs+rhs+"^";
    }
};

Mask eval(const string& code, const Env& v, Mask U) {
    Mask st[128];
    int t=0;
    for (char c: code) {
        if (c>='A' && c<='Z') st[t++]=v[c-'A'];
        else if (c=='!') st[t-1]^=U;
        else {
            Mask b=st[--t];
            Mask& a=st[t-1];
            switch(c) {
                case '|': a|=b; break;
                case '&': a&=b; break;
                case '-': a&=~b; break;
                case '^': a^=b; break;
            }
        }
    }
    return st[0];
}
struct Law {
    string vars, code;
    explicit Law(string s) {
        if (s.size()>128) throw length_error("input longer than 128 bytes");
        Parser p(s);
        code=p.parse();
        vars=p.vars;
    }
};
struct Result { bool valid; uint64_t count; Env values; };

__attribute__((noinline))
Result check(const Law& law, int n, bool fast) {
    if (n<0 || n>31) throw invalid_argument("need 0 <= n <= 31");
    int w=(fast && n>0) ? 1 : n;
    int bits=w*law.vars.size();
    if (bits>=64) throw overflow_error("too many assignments for uint64_t");
    uint64_t total=uint64_t(1)<<bits;
    Mask U=(Mask(1)<<w)-1;
    Env v{};
    for (uint64_t i=0; i<total; ++i) {
        uint64_t digits=i;
        for (char c: law.vars) {
            v[c-'A']=digits&U;
            digits>>=w;
        }
        if (eval(law.code,v,U)) return {false,i+1,v};
    }
    return {true,total,v};
}

void show(const Law& law, Result r) {
    cout << (r.valid?"OK ":"FAIL ") << r.count;
    if (!r.valid) for (char c: law.vars) {
        cout << ' ' << c << "={";
        Mask a=r.values[c-'A'];
        bool sep=false;
        for (int j=0; a; ++j,a>>=1) if (a&1) {
            if (sep) cout << ',';
            cout << j;
            sep=true;
        }
        cout << '}';
    }
    cout << '\n';
}
void tests() {
    assert(subset(5,7) && !subset(6,5) && card(5)==2);
    assert(power(5)==vector<Mask>({5,4,1,0}));
    assert(check(Law("A=!A"),0,true).valid);
    for (string s: {"A=B)","A=", "A|=B", "A=(B", "A=B C"}) {
        try { Law bad(s); throw logic_error("parser missed an error"); }
        catch (const invalid_argument& e) { cout << s << "  " << e.what() << '\n'; }
    }
    vector<pair<string,bool>> cases={
        {"!(A|B)=!A&!B",true}, {"!(A&B)=!A|!B",true},
        {"A&(B|C)=(A&B)|(A&C)",true}, {"!!A=A",true},
        {"A-B=A",false}, {"A^B=B^A",true}, {"(A-B)-C=A-(B-C)",false}
    };
    for (auto [s,expected]: cases) {
        cout << s << '\n';
        Law law(s);
        for (bool fast: {false,true}) {
            auto r=check(law,3,fast);
            assert(r.valid==expected);
            show(law,r);
        }
    }
}
volatile uint64_t sink=0;
double measure(const Law& law, int n, bool fast) {
    int bits=4*(fast?1:n);
    int reps=1<<max(0,21-bits);
    auto start=chrono::steady_clock::now();
    for (int j=0; j<reps; ++j) {
        Result r=check(law,n,fast);
        if (!r.valid) throw logic_error("benchmark law is false");
        sink+=r.count;
    }
    auto dt=chrono::steady_clock::now()-start;
    return chrono::duration<double,micro>(dt).count()/reps;
}
int main(int argc,char** argv) try {
    if (argc==1) tests();
    else if (argc==2 && string(argv[1])=="bench") {
        Law law("A-(B|C|D)=((A-B)-C)-D");
        cout << "n full_us fast_us ratio" << endl;
        for (int n=1; n<=8; ++n) {
            double a=measure(law,n,false), b=measure(law,n,true);
            cout << n << ' ' << a << ' ' << b << ' ' << a/b << endl;
        }
    } else if (argc==3 || (argc==4 && string(argv[3])=="fast")) {
        Law law(argv[2]);
        show(law,check(law,stoi(argv[1]),argc==4));
    } else throw invalid_argument("usage: ./sets [bench | N 'equation' [fast]]");
} catch (const exception& e) { cerr << e.what() << '\n'; return 1; }
