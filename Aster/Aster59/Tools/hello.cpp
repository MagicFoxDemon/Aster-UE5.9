#include <vector>
#include <algorithm>
#include <cstdio>
int main() {
    const std::vector<int> Regions{0,1,2,3,4,5,6};
    if (!std::is_sorted(Regions.begin(),Regions.end())) return 1;
    std::printf("Aster test: _MSC_FULL_VER=%lld, x64=%zu, material regions=%zu\n",
                 static_cast<long long>(_MSC_FULL_VER),sizeof(void*),Regions.size());
    return sizeof(void*) == 8 && _MSC_VER == 1950 ? 0 : 1;
}
