#pragma once

#include "TrackShortcut.h"

#include <algorithm>
#include <array>
#include <cwctype>
#include <filesystem>
#include <map>
#include <set>
#include <string>
#include <system_error>
#include <utility>
#include <vector>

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

inline bool AudioFile(const fs::path& path) {
    const auto extension = FoldCase(path.extension().wstring());
    return extension == L".mp3" || extension == L".wav" || extension == L".m4a";
}

enum Origin { Direct, FileLink, DirectoryLink, Shortcut };

struct Input {
    fs::path path;       // A usable audio filename (never a .lnk).
    fs::path logical;    // A stable entry in the configured Tracks tree.
    fs::path resolved;   // The resolved source, for alias detection and hashing.
    Origin origin;
};

inline std::vector<Input> Discover(const fs::path& tracks) {
    std::error_code error;
    const auto root = fs::absolute(tracks, error).lexically_normal();
    if (error) return {};

    // Process real paths before aliases, and NTFS links before .lnk files.
    // A canonical directory is visited once across all three queues.
    std::array<std::map<fs::path, fs::path, PathOrder>, 4> queues;
    queues[IsReparsePoint(root) ? DirectoryLink : Direct].emplace(root, root);
    std::set<fs::path> visited;
    std::vector<Input> candidates;
    for (;;) {
        Origin origin = Direct;
        while (queues[origin].empty() && origin != Shortcut)
            origin = static_cast<Origin>(origin + 1);
        auto& pending = queues[origin];
        if (pending.empty()) break;
        const auto [logicalDirectory, directory] = *pending.begin();
        pending.erase(pending.begin());
        const auto resolved = fs::canonical(directory, error);
        if (error || visited.count(Identity(resolved))) continue;
        auto it = fs::directory_iterator(directory, fs::directory_options::skip_permission_denied, error);
        if (error) continue;
        visited.insert(Identity(resolved));
        for (const auto end = fs::directory_iterator{}; it != end; it.increment(error)) {
            const auto& path = it->path();
            const auto logical = logicalDirectory / path.filename();
            const bool reparse = IsReparsePoint(path);
            // Do not follow redirectors *inside* a folder shortcut target.
            // NTFS links discovered directly from Tracks are unchanged.
            if (origin == Shortcut && reparse) continue;
            std::error_code entryError;
            const auto status = it->status(entryError);
            if (entryError) continue;
            if (fs::is_directory(status)) {
                queues[origin == Direct && reparse ? DirectoryLink : origin].emplace(logical, path);
            } else if (fs::is_regular_file(status)) {
#ifdef _WIN32
                if (!reparse && FoldCase(path.extension().wstring()) == L".lnk") {
                    const auto target = shortcuts::ReadTarget(resolved / path.filename());
                    if (!target) continue;
                    if (target->attributes & FILE_ATTRIBUTE_DIRECTORY) {
                        queues[Shortcut].emplace(logical, target->path);
                    } else if (AudioFile(target->path)) {
                        auto canonical = fs::canonical(target->path, entryError);
                        if (!entryError)
                            candidates.push_back({target->path, logical, std::move(canonical), Shortcut});
                    }
                    continue;
                }
#endif
                if (!AudioFile(path)) continue;
                auto target = fs::canonical(path, entryError);
                if (!entryError)
                    candidates.push_back({path, logical, std::move(target),
                                          origin == Direct && reparse ? FileLink : origin});
            }
        }
    }

    // Keep the previously supported spelling for duplicates, then sort the
    // actual music list by its logical paths rather than by library locations.
    std::sort(candidates.begin(), candidates.end(), [](const Input& a, const Input& b) {
        if (a.origin != b.origin) return a.origin < b.origin;
        return PathOrder{}(a.logical, b.logical);
    });
    std::set<fs::path> seenFiles;
    candidates.erase(std::remove_if(candidates.begin(), candidates.end(), [&](const Input& input) {
        return !seenFiles.insert(Identity(input.resolved)).second;
    }), candidates.end());
    std::sort(candidates.begin(), candidates.end(), [](const Input& a, const Input& b) {
        return PathOrder{}(a.logical, b.logical);
    });
    return candidates;
}

}  // namespace eatrax::trackfiles
