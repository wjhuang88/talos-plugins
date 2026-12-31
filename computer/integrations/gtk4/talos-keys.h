// Explicit application-side GTK 4 key delivery for the Talos visual profile.
// Install once on the application's UI thread, before presenting its window.
#ifndef TALOS_KEYS_H
#define TALOS_KEYS_H

#include <gtk/gtk.h>

G_BEGIN_DECLS
gboolean talos_keys_install(GtkWindow *window, GtkBox *panel, GtkTextView *editor,
                            GtkEventControllerKey *controller);
G_END_DECLS

#endif
