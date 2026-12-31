// Private Sway test process. No output or input device, fallback or image export.
#define _GNU_SOURCE
#include "ext-foreign-toplevel-list.h"
#include "ext-image-capture-source.h"
#include "ext-image-copy-capture.h"
#include <fcntl.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <unistd.h>

enum { W = 400, H = 224, LENGTH = W * H * 4 };

typedef struct ext_foreign_toplevel_handle_v1 Handle;
typedef struct ext_image_copy_capture_session_v1 Session;
typedef struct ext_image_copy_capture_frame_v1 Frame;

// Exactly two new, controlled clients on this display. Invalidate the
// whole selection on any later property, topology or capability change.
struct window {
    Handle *handle;
    char id[33];
    bool done;
};
static struct window windows[2];
static unsigned count;
static struct wl_display *display;
static struct wl_shm *shm;
static struct ext_foreign_toplevel_list_v1 *list;
static struct ext_foreign_toplevel_image_capture_source_manager_v1 *sources;
static struct ext_image_copy_capture_manager_v1 *copies;
static bool sized, configured, transformed, timed, damaged, ready;
static uint32_t format = UINT32_MAX;
static unsigned captures, reads;
static bool stopping, finished_list;

// On any failure the one-shot client exits. Closing all of its FDs and
// mappings also abandons any unconsumed buffer or unflushed request.
_Noreturn static void stop(const char *stage) {
    printf("STOP %s %u %u\n", stage, captures, reads);
    exit(1);
}

static bool valid(const char *id) {
    size_t size = strnlen(id, 33);
    for (size_t i = 0; i < size; ++i)
        if (id[i] < 33 || id[i] > 126) return false;
    return size && size <= 32;
}

static void closed(void *p, Handle *h) {
    (void)p;
    (void)h;
    stop("closed");
}

static void done(void *p, Handle *h) {
    struct window *w = p;
    if (w->handle != h || w->done || !*w->id) stop("update");
    w->done = true;
}

static void metadata(void *p, Handle *h, const char *value) {
    (void)value;
    struct window *w = p;
    if (w->handle != h || w->done) stop("update");
}

static void identifier(void *p, Handle *h, const char *id) {
    struct window *w = p;
    if (w->handle != h || w->done || *w->id || !valid(id)) stop("identity");
    memcpy(w->id, id, strlen(id) + 1);
}

static void window(void *p, struct ext_foreign_toplevel_list_v1 *l, Handle *h) {
    (void)p;
    static const struct ext_foreign_toplevel_handle_v1_listener listener =
        {closed, done, metadata, metadata, identifier};
    if (l != list || count >= 2 || !h) stop("windows");
    struct window *w = &windows[count++];
    w->handle = h;
    if (ext_foreign_toplevel_handle_v1_add_listener(h, &listener, w)) stop("listener");
}

static void finished(void *p, struct ext_foreign_toplevel_list_v1 *l) {
    (void)p;
    if (l != list || !stopping || finished_list) stop("finished");
    finished_list = true;
}

static void global(void *p, struct wl_registry *reg, uint32_t id, const char *name, uint32_t version) {
    (void)p;
    static const struct ext_foreign_toplevel_list_v1_listener listener = {window, finished};
#define BIND(field, type) \
    if (!strcmp(name, type##_interface.name)) { \
        if (field || !version) stop("registry"); \
        field = wl_registry_bind(reg, id, &type##_interface, 1); \
        if (!field) stop("bind"); \
    }
    BIND(shm, wl_shm)
    BIND(copies, ext_image_copy_capture_manager_v1)
    BIND(sources, ext_foreign_toplevel_image_capture_source_manager_v1)
    BIND(list, ext_foreign_toplevel_list_v1)
#undef BIND
    if (!strcmp(name, ext_foreign_toplevel_list_v1_interface.name) &&
        ext_foreign_toplevel_list_v1_add_listener(list, &listener, NULL)) stop("listener");
}

static void removed(void *p, struct wl_registry *reg, uint32_t id) {
    (void)p;
    (void)reg;
    (void)id;
    stop("removed");
}

static void size(void *p, Session *s, uint32_t w, uint32_t h) {
    (void)p;
    (void)s;
    if (sized || configured || w != W || h != H) stop("geometry");
    sized = true;
}

static void shm_format(void *p, Session *s, uint32_t fmt) {
    (void)p;
    (void)s;
    if (configured) stop("format");
    if (fmt == WL_SHM_FORMAT_XRGB8888 || fmt == WL_SHM_FORMAT_ARGB8888) format = fmt;
}

static void device(void *p, Session *s, struct wl_array *a) {
    (void)p;
    (void)s;
    (void)a;
    if (configured) stop("device");
}

static void modifier(void *p, Session *s, uint32_t f, struct wl_array *a) {
    (void)f;
    device(p, s, a);
}

static void constraints(void *p, Session *s) {
    (void)p;
    (void)s;
    if (configured || !sized || format == UINT32_MAX) stop("constraints");
    configured = true;
}

static void stopped(void *p, Session *s) {
    (void)p;
    (void)s;
    stop("stopped");
}

static void transform(void *p, Frame *f, uint32_t value) {
    (void)p;
    (void)f;
    if (captures != 1 || transformed || value != WL_OUTPUT_TRANSFORM_NORMAL) stop("transform");
    transformed = true;
}

static void damage(void *p, Frame *f, int32_t x, int32_t y, int32_t w, int32_t h) {
    (void)p;
    (void)f;
    // Require one full damage event for the first (and only) Sway frame.
    if (captures != 1 || damaged || x || y || w != W || h != H) stop("damage");
    damaged = true;
}

static void presented(void *p, Frame *f, uint32_t hi, uint32_t lo, uint32_t ns) {
    (void)p;
    (void)f;
    (void)hi;
    (void)lo;
    if (captures != 1 || timed || ns >= 1000000000) stop("time");
    timed = true;
}

static void complete(void *p, Frame *f) {
    (void)p;
    if (captures != 1 || !transformed || !timed || !damaged || ready) stop("frame");
    ready = true;
    ext_image_copy_capture_frame_v1_destroy(f);
}

static void failure(void *p, Frame *f, uint32_t reason) {
    (void)p;
    (void)reason;
    if (captures != 1 || ready) stop("frame");
    ext_image_copy_capture_frame_v1_destroy(f);
    stop("failed");
}

static bool matches(const uint32_t *rgba, uint32_t fmt) {
    for (int y = 8; y < H - 8; y++) {
        if (y >= H/2 - 8 && y < H/2 + 8) continue;
        uint32_t expected = y < H/2 ? 0x0000ff : 0x00ff00;
        for (int x = 8; x < 80; x++) {
            uint32_t v = rgba[y * W + x];
            if ((v & 0xffffff) != expected || (fmt == WL_SHM_FORMAT_ARGB8888 && v >> 24 != 255))
                return false;
        }
    }
    return true;
}

static void sync_peer(void) {
    if (wl_display_roundtrip(display) < 0) stop("disconnect");
}

static void gate(const char *step) {
    // Finish pending protocol work before asking for the last binding
    // check. No intervening compositor round trip after the permit.
    sync_peer();
    puts(step);
    if (getchar() != '+') stop("withheld");
}

static Handle *selected(const char *target, const char *guard) {
    if (count != 2 || !windows[0].done || !windows[1].done ||
        !valid(target) || !valid(guard) || !strcmp(target, guard)) return NULL;
    for (unsigned i = 0; i < 2; ++i)
        if (!strcmp(windows[i].id, target) && !strcmp(windows[1-i].id, guard))
            return windows[i].handle;
    return NULL;
}

static void sample(Handle *target) {
    static const struct ext_image_copy_capture_session_v1_listener session_events =
        {size, shm_format, device, modifier, constraints, stopped};
    static const struct ext_image_copy_capture_frame_v1_listener frame_events =
        {transform, damage, presented, complete, failure};
    gate("SOURCE");
    struct ext_image_capture_source_v1 *source =
        ext_foreign_toplevel_image_capture_source_manager_v1_create_source(sources, target);
    if (!source) stop("source");
    Session *session = ext_image_copy_capture_manager_v1_create_session(copies, source, 0);
    if (!session || ext_image_copy_capture_session_v1_add_listener(session, &session_events, NULL))
        stop("session");
    while (!configured) if (wl_display_dispatch(display) < 0) stop("configure");
    int fd = memfd_create("test", MFD_CLOEXEC | MFD_ALLOW_SEALING);
    if (fd < 0 || ftruncate(fd, LENGTH) || fcntl(fd, F_ADD_SEALS,
        F_SEAL_SHRINK | F_SEAL_GROW | F_SEAL_SEAL)) stop("memfd");
    void *mem = mmap(NULL, LENGTH, PROT_READ, MAP_SHARED, fd, 0);
    if (mem == MAP_FAILED || madvise(mem, LENGTH, MADV_DONTDUMP) || mlock(mem, LENGTH)) stop("memory");
    struct wl_shm_pool *pool = wl_shm_create_pool(shm, fd, LENGTH);
    close(fd);
    if (!pool) stop("pool");
    struct wl_buffer *buffer = wl_shm_pool_create_buffer(pool, 0, W, H, W*4, format);
    wl_shm_pool_destroy(pool);
    Frame *frame = ext_image_copy_capture_session_v1_create_frame(session);
    if (!buffer || !frame || ext_image_copy_capture_frame_v1_add_listener(frame, &frame_events, NULL))
        stop("frame");
    ext_image_copy_capture_frame_v1_attach_buffer(frame, buffer);
    ext_image_copy_capture_frame_v1_damage_buffer(frame, 0, 0, W, H);
    gate("CAPTURE");
    ++captures;
    ext_image_copy_capture_frame_v1_capture(frame);
    while (!ready) if (wl_display_dispatch(display) < 0) stop("receive");
    gate("READ");
    ++reads;
    bool ok = matches(mem, format);
    munmap(mem, LENGTH);
    wl_buffer_destroy(buffer);
    ext_image_copy_capture_session_v1_destroy(session);
    ext_image_capture_source_v1_destroy(source);
    if (!ok) stop("markers");
}

static void quiet(const char *message, va_list args) {
    (void)message;
    (void)args;
}

static int check(void) {
    if (!valid("id") || valid("") || valid(" ") || valid("123456789012345678901234567890123"))
        return 1;
    // Fake objects for pointer comparison only. No Wayland calls in --check.
    count = 2;
    const char *ids[] = {"left", "right"};
    for (unsigned i = 0; i < count; ++i) {
        windows[i].handle = (Handle *)(void *)&windows[i];
        identifier(&windows[i], windows[i].handle, ids[i]);
        if (selected("left", "right")) return 1;
        done(&windows[i], windows[i].handle);
    }
    if (selected("left", "right") != windows[0].handle ||
        selected("right", "left") != windows[1].handle ||
        selected("left", "left") || selected("right", "missing")) return 1;
    static uint32_t pixels[W*H];
    for (size_t i = 0; i < W*H; i++) pixels[i] = i < W*H/2 ? 0xff0000ff : 0xff00ff00;
    if (!matches(pixels, WL_SHM_FORMAT_ARGB8888)) return 1;
    pixels[8*W+8] = 0x000000ff;
    if (matches(pixels, WL_SHM_FORMAT_ARGB8888) || !matches(pixels, WL_SHM_FORMAT_XRGB8888))
        return 1;
    pixels[8*W+8] = 0xff00ff00;
    return matches(pixels, WL_SHM_FORMAT_ARGB8888);
}

int main(int argc, char **argv) {
    if (argc == 2 && !strcmp(argv[1], "--check")) return check();
    const char *approval = getenv("TALOS_SWAY_BUTTON_TEST");
    if (argc != 3 || strcmp(argv[0], "/source") || strcmp(argv[1], "--isolated-buttons") ||
        !approval || strcmp(approval, "local-only") || getenv("WAYLAND_DISPLAY") ||
        !getuid() || getuid() != geteuid() || getenv("WAYLAND_DEBUG") || getenv("WAYLAND_SOCKET")
        || getenv("DISPLAY") || access("/sway", X_OK) || access("/actions-app", X_OK)) return 2;
    char *end;
    long pid = strtol(argv[2], &end, 10);
    char canonical[16];
    if (*end || pid < 2 || pid > INT32_MAX ||
        snprintf(canonical, sizeof canonical, "%ld", pid) <= 0 || strcmp(canonical, argv[2]))
        return 2;
    alarm(10);
    setvbuf(stdin, NULL, _IONBF, 0);
    setvbuf(stdout, NULL, _IONBF, 0);
    char target[34], guard[34];
    if (!fgets(target, sizeof target, stdin) || !fgets(guard, sizeof guard, stdin)
        || !strchr(target,'\n') || !strchr(guard,'\n')) return 2;
    *strchr(target, '\n') = *strchr(guard, '\n') = 0;
    wl_log_set_handler_client(quiet);
    // The only endpoint is the socket of the new Sway in our private tmpfs.
    // Do not send even a registry request until SO_PEERCRED matches.
    display = wl_display_connect("/tmp/runtime/wayland-1");
    if (!display) stop("connect");
    struct ucred peer;
    socklen_t length = sizeof peer;
    if (getsockopt(wl_display_get_fd(display), SOL_SOCKET, SO_PEERCRED, &peer, &length) ||
        length != sizeof peer || peer.uid != getuid() || peer.pid != pid) stop("peer");
    struct wl_registry *reg = wl_display_get_registry(display);
    const struct wl_registry_listener listener = {global, removed};
    if (!reg || wl_registry_add_listener(reg, &listener, NULL)) stop("registry");
    sync_peer();
    if (!list || !sources || !copies || !shm) stop("missing");
    sync_peer();
    Handle *chosen = selected(target, guard);
    if (!chosen) stop("unmatched");
    sample(chosen);
    stopping = true;
    ext_foreign_toplevel_list_v1_stop(list);
    while (!finished_list) if (wl_display_dispatch(display) < 0) stop("shutdown");
    for (unsigned i = 0; i < count; i++) ext_foreign_toplevel_handle_v1_destroy(windows[i].handle);
    ext_foreign_toplevel_list_v1_destroy(list);
    ext_foreign_toplevel_image_capture_source_manager_v1_destroy(sources);
    ext_image_copy_capture_manager_v1_destroy(copies);
    wl_shm_destroy(shm);
    wl_registry_destroy(reg);
    wl_display_flush(display);
    wl_display_disconnect(display);
    printf("MATCH %u %u\n", captures, reads);
    return 0;
}
