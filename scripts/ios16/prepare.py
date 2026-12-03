#!/usr/bin/env python3
"""CI 里把仓库临时改成 iOS 16 自用版（不含 JVM/Python/Node 运行时）。

只在 CI 里跑，不改 upstream 的原文件语义；每次运行都从干净的 checkout 开始。
幂等且会自检：找不到预期文本就直接失败，避免静默改错。
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
PROJ = ROOT / "project.yml"
PKG = ROOT / "Package.swift"


def must_replace(text: str, old: str, new: str, what: str) -> str:
    if old not in text:
        sys.exit(f"[prepare] 找不到预期文本（{what}）：{old!r}")
    return text.replace(old, new, 1)


def drop_postbuild_blocks(text: str) -> str:
    """删掉所有 target 的 postBuildScripts 段（Java/Python/Node 三段嵌入脚本）。"""
    removed = 0
    while True:
        lines = text.splitlines(keepends=True)
        start = next((i for i, l in enumerate(lines) if l.rstrip("\n") == "    postBuildScripts:"), None)
        if start is None:
            break
        end = next((j for j in range(start + 1, len(lines)) if lines[j].startswith("    settings:")), None)
        if end is None:
            sys.exit("[prepare] postBuildScripts 段没有以 settings 结束")
        del lines[start:end]
        text = "".join(lines)
        removed += 1
    if removed == 0:
        sys.exit("[prepare] 一个 postBuildScripts 段都没找到")
    print(f"[prepare] 删除了 {removed} 段 postBuildScripts")
    return text


def main() -> None:
    # ---------- project.yml ----------
    t = PROJ.read_text()

    t = must_replace(t, "    iOS: '17.0'", "    iOS: '16.0'", "deploymentTarget iOS")

    # 1) 内嵌 JVM / Python 的源码换成返回 NULL 的 C 桩
    for line in (
        "      - path: Runtime/AppleRuntime/Native/AppleRuntime.m\n",
        "      - path: Runtime/AppleRuntime/Native/ApplePython.c\n",
    ):
        if line not in t:
            sys.exit(f"[prepare] 找不到源码行：{line!r}")
        t = t.replace(line, "", 1)

    ios_marker = "    platform: iOS\n    sources:\n"
    if ios_marker not in t:
        sys.exit("[prepare] 找不到 TVBox-iOS 的 sources 段")
    t = t.replace(ios_marker, ios_marker + "      - path: Runtime/AppleRuntime/Stub/AppleRuntimeStub.c\n", 1)

    # 2) widget 扩展这轮不建（少一个 appex，安装少一层签名）
    widget_dep = "      - target: YingxiaWidgets-iOS\n"
    if widget_dep not in t:
        sys.exit("[prepare] 找不到 YingxiaWidgets-iOS 依赖行")
    t = t.replace(widget_dep, "", 1)

    # 3) 删掉三个运行时嵌入脚本
    t = drop_postbuild_blocks(t)

    # 4) 去掉指向 libTVAppleRuntime.a 的搜索路径与链接参数
    lines = t.splitlines(keepends=True)
    kept = [l for l in lines if "HEADER_SEARCH_PATHS:" not in l and "OTHER_LDFLAGS:" not in l]
    if len(kept) == len(lines):
        sys.exit("[prepare] 没有移除 HEADER_SEARCH_PATHS / OTHER_LDFLAGS")
    t = "".join(kept)

    if "libTVAppleRuntime" in t:
        sys.exit("[prepare] project.yml 里仍有 libTVAppleRuntime 引用")

    PROJ.write_text(t)
    print("[prepare] project.yml 已改写")

    # ---------- Package.swift ----------
    p = PKG.read_text()
    p = must_replace(p, ".iOS(.v17)", ".iOS(.v16)", "Package platforms iOS")
    p = must_replace(p, ".tvOS(.v17)", ".tvOS(.v16)", "Package platforms tvOS")
    PKG.write_text(p)
    print("[prepare] Package.swift 已改写")

    # ---------- 自检 ----------
    errors = []
    if "iOS: '16.0'" not in PROJ.read_text():
        errors.append("project.yml 里 iOS deployment 不是 16.0")
    if "AppleRuntimeStub.c" not in PROJ.read_text():
        errors.append("project.yml 里没有加入桩文件")
    if ".iOS(.v16)" not in PKG.read_text():
        errors.append("Package.swift 没有改成 v16")
    if errors:
        sys.exit("[prepare] 自检失败：" + "；".join(errors))
    print("[prepare] 完成")


if __name__ == "__main__":
    main()
