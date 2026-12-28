"""Plan a release from published versions and validate its downloadable assets."""

import argparse
import json
import os
import re
from pathlib import Path
from zipfile import ZipFile

PLATFORMS = ("macos", "windows", "linux")
ZIPS = [f"latex-theme-{platform}.zip" for platform in PLATFORMS]
SINGLE = ["typora-latex.typora-extension"]
SPLIT = ["latex.typora-theme", "latex-toolkit.typora-extension"]
CHANNELS = {
    "typora-1": re.compile(r"v0\.3\.(0|[1-9][0-9]*)"),
    "typora-2-beta": re.compile(r"v1\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)-beta\.([1-9][0-9]*)"),
    "typora-2-stable": re.compile(r"v1\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"),
}


def latest(releases, channel):
    versions = {}
    for release in releases:
        if release["draft"] or release["prerelease"] != (channel == "typora-2-beta"):
            continue
        match = CHANNELS[channel].fullmatch(release["tag_name"])
        if match:
            versions[tuple(map(int, match.groups()))] = release
    version = max(versions, default=None)
    return version, versions.get(version)


def plan(releases, channel, requested=""):
    old, legacy = latest(releases, "typora-1")
    stable, current = latest(releases, "typora-2-stable")
    beta, preview = latest(releases, "typora-2-beta")
    if not legacy:
        raise ValueError("No stable Typora 1 release found")
    is_beta = channel == "typora-2-beta"
    if channel == "typora-1":
        tag = f"v0.3.{old[0] + 1}"
        previous = legacy
    else:
        minor, patch = (stable[0], stable[1] + 1) if stable else (0, 0)
        pending = beta and (not stable or beta[:2] > stable)
        if pending:
            minor, patch = beta[:2]
        tag = f"v1.{minor}.{patch}"
        if is_beta:
            tag += f"-beta.{beta[2] + 1 if pending else 1}"
        previous = preview if is_beta and pending else current

    tag = requested or tag
    match = CHANNELS[channel].fullmatch(tag)
    if not match:
        raise ValueError(f"Invalid tag for {channel}: {tag!r}")
    version = tuple(map(int, match.groups()))
    if channel == "typora-1":
        if version <= old:
            raise ValueError("Typora 1 version must increase")
    elif (stable and version[:2] <= stable) or (beta and version[:2] < beta[:2]):
        raise ValueError("Typora 2 version precedes an existing release")
    elif is_beta and beta and version <= beta:
        raise ValueError("Beta version must increase")
    if any(r["tag_name"] == tag for r in releases):
        raise ValueError("Release or draft already exists")
    return dict(tag=tag, previous=previous["tag_name"] if previous else "",
                prerelease=is_beta, latest=not is_beta and (channel == "typora-2-stable" or not stable))


def downloads(release, packages):
    assets = {a["name"]: a["browser_download_url"] for a in release["assets"]
              if a["state"] == "uploaded"}
    missing = set(packages) - assets.keys()
    if missing:
        raise ValueError(f"Missing downloads for {release['tag_name']}: {sorted(missing)}")
    return " · ".join(f"[{name}]({assets[name]})" for name in packages)


def notes(repo, releases, tag, packages):
    url = f"https://github.com/{repo}"
    links = " · ".join(f"[{name}]({url}/releases/download/{tag}/{name})" for name in packages)
    if packages == ZIPS:
        text = f"## Typora 1\n\n按操作系统下载并解压，按包内 README 安装。\n\n{links}"
        _, other = latest(releases, "typora-2-stable")
        if other:
            text += f"\n\n[Typora 2 稳定版 {other['tag_name']}]({other['html_url']})"
    else:
        _, other = latest(releases, "typora-1")
        instruction = ("安装 LaTeX 主题，可另装 Toolkit 启用编号大纲。" if packages == SPLIT
                       else "从本地文件安装并启用扩展，在「设置 → 视图」选择 LaTeX。")
        text = (f"## Typora 2\n\n{instruction}\n\n{links}\n\n"
                f"[模板与示例]({url}/tree/{tag}/resources)\n\n"
                f"## Typora 1 · {other['tag_name']}\n\n{downloads(other, ZIPS)}")
    return text + "\n"


def packages_for(source, channel):
    if channel == "typora-1":
        return ZIPS
    return SPLIT if (source / "scripts/build.py").is_file() else SINGLE


def check_assets(folder, packages, version):
    for name in packages:
        with ZipFile(folder / name) as archive:
            if archive.testzip():
                raise ValueError(f"Corrupt archive: {name}")
            if name in ZIPS:
                for path in ("target/latex.css", "target/latex-dark.css", "README.md"):
                    if not archive.getinfo(path).file_size:
                        raise ValueError(f"Empty file: {path}")
            elif json.loads(archive.read("typora-extension.json"))["version"] != version:
                raise ValueError(f"Wrong version in {name}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("channel", choices=CHANNELS)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    source = Path("source")
    packages = packages_for(source, args.channel)
    if args.check:
        check_assets(Path("assets"), packages, args.tag.removeprefix("v"))
        return
    releases = [r for page in json.loads(Path("releases.json").read_text()) for r in page]
    result = plan(releases, args.channel, args.tag.strip())
    version = result["tag"][1:]
    if packages != ZIPS:
        # Stamp only the disposable checkout. Both packages share the release version.
        for folder in (["theme", "toolkit"] if packages == SPLIT else ["src"]):
            path = source / folder / "typora-extension.json"
            manifest = json.loads(path.read_text())
            manifest["version"] = version
            path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    Path("notes.md").write_text(notes(os.environ["GITHUB_REPOSITORY"], releases, result["tag"], packages))
    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        for key, value in result.items():
            print(f"{key}={str(value).lower()}", file=output)


if __name__ == "__main__":
    main()
