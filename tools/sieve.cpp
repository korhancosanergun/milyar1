// Segmented Eratosthenes; all products of residues fit uint64_t.
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <vector>
int main() {
    constexpr int bound = 1000000000, width = 1 << 20, limit = 100000;
    std::vector<int> primes, factor(limit+1);
    std::vector<bool> composite(31623);
    for (int p=2; p<=31622; ++p) if (!composite[p]) {
        primes.push_back(p);
        for (int j=p*p; j<=31622; j+=p) composite[j]=true;
    }
    int count=0;
    for (int lo=2; lo<=bound; lo+=width) {
        int hi=std::min(bound+1,lo+width);
        std::vector<unsigned char> used(hi-lo);
        for (int p:primes) {
            if (p*p>=hi) break;
            for (int j=std::max(p*p,((lo+p-1)/p)*p); j<hi; j+=p) used[j-lo]=1;
        }
        for (int p=lo; p<hi; ++p) if (!used[p-lo]) {
            ++count;
            uint64_t r=1;
            // Left-to-right binary exponentiation, independently of the original sieve.
            for (int bit=29; bit>=0; --bit) {
                r=r*r%p;
                if ((999999999>>bit)&1) r=r*10%p;
            }
            for (int k=p-int(r); k<=limit; k+=p) if (!factor[k]) factor[k]=p;
        }
    }
    if (count!=50847534) return 1;
    for (int k=limit; k>=1; --k) std::cout<<k<<','<<factor[k]<<'\n';
    return !std::cout;
}
