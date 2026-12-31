// Inspect only the registry of a new local test compositor. Do not bind
// enumerators, individual windows, outputs, capture sources or input.
#define _GNU_SOURCE
#include <signal.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>
#include <wayland-client.h>

static const char *const interfaces[] = {
    "ext_foreign_toplevel_list_v1",
    "ext_foreign_toplevel_image_capture_source_manager_v1",
    "ext_image_copy_capture_manager_v1",
};

#define COUNT (sizeof(interfaces) / sizeof(*interfaces))

struct sample {
    uint32_t version[COUNT];
    bool invalid;
};

static void announced(void *data, struct wl_registry *registry, uint32_t id,
                      const char *name, uint32_t version) {
    (void)registry;
    (void)id;
    struct sample *sample = data;
    for (size_t i = 0; i < COUNT; ++i) {
        if (strcmp(name, interfaces[i])) continue;
        if (!version || sample->version[i]) sample->invalid = true;
        sample->version[i] = version;
    }
}

static void removed(void *data, struct wl_registry *registry, uint32_t id) {
    (void)registry;
    (void)id;
    ((struct sample *)data)->invalid = true;
}

static void quiet(const char *message, va_list args) {
    (void)message;
    (void)args;
}

static int check(void) {
    struct sample sample = {0};
    announced(&sample, NULL, 1, "wl_output", 4);
    if (sample.invalid || sample.version[0] || sample.version[1] || sample.version[2]) return 1;
    for (size_t i = 0; i < COUNT; ++i) {
        announced(&sample, NULL, 2 + i, interfaces[i], 1 + i);
        if (sample.invalid || sample.version[i] != 1 + i) return 1;
    }
    announced(&sample, NULL, 5, interfaces[0], 1);
    if (!sample.invalid) return 1;
    sample = (struct sample){0};
    announced(&sample, NULL, 2, interfaces[1], 0);
    if (!sample.invalid) return 1;
    sample = (struct sample){0};
    removed(&sample, NULL, 3);
    return !sample.invalid;
}

int main(int argc, char **argv) {
    if (argc == 2 && !strcmp(argv[1], "--check")) return check();
    const char *session = getenv("XDG_SESSION_TYPE");
    const char *path = getenv("XDG_RUNTIME_DIR");
    const char *display = getenv("WAYLAND_DISPLAY");
    if (argc != 3 || strcmp(argv[1], "--isolated-registry") ||
        !session || strcmp(session, "wayland") || !path || strcmp(path, "/tmp/runtime") ||
        !display || (strcmp(display, "wayland-0") && strcmp(display, "wayland-1")) ||
        !getuid() || getuid() != geteuid() || getenv("DISPLAY") || getenv("WAYLAND_SOCKET") ||
        getenv("WAYLAND_DEBUG")) return 2;
    char *end;
    long expected = strtol(argv[2], &end, 10);
    char canonical[16];
    if (*end || expected <= 1 || expected > INT32_MAX ||
        snprintf(canonical, sizeof(canonical), "%ld", expected) <= 0 || strcmp(canonical, argv[2]))
        return 2;
    alarm(4);
    wl_log_set_handler_client(quiet);
    struct wl_display *client = wl_display_connect(NULL);
    if (!client) return 77;
    struct ucred peer;
    socklen_t length = sizeof(peer);
    if (getsockopt(wl_display_get_fd(client), SOL_SOCKET, SO_PEERCRED, &peer, &length) ||
        length != sizeof(peer) || peer.pid != expected || peer.uid != getuid()) {
        wl_display_disconnect(client);
        return 77;
    }
    struct sample sample = {0};
    const struct wl_registry_listener listener = {announced, removed};
    struct wl_registry *registry = wl_display_get_registry(client);
    bool valid = registry && !wl_registry_add_listener(registry, &listener, &sample) &&
                 wl_display_roundtrip(client) >= 0 && !sample.invalid;
    if (registry) wl_registry_destroy(registry);
    wl_display_disconnect(client);
    if (!valid) return 77;
    printf("registry list=%u window_source=%u copy=%u bound=0\n",
           sample.version[0], sample.version[1], sample.version[2]);
    return 0;
}
