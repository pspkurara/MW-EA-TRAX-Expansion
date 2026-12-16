#pragma once

#include <algorithm>
#include <cwctype>
#include <filesystem>
#include <set>
#include <string>
#include <system_error>
#include <utility>
#include <vector>

#ifdef _WIN32
#include <Windows.h>
#endif

namespace eatrax::trackfiles {
namespace fs = std::filesystem;

inline std::wstring FoldCase(std::wstring value) {
    std::transform(value.begin(), value.end(), value.begin(),
                   [](wchar_t c) { return static_cast<wchar_t>(std::towlower(c)); });
    return value;
}

struct PathOrder {
    bool operator()(const fs::path& left, const fs::path& right) const {
        const auto lhs = FoldCase(left.wstring());
        const auto rhs = FoldCase(right.wstring());
        if (lhs != rhs) return lhs < rhs;
        return left.native() < right.native();
    }
};

inline fs::path Identity(const fs::path& canonical) {
#ifdef _WIN32
    return FoldCase(canonical.wstring());
#else
    return canonical;
#endif
}

inline bool IsReparsePoint(const fs::path& path) {
#ifdef _WIN32
    // An NTFS directory junction is a reparse point but not necessarily a
    // filesystem::file_type::symlink.
    const DWORD attributes = GetFileAttributesW(path.c_str());
    return attributes != INVALID_FILE_ATTRIBUTES && (attributes & FILE_ATTRIBUTE_REPARSE_POINT);
#else
    std::error_code error;
    return fs::is_symlink(path, error);
#endif
}

struct Input {
    fs::path path;       // The entry under Tracks, for metadata and display.
    fs::path resolved;   // The resolved source, for alias detection and hashing.
    bool linkedDirectory;
    bool linkedFile;
};

inline std::vector<Input> Discover(const fs::path& tracks) {
    std::error_code error;
    auto root = fs::absolute(tracks, error).lexically_normal();
    if (error) return {};

    // Walk real directories first so another alias cannot displace existing
    // local tracks or their settings. Each resolved directory is visited once,
    // even if a link/junction points back to an ancestor or to Tracks itself.
    std::set<fs::path, PathOrder> local, linked;
    (IsReparsePoint(root) ? linked : local).insert(root);
    std::set<fs::path> visited;
    std::vector<Input> candidates;
    while (!local.empty() || !linked.empty()) {
        const bool linkedDirectory = local.empty();
        auto& pending = linkedDirectory ? linked : local;
        const auto directory = *pending.begin();
        pending.erase(pending.begin());
        const auto resolved = fs::canonical(directory, error);
        if (error || visited.count(Identity(resolved))) continue;
        auto it = fs::directory_iterator(directory, fs::directory_options::skip_permission_denied, error);
        if (error) continue;
        visited.insert(Identity(resolved));
        for (const auto end = fs::directory_iterator{}; it != end; it.increment(error)) {
            const auto& path = it->path();
            std::error_code entryError;
            const auto status = it->status(entryError);
            if (entryError) continue; // including broken links
            if (fs::is_directory(status)) {
                (linkedDirectory || IsReparsePoint(path) ? linked : local).insert(path);
            } else if (fs::is_regular_file(status)) {
                const auto extension = FoldCase(path.extension().wstring());
                if (extension != L".mp3" && extension != L".wav" && extension != L".m4a") continue;
                auto target = fs::canonical(path, entryError);
                if (!entryError) {
                    candidates.push_back({path, std::move(target), linkedDirectory, IsReparsePoint(path)});
                }
            }
        }
    }

    // Pick one spelling of each resolved source. Real paths take precedence;
    // old per-file links take precedence over newly supported directory links.
    // The game list itself retains the lexical path order used before.
    const auto rank = [](const Input& input) {
        return input.linkedDirectory ? 2 : (input.linkedFile ? 1 : 0);
    };
    std::sort(candidates.begin(), candidates.end(), [&](const Input& a, const Input& b) {
        if (rank(a) != rank(b)) return rank(a) < rank(b);
        return PathOrder{}(a.path, b.path);
    });
    std::set<fs::path> seenFiles;
    candidates.erase(std::remove_if(candidates.begin(), candidates.end(), [&](const Input& input) {
        return !seenFiles.insert(Identity(input.resolved)).second;
    }), candidates.end());
    std::sort(candidates.begin(), candidates.end(), [](const Input& a, const Input& b) {
        return PathOrder{}(a.path, b.path);
    });
    return candidates;
}

}  // namespace eatrax::trackfiles
