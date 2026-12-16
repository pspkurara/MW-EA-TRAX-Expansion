#pragma once

#ifdef _WIN32

#include <Windows.h>
#include <ShObjIdl.h>

#include <array>
#include <filesystem>
#include <fstream>
#include <memory>
#include <optional>
#include <string>

namespace eatrax::shortcuts {
namespace fs = std::filesystem;

struct LocalPath {
    fs::path path;
    DWORD attributes;
};

inline std::optional<LocalPath> OrdinaryLocalPath(const fs::path& input) {
    auto name = input.native();
    if (name.rfind(LR"(\\?\)", 0) == 0) name.erase(0, 4);
    // Refuse UNC, DOS devices, drive-relative paths, alternate streams and
    // mapped network drives *before* touching the target filesystem.
    if (name.size() < 3 ||
        !((name[0] >= L'A' && name[0] <= L'Z') || (name[0] >= L'a' && name[0] <= L'z')) ||
        name[1] != L':' || (name[2] != L'\\' && name[2] != L'/') ||
        name.find_first_of(L":*?\"<>|", 2) != std::wstring::npos) return {};
    const auto path = fs::path(name).lexically_normal();
    auto current = path.root_path();
    const auto drive = GetDriveTypeW(current.c_str());
    if (drive != DRIVE_FIXED && drive != DRIVE_REMOVABLE &&
        drive != DRIVE_RAMDISK && drive != DRIVE_CDROM) return {};
    DWORD attributes = FILE_ATTRIBUTE_DIRECTORY;
    for (const auto& component : path.relative_path()) {
        if (!(attributes & FILE_ATTRIBUTE_DIRECTORY)) return {};
        current /= component;
        attributes = GetFileAttributesW(current.c_str());
        // A nested reparse point could redirect a local spelling to a remote
        // target. Do not follow it in the .lnk path.
        if (attributes == INVALID_FILE_ATTRIBUTES ||
            (attributes & (FILE_ATTRIBUTE_REPARSE_POINT | FILE_ATTRIBUTE_DEVICE))) return {};
    }
    return LocalPath{path, attributes};
}

struct ComApartment {
    HRESULT status = CoInitializeEx(nullptr, COINIT_APARTMENTTHREADED | COINIT_DISABLE_OLE1DDE);
    ~ComApartment() { if (SUCCEEDED(status)) CoUninitialize(); }
};

struct ReleaseInterface {
    void operator()(IUnknown* value) const { value->Release(); }
};

inline std::optional<LocalPath> ReadTarget(const fs::path& shortcut) {
    const auto file = OrdinaryLocalPath(shortcut);
    if (!file || (file->attributes & FILE_ATTRIBUTE_DIRECTORY)) return {};

    // Validate the ordinary Shell Link header and refuse arguments before
    // handing the bounded local file to the system's read-only parser.
    std::ifstream input(file->path, std::ios::binary | std::ios::ate);
    if (!input || input.tellg() < 76 || input.tellg() > 1024 * 1024) return {};
    input.seekg(0);
    const std::array<unsigned char, 20> signature{{
        0x4c, 0, 0, 0, 0x01, 0x14, 0x02, 0x00, 0, 0, 0, 0,
        0xc0, 0, 0, 0, 0, 0, 0, 0x46,
    }};
    std::array<unsigned char, 20> header{};
    unsigned char flags = 0;
    if (!input.read(reinterpret_cast<char*>(header.data()), static_cast<std::streamsize>(header.size())) ||
        header != signature || !input.read(reinterpret_cast<char*>(&flags), 1) ||
        (flags & 0x20)) return {}; // HasArguments
    input.close();

    ComApartment apartment;
    // Some hosts already initialized this thread as MTA.
    if (FAILED(apartment.status) && apartment.status != RPC_E_CHANGED_MODE) return {};
    IShellLinkW* rawLink = nullptr;
    if (FAILED(CoCreateInstance(CLSID_ShellLink, nullptr, CLSCTX_INPROC_SERVER,
                                IID_PPV_ARGS(&rawLink)))) return {};
    const std::unique_ptr<IShellLinkW, ReleaseInterface> link(rawLink);
    IPersistFile* rawFile = nullptr;
    if (FAILED(link->QueryInterface(IID_PPV_ARGS(&rawFile)))) return {};
    const std::unique_ptr<IPersistFile, ReleaseInterface> persist(rawFile);
    if (FAILED(persist->Load(file->path.c_str(), STGM_READ))) return {};
    // Checking even the beginning is enough to reject every nonempty string.
    // Do not Resolve, look at the icon or namespace ID, or execute anything.
    wchar_t arguments[2]{};
    wchar_t target[MAX_PATH]{};
    if (link->GetArguments(arguments, ARRAYSIZE(arguments)) != S_OK || arguments[0] ||
        link->GetPath(target, ARRAYSIZE(target), nullptr, SLGP_RAWPATH) != S_OK || !target[0]) return {};
    return OrdinaryLocalPath(fs::path(target));
}

}  // namespace eatrax::shortcuts

#endif
