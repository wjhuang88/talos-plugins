// Optional macOS 15+ adapter. ScreenCaptureKit supplies only the selected
// window. No display stream, chooser, permission request, cursor or input.
#import <CoreGraphics/CoreGraphics.h>
#import <Foundation/Foundation.h>
#import <ScreenCaptureKit/ScreenCaptureKit.h>

// Only the opt-in metadata test defines this function. An instrumented
// build cannot link as a standalone helper. No data or callback crosses
// the production boundary.
#ifdef TALOS_APPKIT_METADATA
extern void talos_metadata_stage(int32_t stage);
#define TALOS_STAGE(n) talos_metadata_stage(n)
#else
#define TALOS_STAGE(n) ((void)0)
#endif

// Matches Surface in screen.rs. The caller supplies a checked AX rectangle.
typedef struct {
    int32_t pid, x, y;
    uint32_t width, height, window, display, scale;
} Surface;

static CGRect bounds(Surface s) {
    return CGRectMake(s.x, s.y, s.width, s.height);
}

// CGWindowListCopyWindowInfo returns borrowed CF values in a retained
// array. Do not send Objective-C messages to unvalidated metadata.
static bool number(CFDictionaryRef entry, CFStringRef key, CFNumberType type, void *out) {
    CFTypeRef value = CFDictionaryGetValue(entry, key);
    return value && CFGetTypeID(value) == CFNumberGetTypeID() &&
        (type == kCFNumberDoubleType || !CFNumberIsFloatType(value)) &&
        CFNumberGetValue(value, type, out);
}

// Only the separate qualification build interprets rejection categories.
// The helper treats every nonzero result as failure. Never export window data.
enum TalosSelection {
    TalosSelected = 0, TalosAccess, TalosDisplay, TalosMode, TalosMetadata, TalosAmbiguous,
    TalosGeometry, TalosIdentity, TalosOpacity, TalosSharing, TalosCovered, TalosMissing,
#ifdef TALOS_APPKIT_METADATA
    TalosOwnLayer, TalosZeroAlpha, TalosContainingLayer, TalosPartialLayer, TalosContainingPeer,
#endif
};

#ifdef TALOS_APPKIT_METADATA
// Only the ignored metadata test sees these categories. A layer value
// cannot authenticate an owner. A window alpha cannot prove visibility.
// Preserve the original refusal even if the second sample has changed.
static void describe_layer(int32_t layer, double alpha, CGRect frame, Surface s) {
    if (layer == kCGCursorWindowLevel) TALOS_STAGE(20);
    else if (layer > kCGMaximumWindowLevel) TALOS_STAGE(21);
    else if (layer == kCGOverlayWindowLevel) TALOS_STAGE(22);
    else if (layer == kCGScreenSaverWindowLevel) TALOS_STAGE(23);
    else if (layer == kCGMaximumWindowLevel) TALOS_STAGE(39);
    else if (layer == kCGAssistiveTechHighWindowLevel) TALOS_STAGE(40);
    else if (layer > kCGScreenSaverWindowLevel) TALOS_STAGE(24);
    else if (layer == kCGDockWindowLevel) TALOS_STAGE(25);
    else if (layer == kCGMainMenuWindowLevel) TALOS_STAGE(26);
    else if (layer == kCGStatusWindowLevel) TALOS_STAGE(27);
    else if (layer > kCGMainMenuWindowLevel) TALOS_STAGE(28);
    else if (layer < kCGNormalWindowLevel) TALOS_STAGE(29);
    else TALOS_STAGE(30);

    if (alpha == 1) TALOS_STAGE(31);
    else if (alpha > 0 && alpha < 1) TALOS_STAGE(32);
    else TALOS_STAGE(33);

    if (s.display && CGRectEqualToRect(CGDisplayBounds(s.display), frame)) TALOS_STAGE(34);
    else TALOS_STAGE(35);
}
#endif

static enum TalosSelection select_window(CFArrayRef rows, Surface s, CGWindowID *result) {
    if (!rows || CFGetTypeID(rows) != CFArrayGetTypeID()) return TalosMetadata;
    CFIndex count = CFArrayGetCount(rows);
    if (count < 1 || count > 1024) return TalosMetadata;
    CGRect target = bounds(s);
    CGWindowID found = 0;
    for (CFIndex i = 0; i < count; i++) {
        CFDictionaryRef item = CFArrayGetValueAtIndex(rows, i);
        if (!item || CFGetTypeID(item) != CFDictionaryGetTypeID()) return TalosMetadata;
        int32_t pid, layer;
        CFDictionaryRef frame = CFDictionaryGetValue(item, kCGWindowBounds);
        CGRect r;
        if (!number(item, kCGWindowOwnerPID, kCFNumberSInt32Type, &pid) ||
            !number(item, kCGWindowLayer, kCFNumberSInt32Type, &layer) ||
            !frame || CFGetTypeID(frame) != CFDictionaryGetTypeID() ||
            !CGRectMakeWithDictionaryRepresentation(frame, &r) ||
            !isfinite(r.origin.x) || !isfinite(r.origin.y) ||
            !isfinite(r.size.width) || !isfinite(r.size.height)) return TalosMetadata;
        if (pid == s.pid && layer == 0) {
            double alpha;
            int32_t sharing;
            int64_t ident;
            if (found) return TalosAmbiguous;
            if (!CGRectEqualToRect(target, r)) return TalosGeometry;
            if (!number(item, kCGWindowNumber, kCFNumberSInt64Type, &ident) ||
                ident <= 0 || ident > UINT32_MAX) return TalosIdentity;
            if (!number(item, kCGWindowAlpha, kCFNumberDoubleType, &alpha) || alpha != 1)
                return TalosOpacity;
            if (!number(item, kCGWindowSharingState, kCFNumberSInt32Type, &sharing) ||
                (sharing != kCGWindowSharingReadOnly && sharing != kCGWindowSharingReadWrite))
                return TalosSharing;
            found = (CGWindowID)ident;
        } else if (!found && CGRectIntersectsRect(target, r)) {
#ifdef TALOS_APPKIT_METADATA
            // Classify only the first refusal in the isolated metadata
            // probe. No row, identity, coordinate or free text escapes.
            if (pid == s.pid) return TalosOwnLayer;
            double opacity;
            if (!number(item, kCGWindowAlpha, kCFNumberDoubleType, &opacity)) opacity = NAN;
            if (opacity == 0) return TalosZeroAlpha;
            bool contains = CGRectContainsRect(r, target);
            if (layer != 0) {
                if (!contains) return TalosPartialLayer;
                describe_layer(layer, opacity, r, s);
                return TalosContainingLayer;
            }
            if (contains) return TalosContainingPeer;
#endif
            return TalosCovered;
        }
    }
    if (!found) return TalosMissing;
    *result = found;
    return TalosSelected;
}

// A command-line client can reach the rectangle query before the display
// service has initialized. Prime it after permission preflight. The main
// display is never a fallback or a constraint on the selected AX window.
static CGDirectDisplayID target_display(CGRect target) {
    TALOS_STAGE(19);
    if (CGMainDisplayID() == kCGNullDirectDisplay) return kCGNullDirectDisplay;
    uint32_t count = 0;
    CGDirectDisplayID displays[2] = {0};
    TALOS_STAGE(3);
    if (CGGetDisplaysWithRect(target, 2, displays, &count) != kCGErrorSuccess ||
        count != 1) return kCGNullDirectDisplay;
    return displays[0];
}

// Do not use titles, application names, client-supplied IDs or private AX
// attributes. Reject overlaps *above* the target, ambiguous ownership and
// placement across displays. Read metadata only after local authorization.
int32_t talos_surface(Surface *s) {
    TALOS_STAGE(1);
    @autoreleasepool {
        TALOS_STAGE(2);
        if (!CGPreflightScreenCaptureAccess()) return TalosAccess;
        CGRect target = bounds(*s);
        CGDirectDisplayID display = target_display(target);
        if (display == kCGNullDirectDisplay) return TalosDisplay;
        TALOS_STAGE(4);
        if (!CGRectContainsRect(CGDisplayBounds(display), target)) return TalosDisplay;
        TALOS_STAGE(5);
        if (CGDisplayIsInMirrorSet(display)) return TalosDisplay;
        TALOS_STAGE(6);
        CGDisplayModeRef mode = CGDisplayCopyDisplayMode(display);
        if (!mode) return TalosMode;
        TALOS_STAGE(7);
        size_t w = CGDisplayModeGetWidth(mode), h = CGDisplayModeGetHeight(mode);
        TALOS_STAGE(8);
        size_t pw = CGDisplayModeGetPixelWidth(mode), ph = CGDisplayModeGetPixelHeight(mode);
        TALOS_STAGE(9);
        CGDisplayModeRelease(mode);
        if (!w || !h || pw % w || ph % h || pw / w != ph / h ||
            (pw / w != 1 && pw / w != 2)) return TalosMode;
        TALOS_STAGE(10);
        CFArrayRef rows = CGWindowListCopyWindowInfo(
            kCGWindowListOptionOnScreenOnly, kCGNullWindowID);
        if (!rows) return TalosMetadata;
        CGWindowID found = 0;
        TALOS_STAGE(11);
#ifdef TALOS_APPKIT_METADATA
        Surface query = *s;
        query.display = display;
        enum TalosSelection status = select_window(rows, query, &found);
#else
        enum TalosSelection status = select_window(rows, *s, &found);
#endif
        TALOS_STAGE(12);
        CFRelease(rows);
#ifdef TALOS_APPKIT_METADATA
        // Compare the same strict selector with the public desktop
        // exclusion. Discard the result. There is no capture or fallback.
        if (status == TalosContainingLayer && CGPreflightScreenCaptureAccess()) {
            CFArrayRef sample = CGWindowListCopyWindowInfo(
                kCGWindowListOptionOnScreenOnly | kCGWindowListExcludeDesktopElements,
                kCGNullWindowID);
            CGWindowID unused = 0;
            enum TalosSelection filtered = select_window(sample, query, &unused);
            if (sample) CFRelease(sample);
            if (filtered == TalosSelected) TALOS_STAGE(36);
            else if (filtered == TalosContainingLayer) TALOS_STAGE(37);
            else TALOS_STAGE(38);
        }
#endif
        if (status != TalosSelected) return status;
        TALOS_STAGE(13);
        if (!CGPreflightScreenCaptureAccess()) return TalosAccess;
        s->window = found;
        s->display = display;
        s->scale = (uint32_t)(pw / w);
        TALOS_STAGE(14);
        return TalosSelected;
    }
}

static bool current(Surface s) {
    Surface checked = s;
    return talos_surface(&checked) == TalosSelected && s.window == checked.window &&
        s.display == checked.display && s.scale == checked.scale;
}

// A callback can outlive the timeout. Capture only ARC-owned objects, never
// the caller's storage or any Rust references. Do not start capture here.
void *talos_prepare(Surface s) {
    @autoreleasepool {
        if (!current(s)) return NULL;
        TALOS_STAGE(15);
        dispatch_semaphore_t done = dispatch_semaphore_create(0);
        __block SCShareableContent *items = nil;
        [SCShareableContent getShareableContentExcludingDesktopWindows:YES
            onScreenWindowsOnly:YES completionHandler:^(SCShareableContent *content, NSError *error) {
                if (!error) items = content;
                dispatch_semaphore_signal(done);
            }];
        if (dispatch_semaphore_wait(done, dispatch_time(DISPATCH_TIME_NOW, 2 * NSEC_PER_SEC)) ||
            !items || items.windows.count > 1024) return NULL;
        TALOS_STAGE(16);
        SCWindow *window = nil;
        for (SCWindow *w in items.windows) {
            if (w.windowID != s.window) continue;
            if (window || w.owningApplication.processID != s.pid || !w.isOnScreen ||
                w.windowLayer != 0 || !CGRectEqualToRect(w.frame, bounds(s))) return NULL;
            window = w;
        }
        if (!window || !current(s)) return NULL;
        TALOS_STAGE(17);
        SCContentFilter *filter = [[SCContentFilter alloc] initWithDesktopIndependentWindow:window];
        TALOS_STAGE(18);
        if (!filter || filter.pointPixelScale != s.scale ||
            !CGSizeEqualToSize(filter.contentRect.size, bounds(s).size)) return NULL;
        return (__bridge_retained void *)filter;
    }
}

void talos_drop_filter(void *owned) {
    @autoreleasepool { (void)CFBridgingRelease(owned); }
}

// Only a CPU-side conversion. Copy the exact source extent into the
// caller's buffer without resampling or changing the order of the rows.
static bool draw_rgba(CGImageRef image, size_t w, size_t h, uint8_t *rgba, size_t length) {
    if (!image || !rgba || !w || !h || w > 2048 || h > 2048 || length != 4*w*h)
        return false;
    if (CGImageGetWidth(image) != w || CGImageGetHeight(image) != h) return false;
    CGColorSpaceRef space = CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
    if (!space) return false;
    CGContextRef canvas = CGBitmapContextCreate(rgba, w, h, 8, 4*w, space,
        (CGBitmapInfo)kCGImageAlphaPremultipliedLast | kCGBitmapByteOrder32Big);
    CGColorSpaceRelease(space);
    if (!canvas) return false;
    CGContextSetBlendMode(canvas, kCGBlendModeCopy);
    CGContextDrawImage(canvas, CGRectMake(0, 0, w, h), image);
    CGContextRelease(canvas);
    return true;
}

// Capture one image and synchronously draw into a caller-owned RGBA buffer.
// ScreenCaptureKit never receives the buffer, even on timeout or late error.
bool talos_pixels(void *owned, Surface s, uint8_t *rgba, size_t length,
                  bool (*authorized)(const void *), const void *context) {
    @autoreleasepool {
        size_t w = (size_t)s.width * s.scale, h = (size_t)s.height * s.scale;
        if (!owned || !rgba || !w || !h || w > 2048 || h > 2048 || length != 4*w*h)
            return false;
        SCContentFilter *filter = (__bridge SCContentFilter *)owned;
        SCStreamConfiguration *config = [SCStreamConfiguration new];
        config.width = w;
        config.height = h;
        config.showsCursor = NO;
        config.includeChildWindows = NO;
        config.ignoreShadowsSingleWindow = YES;
        config.scalesToFit = NO;
        dispatch_semaphore_t done = dispatch_semaphore_create(0);
        __block id retained = nil;
        // Run the borrowed predicate on this thread after the last native
        // preflight. No completion handler may capture it or its context.
        if (!current(s) || !authorized(context)) return false;
        [SCScreenshotManager captureImageWithFilter:filter configuration:config
            completionHandler:^(CGImageRef image, NSError *error) {
                if (!error && image) retained = (__bridge id)image;
                dispatch_semaphore_signal(done);
            }];
        if (dispatch_semaphore_wait(done, dispatch_time(DISPATCH_TIME_NOW, 2 * NSEC_PER_SEC)) ||
            !retained || !current(s)) return false;
        CGImageRef image = (__bridge CGImageRef)retained;
        return draw_rgba(image, w, h, rgba, length) && current(s);
    }
}
