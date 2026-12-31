// An additional read-only field on Sway 1.12 GET_TREE. Run only in a
// dedicated compositor. No client requests, focus changes or pixel reads.
#include <stdint.h>
#include <stdlib.h>
#include <wlr/types/wlr_compositor.h>
#include <wlr/types/wlr_scene.h>
#include <wlr/types/wlr_session_lock_v1.h>
#include "sway/tree/root.h"

// The toplevel inventory does not contain layer-shell surfaces or popups.
// Record map and unmap transitions even between two equal inventories.
extern void talos_scene_changed(void);
static uint64_t generation;
static struct wl_list tracked;
static struct wl_listener created, locking, manager_destroy;

struct tracked_surface {
    struct wl_list link;
    struct wlr_surface *surface;
    struct wl_listener map, unmap, destroy;
};

static void transition(struct wl_listener *listener, void *data) {
    (void)listener;
    (void)data;
    if (generation) {
        generation = generation == INT64_MAX ? 0 : generation + 1;
        talos_scene_changed();
    }
}

// Sway can cover every output and acknowledge a lock without mapping
// a single lock surface or notifying logind. Invalidate independently.
static void lost_manager(struct wl_listener *listener, void *data) {
    transition(listener, data);
    generation = 0;
    wl_list_remove(&locking.link);
    wl_list_remove(&manager_destroy.link);
}

void talos_watch_lock(struct wlr_session_lock_manager_v1 *manager);
void talos_watch_lock(struct wlr_session_lock_manager_v1 *manager) {
    locking.notify = transition;
    manager_destroy.notify = lost_manager;
    wl_signal_add(&manager->events.new_lock, &locking);
    wl_signal_add(&manager->events.destroy, &manager_destroy);
}

static void forget_surface(struct wl_listener *listener, void *data) {
    struct tracked_surface *t = wl_container_of(listener, t, destroy);
    if (t->surface->mapped) {
        transition(listener, data);
    }
    wl_list_remove(&t->map.link);
    wl_list_remove(&t->unmap.link);
    wl_list_remove(&t->destroy.link);
    wl_list_remove(&t->link);
    free(t);
}

static void track_surface(struct wl_listener *listener, void *data) {
    (void)listener;
    struct wlr_surface *surface = data;
    struct tracked_surface *t = calloc(1, sizeof(*t));
    if (!t) {
        generation = 0;
        talos_scene_changed();
        return;
    }
    t->surface = surface;
    t->map.notify = t->unmap.notify = transition;
    t->destroy.notify = forget_surface;
    wl_list_insert(&tracked, &t->link);
    wl_signal_add(&surface->events.map, &t->map);
    wl_signal_add(&surface->events.unmap, &t->unmap);
    wl_signal_add(&surface->events.destroy, &t->destroy);
}

void talos_watch(struct wlr_compositor *compositor);
void talos_watch(struct wlr_compositor *compositor) {
    wl_list_init(&tracked);
    generation = 1;
    created.notify = track_surface;
    wl_signal_add(&compositor->events.new_surface, &created);
}

struct projection {
    struct wlr_surface *target;
    int x, y;
    bool seen;
    struct wlr_scene_buffer *output_handler;
};

// Walk enabled nodes in painting order. Demand one uncropped client buffer.
// No additional buffer or overlying compositor rectangle may be present.
static bool inspect_node(struct wlr_scene_node *node, struct projection *p,
                         unsigned depth) {
    if (!node->enabled) {
        return true;
    }
    if (depth > 64) {
        return false;
    }
    if (node->type == WLR_SCENE_NODE_TREE) {
        struct wlr_scene_node *child;
        wl_list_for_each(child, &wlr_scene_tree_from_node(node)->children, link) {
            if (!inspect_node(child, p, depth + 1)) {
                return false;
            }
        }
        return true;
    }
    if (node->type == WLR_SCENE_NODE_RECT) {
        struct wlr_scene_rect *r = wlr_scene_rect_from_node(node);
        return !p->seen || !r->width || !r->height || !r->color[3];
    }
    if (node->type != WLR_SCENE_NODE_BUFFER) {
        return false;
    }
    struct wlr_scene_buffer *b = wlr_scene_buffer_from_node(node);
    // Sway places this non-rendering output tracker above every view.
    // The exception is by object identity and never covers a pixel buffer.
    if (b == p->output_handler) {
        return !b->buffer;
    }
    if (p->seen) {
        return false;
    }
    struct wlr_scene_surface *s = wlr_scene_surface_try_from_buffer(b);
    const struct wlr_surface_state *now = &p->target->current;
    int x, y;
    p->seen = s && s->surface == p->target && b->buffer && b->opacity == 1 &&
        b->transform == WL_OUTPUT_TRANSFORM_NORMAL &&
        b->dst_width == now->width && b->dst_height == now->height &&
        !b->src_box.x && !b->src_box.y &&
        b->src_box.width == now->width && b->src_box.height == now->height &&
        wlr_scene_node_coords(node, &x, &y) && x == p->x && y == p->y;
    return p->seen;
}

static bool exact_view(struct sway_container *c) {
    struct sway_view *view = c->view;
    if (!generation || !server.input || wl_list_length(&server.input->seats) != 1 ||
        server.session_lock.lock || !root || root->outputs->length != 1 ||
        !root->root_scene || view->type != SWAY_VIEW_XDG_SHELL ||
        !view->image_capture_scene || view->saved_surface_tree ||
        !view->surface || !view->surface->mapped || c->alpha != 1 ||
        c->title_bar.tree->node.enabled) {
        return false;
    }
    bool found = false;
    struct tracked_surface *t;
    wl_list_for_each(t, &tracked, link) {
        if (t->surface == view->surface) {
            found = true;
        } else if (t->surface->mapped) {
            return false;
        }
    }
    const struct sway_container_state *a = &c->current, *b = &c->pending;
    const struct wlr_surface_state *now = &view->surface->current;
    if (!found || now->scale != 1 || now->transform != WL_OUTPUT_TRANSFORM_NORMAL ||
        now->width <= 0 || now->height <= 0 || now->width != now->buffer_width ||
        now->height != now->buffer_height || now->width != a->width || now->height != a->height ||
        a->width != b->width || a->height != b->height || a->x != b->x || a->y != b->y ||
        a->x < 0 || a->x > INT32_MAX || a->y < 0 || a->y > INT32_MAX ||
        a->x != (int)a->x || a->y != (int)a->y ||
        a->content_x != a->x || a->content_y != a->y ||
        a->content_width != a->width || a->content_height != a->height) {
        return false;
    }
    struct projection display = {view->surface, a->x, a->y, false, view->output_handler};
    struct projection capture = {view->surface, 0, 0, false, NULL};
    return inspect_node(&root->root_scene->tree.node, &display, 0) && display.seen &&
        inspect_node(&view->image_capture_scene->tree.node, &capture, 0) && capture.seen;
}

static void talos_describe_scene(struct sway_container *c, json_object *object) {
    if (exact_view(c)) {
        json_object_object_add(object, "talos_scene_v2", json_object_new_int64(generation));
    }
}
