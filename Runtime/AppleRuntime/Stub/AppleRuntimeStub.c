#include <stdlib.h>
#include <stddef.h>

// iOS 16 自用版：不打包 JVM / Python 运行时。
// Swift 侧只有两个 @_silgen_name 桥接点（EmbeddedJarHost.swift 的 TVAppleRuntimeRequest、
// EmbeddedPythonHost.swift 的 TVPythonRequest），这里给它们返回 NULL，避免链接报 undefined symbol。
// EmbeddedJarHost.available 检查 Bundle 内 JavaHost/host.jar，找不到就判为不可用，
// JAR 源在 Catalog.swift 里被 guard 掉，不会走到这两个函数。
char *TVAppleRuntimeRequest(const char *resources, const char *request) {
    (void)resources;
    (void)request;
    return NULL;
}

char *TVPythonRequest(const char *resources, const char *request) {
    (void)resources;
    (void)request;
    return NULL;
}
