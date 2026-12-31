// Test the exact selector on synthetic metadata without querying a display.
#import "../../src/macos/ax/actions/screen.m"

static enum TalosSelection selection(NSArray *rows, CGWindowID *found) {
    Surface s = {.pid = 23, .x = -40, .y = 100, .width = 400, .height = 232};
    return select_window((__bridge CFArrayRef)rows, s, found);
}

static CGWindowID selected(NSArray *rows) {
    CGWindowID found = 0;
    return selection(rows, &found) == TalosSelected ? found : 0;
}

int main(void) {
    @autoreleasepool {
        id pid = (__bridge NSString *)kCGWindowOwnerPID;
        id frame = (__bridge NSString *)kCGWindowBounds;
        id alpha = (__bridge NSString *)kCGWindowAlpha;
        id sharing = (__bridge NSString *)kCGWindowSharingState;
        id window = (__bridge NSString *)kCGWindowNumber;
        NSDictionary *target = @{
            pid: @23, (__bridge NSString *)kCGWindowLayer: @0,
            frame: CFBridgingRelease(CGRectCreateDictionaryRepresentation(CGRectMake(-40, 100, 400, 232))),
            alpha: @1.0, sharing: @1, window: @8
        };
        NSMutableDictionary *peer = target.mutableCopy;
        peer[pid] = @24;
        peer[window] = @9;
        if (selected(@[target]) != 8 || selected(@[target, peer]) != 8 ||
            selected(@[peer, target]) || selected(@[target, target]) ||
            selected(@[peer]) || selected(@[NSNull.null]) || selected(@[])) return 1;
        CGWindowID found = 0;
        if (selection(@[peer, target], &found) != TalosCovered ||
            selection(@[target, target], &found) != TalosAmbiguous ||
            selection(@[], &found) != TalosMetadata || found != 0) return 1;
        peer[frame] = CFBridgingRelease(CGRectCreateDictionaryRepresentation(CGRectMake(400, 100, 20, 20)));
        if (selection(@[peer], &found) != TalosMissing || found != 0) return 1;
        NSMutableDictionary *shared = target.mutableCopy;
        shared[sharing] = @2;
        if (selected(@[peer, shared]) != 8) return 1;
        NSMutableArray *rows = [NSMutableArray arrayWithObject:target];
        for (int i = 0; i < 1024; ++i) [rows addObject:peer];
        if (selected(rows)) return 1;
        for (id key in target) {
            NSMutableDictionary *bad = target.mutableCopy;
            [bad removeObjectForKey:key];
            if (selected(@[bad])) return 1;
            bad[key] = @"invalid";
            if (selected(@[bad])) return 1;
        }
        for (NSDictionary *change in @[@{window: @0}, @{window: @(-1)}, @{window: @(1ULL << 32)},
                                       @{sharing: @0}, @{sharing: @3}, @{alpha: @0.5},
                                       @{alpha: @YES}, @{frame: @{}}, @{pid: @23.5}]) {
            NSMutableDictionary *bad = target.mutableCopy;
            [bad addEntriesFromDictionary:change];
            if (selected(@[bad])) return 1;
        }
        return 0;
    }
}
