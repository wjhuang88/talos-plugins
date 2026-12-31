// Exercise selection and bitmap conversion on synthetic data without a display.
#include <string.h>
#import <CoreGraphics/CoreGraphics.h>
#import <Foundation/Foundation.h>
#import <ScreenCaptureKit/ScreenCaptureKit.h>

static unsigned step;
static CGDirectDisplayID primary, candidate;
static uint32_t matches;
static CGError status;

static CGDirectDisplayID initialize(void) {
    if (step++ != 0) abort();
    return primary;
}

static CGError lookup(CGRect target, uint32_t limit, CGDirectDisplayID *ids, uint32_t *count) {
    if (step++ != 1 || limit != 2 ||
        !CGRectEqualToRect(target, CGRectMake(-600, 100, 400, 232))) abort();
    ids[0] = candidate;
    *count = matches;
    return status;
}

#ifdef TALOS_APPKIT_METADATA
static int32_t marks[3];
static unsigned used;
void talos_metadata_stage(int32_t stage) {
    if (used < 3) marks[used++] = stage;
}

static CGRect stub_bounds(CGDirectDisplayID display) {
    if (display != 7) abort();
    return CGRectMake(-40, 100, 400, 232);
}
#define CGDisplayBounds stub_bounds
#endif

#define CGMainDisplayID initialize
#define CGGetDisplaysWithRect lookup
#import "../../src/macos/ax/actions/screen.m"
#undef CGGetDisplaysWithRect
#undef CGMainDisplayID
#ifdef TALOS_APPKIT_METADATA
#undef CGDisplayBounds
#endif

static bool check_display(CGDirectDisplayID mainID, CGDirectDisplayID idFound,
                          uint32_t count, CGError result, CGDirectDisplayID expected) {
    step = 0;
    primary = mainID;
    candidate = idFound;
    matches = count;
    status = result;
    return target_display(CGRectMake(-600, 100, 400, 232)) == expected &&
        step == (mainID == kCGNullDirectDisplay ? 1u : 2u);
}

static enum TalosSelection selection(NSArray *rows, CGWindowID *found) {
    Surface s = {.pid = 23, .x = -40, .y = 100, .width = 400, .height = 232};
    return select_window((__bridge CFArrayRef)rows, s, found);
}

static CGWindowID selected(NSArray *rows) {
    CGWindowID found = 0;
    return selection(rows, &found) == TalosSelected ? found : 0;
}

// Two asymmetric rows of premultiplied BGRA with a four-byte source pad.
// No WindowServer, image acquisition, framework callback or disk output.
static bool check_pixels(void) {
    static const uint8_t input[] = {
        255, 0, 0, 255,   0, 255, 0, 255,   0, 0, 255, 255,   9, 9, 9, 9,
        0, 0, 0, 0,       255, 255, 255, 255, 0, 0, 0, 255,   7, 7, 7, 7
    };
    static const uint8_t expected[] = {
        0, 0, 255, 255,   0, 255, 0, 255,   255, 0, 0, 255,
        0, 0, 0, 0,       255, 255, 255, 255, 0, 0, 0, 255
    };
    CGDataProviderRef data = CGDataProviderCreateWithData(NULL, input, sizeof(input), NULL);
    if (!data) return false;
    CGColorSpaceRef space = CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
    CGImageRef image = space ? CGImageCreate(3, 2, 8, 32, 16, space,
        (CGBitmapInfo)kCGImageAlphaPremultipliedFirst | kCGBitmapByteOrder32Little,
        data, NULL, false, kCGRenderingIntentDefault) : NULL;
    CGDataProviderRelease(data);
    if (space) CGColorSpaceRelease(space);
    if (!image) return false;

    const size_t len = sizeof(expected);
    uint8_t buffer[sizeof(expected) + 32];
    uint8_t *dst = buffer + 16;
    memset(buffer, 0x5a, sizeof(buffer));
    bool rejected = !draw_rgba(NULL, 3, 2, dst, len) && !draw_rgba(image, 3, 2, NULL, len) &&
        !draw_rgba(image, 2, 3, dst, len) && !draw_rgba(image, 3, 2, dst, len - 1) &&
        !draw_rgba(image, 3, 2, dst, len + 1) && !draw_rgba(image, SIZE_MAX, 2, dst, len);
    for (size_t i = 0; i < sizeof(buffer); ++i) {
        if (buffer[i] != 0x5a) rejected = false;
    }
    bool ok = rejected && draw_rgba(image, 3, 2, dst, len) && memcmp(dst, expected, len) == 0;
    CGImageRelease(image);
    for (size_t i = 0; i < 16; ++i) {
        if (buffer[i] != 0x5a || dst[len + i] != 0x5a) return false;
    }
    return ok;
}

int main(void) {
    @autoreleasepool {
        if (!check_pixels()) return 1;
        if (!check_display(0, 8, 1, kCGErrorSuccess, 0) ||
            !check_display(3, 8, 1, kCGErrorSuccess, 8) ||
            !check_display(3, 8, 0, kCGErrorSuccess, 0) ||
            !check_display(3, 8, 2, kCGErrorSuccess, 0) ||
            !check_display(3, 0, 1, kCGErrorSuccess, 0) ||
            !check_display(3, 8, 1, kCGErrorFailure, 0)) return 1;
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
        id layer = (__bridge NSString *)kCGWindowLayer;
        NSMutableDictionary *other = peer.mutableCopy;
#ifdef TALOS_APPKIT_METADATA
        if (selection(@[peer, target], &found) != TalosContainingPeer) return 1;
        const struct { int32_t level, marker; } levels[] = {
            {kCGCursorWindowLevel, 20}, {INT32_MAX, 21}, {kCGOverlayWindowLevel, 22},
            {kCGScreenSaverWindowLevel, 23}, {kCGScreenSaverWindowLevel + 1, 24},
            {kCGDockWindowLevel, 25}, {kCGMainMenuWindowLevel, 26}, {kCGStatusWindowLevel, 27},
            {kCGPopUpMenuWindowLevel, 28}, {-1, 29}, {kCGFloatingWindowLevel, 30},
            {kCGMaximumWindowLevel, 39}, {kCGAssistiveTechHighWindowLevel, 40},
        };
        for (size_t i = 0; i < sizeof(levels)/sizeof(levels[0]); ++i) {
            other[layer] = @(levels[i].level);
            used = 0;
            if (selection(@[other, target], &found) != TalosContainingLayer || found ||
                used != 3 || marks[0] != levels[i].marker || marks[1] != 31 || marks[2] != 35)
                return 1;
        }
        other[layer] = @3;
        other[alpha] = @0.75;
        used = 0;
        Surface display = {.pid = 23, .x = -40, .y = 100, .width = 400, .height = 232, .display = 7};
        NSArray *sample = @[other, target];
        if (select_window((__bridge CFArrayRef)sample, display, &found) != TalosContainingLayer ||
            found || used != 3 || marks[1] != 32 || marks[2] != 34) return 1;
        [other removeObjectForKey:alpha];
        used = 0;
        if (selection(sample, &found) != TalosContainingLayer || used != 3 || marks[1] != 33)
            return 1;
        other[alpha] = @1;
        other[frame] = CFBridgingRelease(CGRectCreateDictionaryRepresentation(CGRectMake(10, 150, 50, 50)));
        if (selection(@[other, target], &found) != TalosPartialLayer) return 1;
        other[layer] = @0;
        if (selection(@[other, target], &found) != TalosCovered) return 1;
#else
        if (selection(@[peer, target], &found) != TalosCovered) return 1;
#endif
        other[layer] = @(kCGCursorWindowLevel);
        if (selected(@[other, target])) return 1;
        other[layer] = @(INT32_MAX);
        if (selected(@[other, target])) return 1;
        other[layer] = @3;
        other[alpha] = @0;
        if (selected(@[other, target])) return 1;
#ifdef TALOS_APPKIT_METADATA
        if (selection(@[other, target], &found) != TalosZeroAlpha) return 1;
#endif
        other[pid] = @23;
        other[alpha] = @1;
        if (selected(@[other, target])) return 1;
#ifdef TALOS_APPKIT_METADATA
        if (selection(@[other, target], &found) != TalosOwnLayer) return 1;
#endif
        if (selection(@[target, target], &found) != TalosAmbiguous ||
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
