// A second X client on the private test server. Change window state only.
// No screenshots, pointer grabs, key or pointer synthesis.
#include <X11/Xlib.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static Display *server;
static Window root, target, cover;

static int focused(Window expected) {
    Window window;
    int revert;
    XGetInputFocus(server, &window, &revert);
    return window == expected;
}

static int at_button(Window expected) {
    int x, y;
    Window child;
    return XTranslateCoordinates(server, root, root, 200, 56, &x, &y, &child) &&
           child == expected;
}

static int shape(int x, int width) {
    XWindowAttributes actual;
    return XGetWindowAttributes(server, target, &actual) && actual.map_state == IsViewable &&
           actual.x == x && actual.y == 0 && actual.width == width && actual.height == 224;
}

int main(int argc, char **argv) {
    if (argc == 2 && !strcmp(argv[1], "--check")) return 0;
    if (argc != 3 || !getuid() || !getenv("DISPLAY") || strcmp(getenv("DISPLAY"), ":37") ||
        access("/helper", X_OK) || access("/actions-app", X_OK) || access("/fixture/buttons.py", R_OK))
        return 2;
    char *end = NULL;
    target = strtoul(argv[1], &end, 10);
    if (*end || target <= 1) return 2;
    server = XOpenDisplay(":37");
    if (!server) return 1;
    root = DefaultRootWindow(server);
    if (!focused(target) || !at_button(target) || !shape(0, 400)) return 1;
    const char *op = argv[2];
    if (!strcmp(op, "move") || !strcmp(op, "move-back")) {
        XMoveWindow(server, target, 16, 0);
        if (!shape(16, 400)) return 1;
        if (!strcmp(op, "move-back")) {
            XMoveWindow(server, target, 0, 0);
            if (!shape(0, 400)) return 1;
        }
    } else if (!strcmp(op, "resize")) {
        XResizeWindow(server, target, 432, 224);
        if (!shape(0, 432)) return 1;
    } else {
        cover = XCreateSimpleWindow(server, root, 120, 20, 160, 60, 0, 0, 0xff0000);
        XSelectInput(server, cover, KeyPressMask | KeyReleaseMask | ButtonPressMask | ButtonReleaseMask);
        XMapRaised(server, cover);
        if (!at_button(cover) || !focused(target)) return 1;
        if (!strcmp(op, "focus-back")) {
            XSetInputFocus(server, cover, RevertToNone, CurrentTime);
            if (!focused(cover)) return 1;
            XSetInputFocus(server, target, RevertToNone, CurrentTime);
        }
        if (!strcmp(op, "cover-back") || !strcmp(op, "focus-back")) {
            XUnmapWindow(server, cover);
            if (!at_button(target)) return 1;
        } else if (strcmp(op, "cover")) {
            return 2;
        }
    }
    if (!focused(target)) return 1;
    puts("CHANGED");
    fflush(stdout);
    char request[16];
    if (!fgets(request, sizeof(request), stdin) || strcmp(request, "finish\n")) return 2;
    XSync(server, False);
    if (XPending(server)) return 1;
    XCloseDisplay(server);
    puts("GUARD 0");
    return 0;
}
