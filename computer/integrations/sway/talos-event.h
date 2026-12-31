// The Sway 1.12 per-client event mask reserves 0..7 and 20..21.
// No surface identity or contents go to subscribers.
#define TALOS_SCENE_EVENT ((enum ipc_command_type)0x80000016u)

void talos_scene_changed(void);
void talos_scene_changed(void) {
    if (ipc_client_list) {
        ipc_send_event("{}", TALOS_SCENE_EVENT);
    }
}
