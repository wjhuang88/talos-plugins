// Only in verify.sh's private Wayland namespace. A real layer above the
// target that requests no keyboard focus and creates no xdg toplevel.
#include <gtk4-layer-shell.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

static gboolean mapped(gpointer data) {
    GtkWindow *layer = data;
    if (!gtk_widget_get_mapped(GTK_WIDGET(layer))) return G_SOURCE_CONTINUE;
    if (!gtk_layer_is_layer_window(layer) || gtk_window_is_active(layer) ||
        gtk_layer_get_keyboard_mode(layer) != GTK_LAYER_SHELL_KEYBOARD_MODE_NONE ||
        gtk_layer_get_layer(layer) != GTK_LAYER_SHELL_LAYER_OVERLAY)
        _exit(1);
    puts("LAYER");
    fflush(stdout);
    return G_SOURCE_REMOVE;
}

int main(int argc, char **argv) {
    if (argc != 2 || strcmp(argv[1], "--isolated") ||
        strcmp(argv[0], "/layer") || !getuid() || getuid() != geteuid() ||
        g_strcmp0(g_getenv("GDK_BACKEND"), "wayland") || g_getenv("DISPLAY") ||
        g_strcmp0(g_getenv("XDG_RUNTIME_DIR"), "/tmp/runtime") ||
        g_strcmp0(g_getenv("WAYLAND_DISPLAY"), "wayland-1"))
        return 77;
    alarm(30);
    gtk_init();
    if (!gtk_layer_is_supported()) return 1;
    GtkWindow *layer = GTK_WINDOW(gtk_window_new());
    gtk_layer_init_for_window(layer);
    gtk_layer_set_layer(layer, GTK_LAYER_SHELL_LAYER_OVERLAY);
    gtk_layer_set_keyboard_mode(layer, GTK_LAYER_SHELL_KEYBOARD_MODE_NONE);
    gtk_layer_set_exclusive_zone(layer, -1);
    gtk_window_set_default_size(layer, 400, 224);
    gtk_window_set_child(layer, gtk_label_new("Private overlay"));
    gtk_widget_set_visible(GTK_WIDGET(layer), TRUE);
    g_timeout_add(10, mapped, layer);
    g_main_loop_run(g_main_loop_new(NULL, FALSE));
    return 1;
}
