// Synthetic GTK application. Observe widget effects independently of the
// AT-SPI client. No access to another program, screen or input device.
#include "talos-keys.h"
#ifdef GDK_WINDOWING_WAYLAND
#include <gdk/wayland/gdkwayland.h>
#endif
#include <glib-unix.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static GtkWindow *window;
static GtkWidget *editor, *neighbor;
static GtkTextBuffer *buffer;
static GtkAdjustment *adjustment;
static guint clicks, guards, inserts, wheels, downs, ups, held;
static gboolean ready, ignore_key, divert, pictures, sample, wayland;

// Independent of the helper's view of Sway. Bind our one GTK toplevel
// and retain its native surface identity without exporting a handle.
static gboolean native_target(void) {
    if (!wayland)
        return TRUE;
#ifdef GDK_WINDOWING_WAYLAND
    static GdkSurface *original;
    static struct wl_surface *native;
    GdkSurface *surface = gtk_native_get_surface(GTK_NATIVE(window));
    if (!surface || !GDK_IS_WAYLAND_SURFACE(surface) || !GDK_IS_TOPLEVEL(surface) ||
        !gdk_surface_get_mapped(surface) || gtk_native_get_for_surface(surface) != GTK_NATIVE(window) ||
        g_list_model_get_n_items(gtk_window_get_toplevels()) != 1)
        return FALSE;
    if (!ready && !original) {
        original = surface;
        native = gdk_wayland_surface_get_wl_surface(surface);
        g_object_add_weak_pointer(G_OBJECT(surface), (gpointer *)&original);
    }
    return original == surface && native && native == gdk_wayland_surface_get_wl_surface(surface);
#else
    return FALSE;
#endif
}

static void count(GtkWidget *widget, gpointer data) {
    (void)widget;
    if (!native_target())
        ++guards;
    ++*(guint *)data;
    if (data == &clicks)
        printf("CLICK %u\n", clicks);
}

static void inserted(GtkTextBuffer *b, GtkTextIter *where, char *text, int n, gpointer data) {
    (void)b; (void)where; (void)text; (void)n; (void)data;
    if (!native_target())
        ++guards;
    ++inserts;
}

static gboolean pressed(GtkEventControllerKey *controller, guint key, guint code,
                        GdkModifierType mods, gpointer data) {
    (void)data;
    if (!native_target() || gtk_event_controller_get_widget(GTK_EVENT_CONTROLLER(controller)) != editor ||
        !gtk_widget_has_focus(editor) || held || code || mods)
        ++guards;
    held = key;
    printf("DOWN %s %u\n", gdk_keyval_name(key), ++downs);
    if (divert)
        gtk_widget_grab_focus(neighbor);
    return !ignore_key;
}

static void released(GtkEventControllerKey *controller, guint key, guint code,
                     GdkModifierType mods, gpointer data) {
    (void)data;
    if (!native_target() || gtk_event_controller_get_widget(GTK_EVENT_CONTROLLER(controller)) != editor ||
        key != held || code || mods)
        ++guards;
    held = 0;
    printf("UP %s %u\n", gdk_keyval_name(key), ++ups);
}

static gboolean announce(gpointer unused) {
    (void)unused;
    if (!gtk_window_is_active(window) || !gtk_widget_has_focus(editor) ||
        gtk_widget_get_width(GTK_WIDGET(window)) != 400 ||
        gtk_widget_get_height(GTK_WIDGET(window)) != 224)
        return G_SOURCE_CONTINUE;
    if (!native_target())
        exit(1);
    printf("READY %ld 400 224 %d\n", (long)getpid(), gtk_widget_get_scale_factor(editor));
    ready = TRUE;
    return G_SOURCE_REMOVE;
}

static void cursor(int start, int finish) {
    GtkTextIter a, b;
    gtk_text_buffer_get_iter_at_offset(buffer, &a, start);
    gtk_text_buffer_get_iter_at_offset(buffer, &b, finish);
    gtk_text_buffer_select_range(buffer, &a, &b);
}

static gboolean command(gint fd, GIOCondition events, gpointer unused) {
    (void)unused;
    char cmd[32];
    if (!ready || fd != STDIN_FILENO || !(events & G_IO_IN) || !fgets(cmd, sizeof cmd, stdin) ||
        !native_target())
        exit(2);
    cmd[strcspn(cmd, "\n")] = 0;
    if (g_str_has_prefix(cmd, "check-")) {
        static const char *const steps[] = {"check-scroll", "check-click", "check-press_key", "check-type_text"};
        static guint stage;
        if (!sample || stage >= G_N_ELEMENTS(steps) || strcmp(cmd, steps[stage]))
            exit(1);
        ++stage;
        GtkTextIter a, b;
        gtk_text_buffer_get_bounds(buffer, &a, &b);
        g_autofree char *value = gtk_text_buffer_get_text(buffer, &a, &b, TRUE);
        int caret;
        g_object_get(buffer, "cursor-position", &caret, NULL);
        if (!gtk_window_is_active(window) || !gtk_widget_has_focus(editor) ||
            wheels != 1 || gtk_adjustment_get_value(adjustment) != 6 || guards || held ||
            clicks != (guint)(stage >= 2) || downs != (guint)(stage >= 3) || ups != downs ||
            inserts != (guint)(stage == 4) || gtk_text_buffer_get_has_selection(buffer) ||
            caret != (stage == 4 ? 4 : 1) || strcmp(value, stage == 4 ? "L中文✓R" : "LR"))
            exit(1);
    } else if (!strcmp(cmd, "finish")) {
        GtkTextIter a, b;
        gtk_text_buffer_get_bounds(buffer, &a, &b);
        g_autofree char *value = gtk_text_buffer_get_text(buffer, &a, &b, TRUE);
        gboolean ok = !guards && !held && downs == ups && clicks <= 2 && wheels <= 1 && inserts <= 1;
        if (pictures) {
            gtk_text_buffer_get_iter_at_offset(buffer, &a, 1);
            gtk_text_buffer_get_iter_at_offset(buffer, &b, 2);
            ok = ok && gtk_text_buffer_get_char_count(buffer) == 4 &&
                gtk_text_iter_get_paintable(&a) && gtk_text_iter_get_paintable(&b);
        }
        guint text = !strcmp(value, "LR") ? 0 : !strcmp(value, "L中文🦀R") ? 1 :
                     !strcmp(value, "目标✓") ? 2 : !strcmp(value, "L中文✓R") ? 3 : 4;
        printf("READBACK %u %u %u %u %.0f %u %u %u\n", clicks, guards, inserts, wheels,
               gtk_adjustment_get_value(adjustment), downs, ups, text);
        exit(ok && (sample ? text == 3 : text < 3) ? 0 : 1);
    } else if (!strcmp(cmd, "status")) {
        // Used only by the diskless login test. Keep the contents private.
        if (clicks || guards || inserts || wheels || downs || ups || held)
            exit(1);
        printf("STATUS 0 0 0 %d\n", gtk_window_is_active(window));
        return G_SOURCE_CONTINUE;
    } else if (!strcmp(cmd, "home")) {
        cursor(0, 0);
    } else if (!strcmp(cmd, "rich-hidden") || !strcmp(cmd, "rich-protected")) {
        // GTK's accessible character count omits embedded images. Tag R
        // at raw offset 3, well past the visible count of either 1 or 2.
        GtkTextIter a, b;
        gtk_text_buffer_get_iter_at_offset(buffer, &a, 1);
        g_autoptr(GdkPaintable) blank = gdk_paintable_new_empty(8, 8);
        gtk_text_buffer_insert_paintable(buffer, &a, blank);
        gtk_text_buffer_insert_paintable(buffer, &a, blank);
        gtk_text_buffer_get_iter_at_offset(buffer, &a, 3);
        gtk_text_buffer_get_end_iter(buffer, &b);
        gboolean hidden = g_str_has_suffix(cmd, "hidden");
        GtkTextTag *tag = gtk_text_buffer_create_tag(buffer, NULL,
            hidden ? "invisible" : "editable", hidden, NULL);
        gtk_text_buffer_apply_tag(buffer, tag, &a, &b);
        pictures = TRUE;
    } else if (!strcmp(cmd, "hidden") || !strcmp(cmd, "protected") ||
               !strcmp(cmd, "tail-hidden") || !strcmp(cmd, "tail-protected")) {
        gboolean hidden = g_str_has_suffix(cmd, "hidden");
        gboolean tail = hidden || g_str_has_prefix(cmd, "tail-");
        GtkTextTag *tag = gtk_text_buffer_create_tag(buffer, NULL,
            hidden ? "invisible" : "editable", hidden, NULL);
        GtkTextIter a, b;
        gtk_text_buffer_get_iter_at_offset(buffer, &a, tail ? 1 : 0);
        gtk_text_buffer_get_iter_at_offset(buffer, &b, tail ? 2 : 1);
        gtk_text_buffer_apply_tag(buffer, tag, &a, &b);
    } else if (!strcmp(cmd, "private")) {
        gtk_text_view_set_input_hints(GTK_TEXT_VIEW(editor), GTK_INPUT_HINT_PRIVATE);
    } else if (!strcmp(cmd, "move")) {
        cursor(2, 2);
    } else if (!strcmp(cmd, "select")) {
        cursor(1, 2);
    } else if (!strcmp(cmd, "ignore")) {
        ignore_key = TRUE;
    } else if (!strcmp(cmd, "divert")) {
        divert = TRUE;
    } else if (!strcmp(cmd, "focus")) {
        if (!gtk_widget_grab_focus(neighbor))
            exit(1);
    } else if (!strcmp(cmd, "range")) {
        gtk_adjustment_set_value(adjustment, 1);
    } else {
        exit(2);
    }
    printf("CHANGED %s\n", cmd);
    return G_SOURCE_CONTINUE;
}

int main(int argc, char **argv) {
    gboolean plain = argc == 2 && !strcmp(argv[1], "--plain");
    sample = argc == 2 && !strcmp(argv[1], "--isolated-sample");
    wayland = !g_strcmp0(g_getenv("GDK_BACKEND"), "wayland");
    if (argc != 2 || (!sample && !plain && strcmp(argv[1], "--isolated")) ||
        !getuid() || getuid() != geteuid() || !g_getenv("DBUS_SESSION_BUS_ADDRESS") ||
        g_getenv("WAYLAND_SOCKET") ||
        (wayland ? g_getenv("DISPLAY") : g_getenv("WAYLAND_DISPLAY")) ||
        g_strcmp0(g_getenv("GTK_A11Y"), "atspi") ||
        (!wayland && g_strcmp0(g_getenv("GDK_BACKEND"), "x11")))
        return 77;
    setvbuf(stdout, NULL, _IONBF, 0);
    alarm(90);
    gtk_init();
    window = GTK_WINDOW(gtk_window_new());
    gtk_window_set_title(window, "Isolated GTK actions");
    gtk_window_set_decorated(window, FALSE);
    gtk_window_set_default_size(window, 400, 224);
    GtkBox *panel = GTK_BOX(gtk_box_new(GTK_ORIENTATION_VERTICAL, 0));
    gtk_box_set_homogeneous(panel, TRUE);
    gtk_window_set_child(window, GTK_WIDGET(panel));
    GtkWidget *button = gtk_button_new_with_label("Open");
    neighbor = gtk_button_new_with_label("Other");
    adjustment = gtk_adjustment_new(5, 0, 20, 1, 3, 1);
    GtkWidget *bar = gtk_scrollbar_new(sample ? GTK_ORIENTATION_VERTICAL : GTK_ORIENTATION_HORIZONTAL, adjustment);
    if (sample) {
        gtk_widget_set_halign(bar, GTK_ALIGN_CENTER);
        gtk_widget_set_size_request(bar, 32, 56);
    }
    editor = gtk_text_view_new();
    buffer = gtk_text_view_get_buffer(GTK_TEXT_VIEW(editor));
    gtk_text_buffer_set_text(buffer, "LR", -1);
    cursor(1, 1);
    gtk_box_append(panel, button);
    gtk_box_append(panel, neighbor);
    gtk_box_append(panel, bar);
    gtk_box_append(panel, editor);

    GtkCssProvider *style = gtk_css_provider_new();
    const char *css = "window { background: #f00; }"
        "button { border: 0; margin: 0; padding: 0; border-radius: 0; outline: none;"
        "box-shadow: none; background: #00f; color: #fff; transition: none; }"
        "button.other { background: #0f0; }"
        "scrollbar { background: #222; } scrollbar slider { background: #ddd; }";
#if GTK_CHECK_VERSION(4, 12, 0)
    gtk_css_provider_load_from_string(style, css);
#else
    gtk_css_provider_load_from_data(style, css, -1);
#endif
    gtk_style_context_add_provider_for_display(gdk_display_get_default(),
        GTK_STYLE_PROVIDER(style), GTK_STYLE_PROVIDER_PRIORITY_APPLICATION);
    gtk_widget_add_css_class(neighbor, "other");
    g_signal_connect(button, "clicked", G_CALLBACK(count), &clicks);
    g_signal_connect(neighbor, "clicked", G_CALLBACK(count), &guards);
    g_signal_connect(buffer, "insert-text", G_CALLBACK(inserted), NULL);
    g_signal_connect(adjustment, "value-changed", G_CALLBACK(count), &wheels);

    GtkEventController *keys = gtk_event_controller_key_new();
    g_signal_connect(keys, "key-pressed", G_CALLBACK(pressed), NULL);
    g_signal_connect(keys, "key-released", G_CALLBACK(released), NULL);
    gtk_widget_add_controller(editor, keys);
    if (!plain && (!talos_keys_install(window, panel, GTK_TEXT_VIEW(editor), GTK_EVENT_CONTROLLER_KEY(keys)) ||
                   talos_keys_install(window, panel, GTK_TEXT_VIEW(editor), GTK_EVENT_CONTROLLER_KEY(keys))))
        return 1;
    gtk_window_present(window);
    gtk_widget_grab_focus(editor);
    g_unix_fd_add(STDIN_FILENO, G_IO_IN | G_IO_HUP | G_IO_ERR, command, NULL);
    g_timeout_add(25, announce, NULL);
    g_main_loop_run(g_main_loop_new(NULL, FALSE));
    return 1;
}
