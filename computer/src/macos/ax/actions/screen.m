// Optional macOS 15+ adapter. ScreenCaptureKit supplies only the selected
// window. No display stream, chooser, permission request, cursor or input.
#import <CoreGraphics/CoreGraphics.h>
#import <Foundation/Foundation.h>
#import <ScreenCaptureKit/ScreenCaptureKit.h>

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

static CGWindowID select_window(CFArrayRef rows, Surface s) {
    if (!rows || CFGetTypeID(rows) != CFArrayGetTypeID()) return 0;
    CFIndex count = CFArrayGetCount(rows);
    if (count < 1 || count > 1024) return 0;
    CGRect target = bounds(s);
    CGWindowID found = 0;
    for (CFIndex i = 0; i < count; i++) {
        CFDictionaryRef item = CFArrayGetValueAtIndex(rows, i);
        if (!item || CFGetTypeID(item) != CFDictionaryGetTypeID()) return 0;
        int32_t pid, layer;
        CFDictionaryRef frame = CFDictionaryGetValue(item, kCGWindowBounds);
        CGRect r;
        if (!number(item, kCGWindowOwnerPID, kCFNumberSInt32Type, &pid) ||
            !number(item, kCGWindowLayer, kCFNumberSInt32Type, &layer) ||
            !frame || CFGetTypeID(frame) != CFDictionaryGetTypeID() ||
            !CGRectMakeWithDictionaryRepresentation(frame, &r) ||
            !isfinite(r.origin.x) || !isfinite(r.origin.y) ||
            !isfinite(r.size.width) || !isfinite(r.size.height)) return 0;
        if (pid == s.pid && layer == 0) {
            double alpha;
            int32_t sharing;
            int64_t ident;
            if (found || !CGRectEqualToRect(target, r) ||
                !number(item, kCGWindowNumber, kCFNumberSInt64Type, &ident) ||
                ident <= 0 || ident > UINT32_MAX ||
                !number(item, kCGWindowAlpha, kCFNumberDoubleType, &alpha) || alpha != 1 ||
                !number(item, kCGWindowSharingState, kCFNumberSInt32Type, &sharing) ||
                (sharing != kCGWindowSharingReadOnly && sharing != kCGWindowSharingReadWrite))
                return 0;
            found = (CGWindowID)ident;
        } else if (!found && CGRectIntersectsRect(target, r)) {
            return 0;
        }
    }
    return found;
}

// Do not use titles, application names, client-supplied IDs or private AX
// attributes. Reject overlaps *above* the target, ambiguous ownership and
// placement across displays. Read metadata only after local authorization.
bool talos_surface(Surface *s) {
    @autoreleasepool {
        if (!CGPreflightScreenCaptureAccess()) return false;
        CGRect target = bounds(*s);
        uint32_t count = 0;
        CGDirectDisplayID displays[2];
        if (CGGetDisplaysWithRect(target, 2, displays, &count) != kCGErrorSuccess ||
            count != 1 || !CGRectContainsRect(CGDisplayBounds(displays[0]), target) ||
            CGDisplayIsInMirrorSet(displays[0])) return false;
        CGDisplayModeRef mode = CGDisplayCopyDisplayMode(displays[0]);
        if (!mode) return false;
        size_t w = CGDisplayModeGetWidth(mode), h = CGDisplayModeGetHeight(mode);
        size_t pw = CGDisplayModeGetPixelWidth(mode), ph = CGDisplayModeGetPixelHeight(mode);
        CGDisplayModeRelease(mode);
        if (!w || !h || pw % w || ph % h || pw / w != ph / h ||
            (pw / w != 1 && pw / w != 2)) return false;
        CFArrayRef rows = CGWindowListCopyWindowInfo(
            kCGWindowListOptionOnScreenOnly, kCGNullWindowID);
        if (!rows) return false;
        CGWindowID found = select_window(rows, *s);
        CFRelease(rows);
        if (!found || !CGPreflightScreenCaptureAccess()) return false;
        s->window = found;
        s->display = displays[0];
        s->scale = (uint32_t)(pw / w);
        return true;
    }
}

static bool current(Surface s) {
    Surface checked = s;
    return talos_surface(&checked) && s.window == checked.window &&
        s.display == checked.display && s.scale == checked.scale;
}

// A callback can outlive the timeout. Capture only ARC-owned objects, never
// the caller's storage or any Rust references. Do not start capture here.
void *talos_prepare(Surface s) {
    @autoreleasepool {
        if (!current(s)) return NULL;
        dispatch_semaphore_t done = dispatch_semaphore_create(0);
        __block SCShareableContent *items = nil;
        [SCShareableContent getShareableContentExcludingDesktopWindows:YES
            onScreenWindowsOnly:YES completionHandler:^(SCShareableContent *content, NSError *error) {
                if (!error) items = content;
                dispatch_semaphore_signal(done);
            }];
        if (dispatch_semaphore_wait(done, dispatch_time(DISPATCH_TIME_NOW, 2 * NSEC_PER_SEC)) ||
            !items || items.windows.count > 1024) return NULL;
        SCWindow *window = nil;
        for (SCWindow *w in items.windows) {
            if (w.windowID != s.window) continue;
            if (window || w.owningApplication.processID != s.pid || !w.isOnScreen ||
                w.windowLayer != 0 || !CGRectEqualToRect(w.frame, bounds(s))) return NULL;
            window = w;
        }
        if (!window || !current(s)) return NULL;
        SCContentFilter *filter = [[SCContentFilter alloc] initWithDesktopIndependentWindow:window];
        if (!filter || filter.pointPixelScale != s.scale ||
            !CGSizeEqualToSize(filter.contentRect.size, bounds(s).size)) return NULL;
        return (__bridge_retained void *)filter;
    }
}

void talos_drop_filter(void *owned) {
    @autoreleasepool { (void)CFBridgingRelease(owned); }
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
        return current(s);
    }
}
