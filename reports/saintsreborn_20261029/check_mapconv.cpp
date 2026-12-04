// Independent smoke checks against the original sibling library, no game data.
#include "gltf_import.h"
#include "collision.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <stdexcept>

int main(int argc, char** argv) {
  try {
    if (argc != 2) throw std::runtime_error("expected path to sample_arena.glb");
    auto map = mapconv::ImportGltf(argv[1]);
    if (map.tris.empty() || map.materials.empty() || map.markers.empty()) throw std::runtime_error("sample import is empty");
    for (const auto& t : map.tris) for (int i = 0; i < 3; ++i) for (int c = 0; c < 3; ++c)
      if (!std::isfinite(t.p[i][c]) || !std::isfinite(t.n[i][c])) throw std::runtime_error("non-finite sample geometry");
    std::printf("PASS sample GLB: %zu triangles, %zu materials, %zu markers, finite positions/normals\n", map.tris.size(), map.materials.size(), map.markers.size());
    for (int count : {1, 32, 257}) {
      std::vector<mapconv::CollisionItem> items;
      std::vector<uint32_t> expected;
      for (int i = 0; i < count; ++i) {
        const uint32_t key = uint32_t(i * 17 + 3);
        items.push_back({key, {float(i), 0, 0}, {float(i + 1), 1, 1}}); expected.push_back(key);
      }
      auto bytes = mapconv::BuildMoppBlock(items);
      auto blocks = mapconv::ParseMoppBlocks(bytes);
      if (blocks.size() != 1) throw std::runtime_error("wrong block count");
      auto keys = mapconv::MoppKeys(blocks[0].code);
      std::sort(keys.begin(), keys.end());
      if (keys != expected) throw std::runtime_error("MOPP keys differ");
      std::printf("PASS MOPP key coverage: %d items\n", count);
    }
    return 0;
  } catch (const std::exception& e) { std::printf("FAIL %s\n", e.what()); return 1; }
}
