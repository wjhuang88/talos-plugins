// Only for the nested Sway created inside verify.sh. No window, surface,
// input binding or screen access. The launcher supplies a private socket.
#define _GNU_SOURCE
#include "ext-session-lock.h"
#include <limits.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

static struct ext_session_lock_manager_v1 *manager;
static bool locked;

static void bind_manager(void *data, struct wl_registry *registry, uint32_t id,
                         const char *name, uint32_t version) {
    (void)data;
    if (strcmp(name, ext_session_lock_manager_v1_interface.name)) return;
    if (!version || manager) exit(1);
    manager = wl_registry_bind(registry, id, &ext_session_lock_manager_v1_interface, 1);
}

static void lost(void *data, struct wl_registry *registry, uint32_t id) {
    (void)data; (void)registry; (void)id;
    exit(1);
}

static void acknowledge(void *data, struct ext_session_lock_v1 *lock) {
    (void)data; (void)lock;
    if (locked) exit(1);
    locked = true;
}

static void denied(void *data, struct ext_session_lock_v1 *lock) {
    (void)data; (void)lock;
    exit(1);
}

int main(int argc, char **argv) {
    // No display lookup. Accept only a connected descriptor whose peer
    // is the exact private /sway executable in this PID namespace.
    bool fence = argc == 2 && !strcmp(argv[1], "--fence");
    if (argc != 2 || (!fence && strcmp(argv[1], "--isolated")) || strcmp(argv[0], "/scene-check") ||
        !getuid() || geteuid() != getuid() || !getenv("FIXTURE_SERVER") ||
        !getenv("WAYLAND_SOCKET")) return 77;
    char *end;
    long fd = strtol(getenv("WAYLAND_SOCKET"), &end, 10);
    if (*end || fd < 3 || fd > INT_MAX) return 77;
    struct ucred peer;
    socklen_t len = sizeof(peer);
    char proc[64], pid[32], exe[PATH_MAX];
    if (getsockopt((int)fd, SOL_SOCKET, SO_PEERCRED, &peer, &len) || len != sizeof(peer) ||
        peer.pid <= 1 || peer.uid != getuid() || snprintf(pid, sizeof pid, "%d", peer.pid) < 1 ||
        strcmp(pid, getenv("FIXTURE_SERVER")) || snprintf(proc, sizeof proc, "/proc/%s/exe", pid) < 1 ||
        readlink(proc, exe, sizeof exe) != 5 || memcmp(exe, "/sway", 5)) return 77;
    alarm(6);
    struct wl_display *display = wl_display_connect_to_fd((int)fd);
    if (!display) return 1;
    const struct wl_registry_listener globals = {bind_manager, lost};
    struct wl_registry *registry = wl_display_get_registry(display);
    if (!registry || wl_registry_add_listener(registry, &globals, NULL) ||
        wl_display_roundtrip(display) < 0 || !manager) return 1;
    if (fence) {
        // A unique, content-free end marker on the same trace as capture().
        ext_session_lock_manager_v1_destroy(manager);
    } else {
        const struct ext_session_lock_v1_listener listener = {acknowledge, denied};
        struct ext_session_lock_v1 *lock = ext_session_lock_manager_v1_lock(manager);
        if (!lock || ext_session_lock_v1_add_listener(lock, &listener, NULL) ||
            wl_display_roundtrip(display) < 0 || !locked) return 1;
        puts("LOCKED");
        fflush(stdout);
        // The only command is to release our own test lock. The entire
        // disposable compositor exits with the sandbox on any failure.
        char go;
        if (read(STDIN_FILENO, &go, 1) != 1 || go != '1') return 1;
        ext_session_lock_v1_unlock_and_destroy(lock);
        wl_proxy_destroy((struct wl_proxy *)manager);
    }
    if (wl_display_roundtrip(display) < 0) return 1;
    wl_registry_destroy(registry);
    wl_display_disconnect(display);
    return 0;
}
