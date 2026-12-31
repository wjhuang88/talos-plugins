// Application-side only. No device events, grabs, keymap changes or focus calls.
#include "talos-keys.h"

static const struct {
    const char *name;
    guint symbol;
} keys[] = {
    {"enter", GDK_KEY_Return}, {"escape", GDK_KEY_Escape},
    {"tab", GDK_KEY_Tab}, {"backspace", GDK_KEY_BackSpace},
    {"left", GDK_KEY_Left}, {"right", GDK_KEY_Right},
    {"up", GDK_KEY_Up}, {"down", GDK_KEY_Down},
};

typedef struct {
    GWeakRef window, panel, editor, controller;
    GSimpleActionGroup *receipts;
    guint32 generation;
    char *marker;
    gboolean dispatching;
} Route;

static void destroy(gpointer data) {
    Route *route = data;
    g_weak_ref_clear(&route->window);
    g_weak_ref_clear(&route->panel);
    g_weak_ref_clear(&route->editor);
    g_weak_ref_clear(&route->controller);
    g_clear_object(&route->receipts);
    g_free(route->marker);
    g_free(route);
}

// This marker is read, never activated, on the window. Keep the panel's
// action set immutable so a receipt change cannot move an action index.
static void publish(Route *route, const char *name) {
    GActionMap *map = G_ACTION_MAP(route->receipts);
    if (route->marker) {
        g_action_map_remove_action(map, route->marker);
        g_free(route->marker);
    }
    route->marker = g_strdup_printf("receipt-%u-%s", route->generation, name);
    g_autoptr(GSimpleAction) marker = g_simple_action_new(route->marker, NULL);
    g_action_map_add_action(map, G_ACTION(marker));
}

static gboolean bound(GtkWindow *window, GtkWidget *panel, GtkWidget *editor,
                      GtkEventController *controller) {
    return window && panel && editor && controller &&
        gtk_window_get_child(window) == panel && gtk_widget_get_parent(editor) == panel &&
        gtk_event_controller_get_widget(controller) == editor;
}

static gboolean eligible(GtkWindow *window, GtkWidget *panel, GtkWidget *editor,
                         GtkEventController *controller) {
    return bound(window, panel, editor, controller) && gtk_window_is_active(window) &&
        gtk_widget_is_sensitive(editor) && gtk_widget_get_mapped(editor) &&
        gtk_window_get_focus(window) == editor && gtk_widget_has_focus(editor) &&
        gtk_text_view_get_editable(GTK_TEXT_VIEW(editor)) &&
        !gtk_text_buffer_get_has_selection(gtk_text_view_get_buffer(GTK_TEXT_VIEW(editor)));
}

static void activate(GSimpleAction *action, GVariant *parameter, gpointer group) {
    (void)parameter;
    Route *route = g_object_get_data(group, "talos-route");
    if (!route || route->dispatching || route->generation == G_MAXUINT32)
        return;
    const char *name = g_action_get_name(G_ACTION(action));
    guint key = 0;
    for (guint i = 0; i < G_N_ELEMENTS(keys); ++i)
        if (g_str_equal(name, keys[i].name))
            key = keys[i].symbol;

    g_autoptr(GtkWindow) window = g_weak_ref_get(&route->window);
    g_autoptr(GtkWidget) panel = g_weak_ref_get(&route->panel);
    g_autoptr(GtkWidget) editor = g_weak_ref_get(&route->editor);
    g_autoptr(GtkEventController) controller = g_weak_ref_get(&route->controller);
    if (!key || !eligible(window, panel, editor, controller))
        return;

    // A single synchronous pair on the retained application controller.
    // Never resolve a new recipient for release, even after a focus change.
    route->dispatching = TRUE;
    gboolean handled = FALSE;
    g_signal_emit_by_name(controller, "key-pressed", key, 0u, (GdkModifierType)0, &handled);
    g_signal_emit_by_name(controller, "key-released", key, 0u, (GdkModifierType)0);
    if (handled && eligible(window, panel, editor, controller)) {
        ++route->generation;
        publish(route, name);
    }
    route->dispatching = FALSE;
}

gboolean talos_keys_install(GtkWindow *window, GtkBox *panel, GtkTextView *editor,
                            GtkEventControllerKey *controller) {
    if (!GTK_IS_WINDOW(window) || !GTK_IS_BOX(panel) || !GTK_IS_TEXT_VIEW(editor) ||
        !GTK_IS_EVENT_CONTROLLER_KEY(controller) || gtk_widget_get_mapped(GTK_WIDGET(window)) ||
        !bound(window, GTK_WIDGET(panel), GTK_WIDGET(editor), GTK_EVENT_CONTROLLER(controller)) ||
        g_object_get_data(G_OBJECT(window), "talos-installed"))
        return FALSE;
    g_autoptr(GSimpleActionGroup) group = g_simple_action_group_new();
    Route *route = g_new0(Route, 1);
    g_object_set_data_full(G_OBJECT(group), "talos-route", route, destroy);
    g_weak_ref_init(&route->window, window);
    g_weak_ref_init(&route->panel, panel);
    g_weak_ref_init(&route->editor, editor);
    g_weak_ref_init(&route->controller, controller);
    route->receipts = g_simple_action_group_new();
    publish(route, "none");
    for (guint i = 0; i < G_N_ELEMENTS(keys); ++i) {
        g_autoptr(GSimpleAction) action = g_simple_action_new(keys[i].name, NULL);
        g_signal_connect_object(action, "activate", G_CALLBACK(activate), group, 0);
        g_action_map_add_action(G_ACTION_MAP(group), G_ACTION(action));
    }
    g_object_set_data(G_OBJECT(window), "talos-installed", GINT_TO_POINTER(1));
    gtk_widget_insert_action_group(GTK_WIDGET(window), "talos-key", G_ACTION_GROUP(route->receipts));
    gtk_widget_insert_action_group(GTK_WIDGET(panel), "talos-key", G_ACTION_GROUP(group));
    return TRUE;
}
