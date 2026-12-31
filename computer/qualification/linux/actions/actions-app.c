// Isolated GTK 4 target for a host that selects one native executable.
// No AT-SPI client, capture, input generation or external command.
#include <glib-unix.h>
#include <gtk/gtk.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static GtkWindow *window;
static GtkWidget *target, *neighbor, *edit;
static GtkTextBuffer *buffer;
static unsigned presses, writes, guards;
static gboolean ready, buttons;
static GtkBox *panel;
static GtkWidget *popup;

static gboolean valid(unsigned clicks, unsigned changes, unsigned other,
                      const char *text) {
    return clicks <= 1 && changes <= 1 && !other &&
           !strcmp(text, changes ? "目标✓" : "");
}

static void unexpected(gpointer source, gpointer data) {
    (void)source;
    (void)data;
    ++guards;
    puts("GUARD");
}

static void invoke(gpointer source, gpointer data) {
    (void)source;
    (void)data;
    gtk_button_set_label(GTK_BUTTON(target), "已选择");
    printf("INVOKED %u\n", ++presses);
}

static void change(gpointer source, gpointer data) {
    (void)source;
    (void)data;
    printf("REPLACED %u\n", ++writes);
}

static gboolean active(void) {
    return gtk_window_is_active(window) && gtk_widget_get_width(target) > 0;
}

static gboolean announce(gpointer unused) {
    (void)unused;
    if (!active() || !gtk_widget_has_focus(target))
        return G_SOURCE_CONTINUE;
    ready = TRUE;
    if (buttons) {
        int w = gtk_widget_get_width(GTK_WIDGET(window));
        int h = gtk_widget_get_height(GTK_WIDGET(window));
        if (w != 400 || h != 224 || gtk_widget_get_height(target) != 112 ||
            gtk_widget_get_height(neighbor) != 112)
            exit(1);
        printf("READY %ld 400 224 %d\n", (long)getpid(), gtk_widget_get_scale_factor(target));
    } else {
        printf("READY %ld\n", (long)getpid());
    }
    return G_SOURCE_REMOVE;
}

static void command(const char *name) {
    if (!ready)
        exit(2);
    if (!strcmp(name, "finish")) {
        GtkTextIter begin, end;
        gtk_text_buffer_get_bounds(buffer, &begin, &end);
        char *value = gtk_text_buffer_get_text(buffer, &begin, &end, TRUE);
        gboolean ok = valid(presses, writes, guards, value);
        g_free(value);
        printf("READBACK %u %u %u\n", presses, writes, guards);
        exit(ok ? 0 : 1);
    } else if (!strcmp(name, "status")) {
        printf("STATUS %u %u %u %d\n", presses, writes, guards, active());
        return;
    } else if (buttons && !popup && !strcmp(name, "popup")) {
        popup = gtk_popover_new();
        gtk_popover_set_autohide(GTK_POPOVER(popup), FALSE);
        gtk_popover_set_child(GTK_POPOVER(popup), gtk_label_new("Private popup"));
        gtk_widget_set_parent(popup, target);
        gtk_popover_popup(GTK_POPOVER(popup));
    } else if (buttons && popup && !strcmp(name, "dismiss")) {
        gtk_popover_popdown(GTK_POPOVER(popup));
        gtk_widget_unparent(popup);
        popup = NULL;
    } else if (buttons && !strcmp(name, "secure")) {
        GtkWidget *field = gtk_password_entry_new();
        gtk_editable_set_text(GTK_EDITABLE(field), "dummy");
        gtk_box_append(panel, field);
    } else if (!strcmp(name, "rename")) {
        gtk_button_set_label(GTK_BUTTON(target), "Changed");
    } else if (!strcmp(name, "duplicate")) {
        gtk_button_set_label(GTK_BUTTON(neighbor), gtk_button_get_label(GTK_BUTTON(target)));
    } else if (!strcmp(name, "disable")) {
        gtk_widget_set_sensitive(target, FALSE);
    } else if (!strcmp(name, "readonly")) {
        gtk_text_view_set_editable(GTK_TEXT_VIEW(edit), FALSE);
    } else if (!strcmp(name, "focus")) {
        if (!gtk_widget_grab_focus(neighbor))
            exit(1);
    } else {
        exit(2);
    }
    printf("CHANGED %s\n", name);
}

static gboolean receive(gint fd, GIOCondition events, gpointer unused) {
    (void)unused;
    static char line[32];
    static size_t used;
    char c;
    if (!(events & G_IO_IN) || read(fd, &c, 1) != 1 || !c || used >= sizeof line - 1)
        exit(2);
    if (c == '\n') {
        line[used] = 0;
        command(line);
        used = 0;
    } else {
        line[used++] = c;
    }
    return G_SOURCE_CONTINUE;
}

static void closed(GtkWidget *widget, gpointer data) {
    (void)widget;
    (void)data;
    exit(1);
}

static gboolean timeout(gpointer unused) {
    (void)unused;
    exit(1);
}

int main(int argc, char **argv) {
    if (argc == 2 && !strcmp(argv[1], "--check"))
        return !(valid(0, 0, 0, "") && valid(1, 1, 0, "目标✓") &&
                 !valid(1, 1, 0, "") && !valid(0, 0, 0, "unexpected") &&
                 !valid(2, 0, 0, "") && !valid(0, 2, 0, "目标✓") &&
                 !valid(1, 1, 1, "目标✓"));
    const char *backend = g_getenv("GDK_BACKEND");
    gboolean guard = argc == 2 && !strcmp(argv[1], "--isolated-guard");
    buttons = guard || (argc == 2 && !strcmp(argv[1], "--isolated-buttons"));
    if (argc != 2 || (!buttons && strcmp(argv[1], "--isolated")) || !getuid() ||
        getuid() != geteuid() || !backend ||
        (strcmp(backend, "x11") && strcmp(backend, "wayland")) ||
        g_strcmp0(g_getenv("GTK_A11Y"), "atspi") || !g_getenv("DBUS_SESSION_BUS_ADDRESS"))
        return 77;
    setvbuf(stdout, NULL, _IONBF, 0);
    gtk_init();
    window = GTK_WINDOW(gtk_window_new());
    gtk_window_set_title(window, "Talos isolated actions");
    gtk_window_set_decorated(window, FALSE);
    gtk_window_set_default_size(window, buttons ? 400 : 360, buttons ? 224 : 280);
    GtkBox *box = GTK_BOX(gtk_box_new(GTK_ORIENTATION_VERTICAL, 0));
    gtk_window_set_child(window, GTK_WIDGET(box));
    target = gtk_button_new_with_label("待办");
    neighbor = gtk_button_new_with_label("Other");
    GtkWidget *disabled = gtk_button_new_with_label("Disabled");
    gtk_widget_set_sensitive(disabled, FALSE);
    edit = gtk_text_view_new();
    gtk_widget_set_size_request(edit, 240, 48);
    buffer = gtk_text_view_get_buffer(GTK_TEXT_VIEW(edit));
    GtkWidget *masked = gtk_entry_new();
    gtk_entry_set_visibility(GTK_ENTRY(masked), FALSE);
    GtkWidget *secret = gtk_password_entry_new();
    gtk_editable_set_text(GTK_EDITABLE(secret), "sample");
    g_signal_connect(target, "clicked", G_CALLBACK(invoke), NULL);
    g_signal_connect(neighbor, "clicked", G_CALLBACK(unexpected), NULL);
    g_signal_connect(disabled, "clicked", G_CALLBACK(unexpected), NULL);
    g_signal_connect(masked, "changed", G_CALLBACK(unexpected), NULL);
    g_signal_connect(secret, "changed", G_CALLBACK(unexpected), NULL);
    g_signal_connect(buffer, "changed", G_CALLBACK(change), NULL);
    GtkWidget *widgets[] = {target, neighbor, disabled, edit, masked, secret};
    if (buttons) {
        panel = box;
        gtk_box_set_homogeneous(panel, TRUE);
        GtkCssProvider *style = gtk_css_provider_new();
        const char *css = "window { background: #f00; }"
            "button { border: 0; margin: 0; padding: 0; border-radius: 0; outline: none;"
            "box-shadow: none; background: #00f; color: #fff; transition: none; }"
            "button.other { background: #0f0; }";
#if GTK_CHECK_VERSION(4, 12, 0)
        gtk_css_provider_load_from_string(style, css);
#else
        gtk_css_provider_load_from_data(style, css, -1);
#endif
        gtk_style_context_add_provider_for_display(gdk_display_get_default(),
            GTK_STYLE_PROVIDER(style), GTK_STYLE_PROVIDER_PRIORITY_APPLICATION);
        gtk_widget_add_css_class(guard ? target : neighbor, "other");
        gtk_button_set_label(GTK_BUTTON(target), "Open");
    }
    for (size_t i = 0; i < (buttons ? 2 : G_N_ELEMENTS(widgets)); ++i)
        gtk_box_append(box, widgets[i]);
    g_signal_connect(window, "destroy", G_CALLBACK(closed), NULL);
    gtk_window_present(window);
    gtk_widget_grab_focus(target);
    g_unix_fd_add(STDIN_FILENO, G_IO_IN | G_IO_HUP | G_IO_ERR, receive, NULL);
    g_timeout_add(25, announce, NULL);
    g_timeout_add_seconds(180, timeout, NULL);
    g_main_loop_run(g_main_loop_new(NULL, FALSE));
    return 1;
}
