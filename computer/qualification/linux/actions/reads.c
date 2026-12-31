// Count only GetImage requests from new test clients on the private Xvfb.
// Do not subscribe to replies, events, application data or input.
#include <X11/Xlib.h>
#include <X11/Xproto.h>
#include <X11/extensions/record.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static int ready, done, reads;

static void count(XPointer closure, XRecordInterceptData *data) {
    (void)closure;
    if (data->category == XRecordStartOfData && !ready) {
        ready = 1;
    } else if (data->category == XRecordEndOfData && ready && !done) {
        done = 1;
    } else if (data->category == XRecordFromClient && ready && !done &&
               data->data_len == sz_xGetImageReq / 4 && data->data[0] == X_GetImage) {
        // The extended seat test prepares four independent observations.
        if (++reads > 4) exit(1);
    } else {
        exit(1);
    }
    XRecordFreeData(data);
}

int main(int argc, char **argv) {
    if (argc == 2 && !strcmp(argv[1], "--check")) return 0;
    if (argc != 2 || strcmp(argv[1], "--private-count") || !getuid() ||
        !getenv("DISPLAY") || strcmp(getenv("DISPLAY"), ":37") ||
        access("/helper", X_OK) || access("/actions-app", X_OK) || access("/fixture/buttons.py", R_OK))
        return 2;
    Display *control = XOpenDisplay(":37"), *stream = XOpenDisplay(":37");
    int major, minor;
    if (!control || !stream || !XRecordQueryVersion(control, &major, &minor)) return 1;
    XRecordClientSpec clients = XRecordFutureClients;
    XRecordRange *range = XRecordAllocRange();
    if (!range) return 1;
    range->core_requests.first = range->core_requests.last = X_GetImage;
    XRecordContext context = XRecordCreateContext(control, 0, &clients, 1, &range, 1);
    XFree(range);
    if (!context) return 1;
    XSync(control, False);
    if (!XRecordEnableContextAsync(stream, context, count, NULL) || !ready) return 1;
    puts("READY");
    fflush(stdout);
    char command[16];
    if (!fgets(command, sizeof(command), stdin) || strcmp(command, "finish\n")) return 2;
    if (!XRecordDisableContext(control, context)) return 1;
    XSync(control, False);
    XRecordProcessReplies(stream);
    if (!done) return 1;
    XRecordFreeContext(control, context);
    XCloseDisplay(stream);
    XCloseDisplay(control);
    printf("READS %d\n", reads);
    return 0;
}
