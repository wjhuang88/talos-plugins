// One disposable AppKit target. No AX client, event synthesis, screen
// inspection, external application or system setting. Private pipes only.
#import <AppKit/AppKit.h>
#import "TalosPairButton.h"
#include <math.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <unistd.h>

static unsigned clicks, guards, presses, releases, edits, shifts;
static BOOL ignoreRelease, wrongReceipt, ignoreScroll, sample;
static NSString *held;

static int content(NSString *value) {
    if ([value isEqual:@"LR"]) return 0;
    if ([value isEqual:@"L中文🦀R"]) return 1;
    if ([value isEqual:@"目标✓"]) return 2;
    if (sample && [value isEqual:@"L中文✓R"]) return 3;
    return -1;
}

@interface TalosTestMarker : TalosPairButton
@property(nonatomic) BOOL neighbor;
@end

@implementation TalosTestMarker
- (void)drawRect:(NSRect)dirty {
    (void)dirty;
    [(self.neighbor ? NSColor.greenColor : NSColor.blueColor) setFill];
    NSRectFill(self.bounds);
    [NSColor.whiteColor setFill];
    NSRectFill(NSMakeRect(12, 12, 12, 12));
    [self.title drawAtPoint:NSMakePoint(48, 16)
             withAttributes:@{NSForegroundColorAttributeName: NSColor.whiteColor}];
}

- (BOOL)talosKey:(NSString *)key down:(BOOL)down {
    if (self.neighbor || self.window.firstResponder != self ||
        (down ? held != nil : ![held isEqual:key])) {
        ++guards;
        return NO;
    }
    held = down ? key : nil;
    printf("%s %s %u\n", down ? "DOWN" : "UP", key.UTF8String, down ? ++presses : ++releases);
    return down || !ignoreRelease;
}

- (void)keyUp:(NSEvent *)event {
    [super keyUp:event];
    if (wrongReceipt) self.accessibilityIdentifier = @"talos-key.receipt-1-left-544b000000000001";
}
@end

// A single numeric scrollbar. The visible thumb location is derived from
// the same bounded value the application reads back on exit.
@interface TalosTestBar : NSView
@property(nonatomic) NSInteger position;
@end

@implementation TalosTestBar
- (BOOL)isAccessibilityElement { return YES; }
- (BOOL)isAccessibilityEnabled { return YES; }
- (NSString *)accessibilityRole { return NSAccessibilityScrollBarRole; }
- (NSAccessibilityOrientation)accessibilityOrientation {
    return sample ? NSAccessibilityOrientationVertical : NSAccessibilityOrientationHorizontal;
}
- (id)accessibilityMinValue { return @0; }
- (id)accessibilityMaxValue { return @10; }
- (id)accessibilityValue { return @(self.position); }
- (BOOL)isAccessibilitySelectorAllowed:(SEL)selector {
    return selector == @selector(setAccessibilityValue:) || [super isAccessibilitySelectorAllowed:selector];
}
- (void)setAccessibilityValue:(id)value {
    if (![value isKindOfClass:NSNumber.class] || [value doubleValue] != [value integerValue] ||
        [value integerValue] < 0 || [value integerValue] > 10) {
        ++guards;
        return;
    }
    ++shifts;
    if (ignoreScroll) return;
    self.position = [value integerValue];
    self.needsDisplay = YES;
}

// AXValueIncrement has no corresponding NSAccessibilityProtocol accessor.
// Publish that one public attribute via AppKit's attribute interface.
#pragma clang diagnostic push
#pragma clang diagnostic ignored "-Wdeprecated-declarations"
- (NSArray *)accessibilityAttributeNames {
    return [[super accessibilityAttributeNames] arrayByAddingObject:@"AXValueIncrement"];
}
- (id)accessibilityAttributeValue:(NSString *)name {
    return [name isEqual:@"AXValueIncrement"] ? @1 : [super accessibilityAttributeValue:name];
}
#pragma clang diagnostic pop

- (void)drawRect:(NSRect)dirty {
    (void)dirty;
    [NSColor.blackColor setFill];
    NSRectFill(self.bounds);
    [NSColor.whiteColor setFill];
    NSRectFill(sample ? NSMakeRect(8, 44 - self.position * 4, 16, 8)
                      : NSMakeRect(8 + self.position * 30, 8, 28, 16));
}
@end

@interface TalosTestEditor : NSTextField
@end
@implementation TalosTestEditor
- (void)setAccessibilityValue:(id)value {
    if (![value isKindOfClass:NSString.class] || !self.isEditable || self.currentEditor) {
        ++guards;
        return;
    }
    self.stringValue = value;
    ++edits;
}
- (BOOL)isAccessibilitySelectorAllowed:(SEL)selector {
    if (selector == @selector(setAccessibilitySelectedText:))
        return self.isEditable && self.currentEditor != nil;
    return selector == @selector(setAccessibilityValue:) || [super isAccessibilitySelectorAllowed:selector];
}
- (void)setAccessibilitySelectedText:(NSString *)text {
    NSText *editor = self.currentEditor;
    if (!self.isEditable || !editor || !text || editor.selectedRange.length ||
        editor.selectedRange.location > editor.string.length) {
        ++guards;
        return;
    }
    NSRange caret = editor.selectedRange;
    [editor replaceCharactersInRange:caret withString:text];
    editor.selectedRange = NSMakeRange(caret.location + text.length, 0);
    ++edits;
}
@end

@interface TalosTestFixture : NSObject <NSApplicationDelegate>
@end

@implementation TalosTestFixture {
    NSWindow *_window;
    TalosTestMarker *_button, *_neighbor;
    TalosTestEditor *_field;
    TalosTestBar *_bar;
    NSRect _frame;
    NSInteger _number;
    CGFloat _scale;
    unsigned _samples;
    BOOL _ready;
}

- (void)clicked:(id)sender {
    if (sender != _button) {
        ++guards;
        puts("GUARD");
    } else {
        printf("INVOKED %u\n", ++clicks);
    }
}

- (void)command:(NSString *)op {
    if (!_ready) exit(1);
    if ([op hasPrefix:@"check-"]) {
        static unsigned stage;
        NSArray *steps = @[@"check-scroll", @"check-click", @"check-press_key", @"check-type_text"];
        if (!sample || stage >= steps.count || ![op isEqual:steps[stage]]) exit(1);
        ++stage;
        if (!sample || !NSApp.isActive || !_window.isKeyWindow || guards || held ||
            shifts != 1 || _bar.position != 6 || clicks != (unsigned)(stage >= 2) ||
            presses != (unsigned)(stage >= 3) || releases != presses || edits != (unsigned)(stage == 4)) exit(1);
        if (stage == 4) {
            NSText *editor = _field.currentEditor;
            if (!editor || content(editor.string) != 3 ||
                !NSEqualRanges(editor.selectedRange, NSMakeRange(4, 0))) exit(1);
        } else if (_window.firstResponder != _button || content(_field.stringValue) != 0) exit(1);
    } else if ([op isEqual:@"finish"]) {
        NSString *value = _field.currentEditor ? _field.currentEditor.string : _field.stringValue;
        int text = content(value);
        printf("READBACK %u %u %u %u %ld %u %u %d\n", clicks, guards, edits, shifts,
               (long)_bar.position, presses, releases, text);
        exit(guards || held || clicks > 2 || presses != releases || edits > 1 || shifts > 1 || text < 0);
    } else if ([op isEqual:@"edit"]) {
        if (![_window makeFirstResponder:_field] || !_field.currentEditor) exit(1);
        _field.currentEditor.selectedRange = NSMakeRange(1, 0);
    } else if ([op isEqual:@"select"] || [op isEqual:@"move"]) {
        if (!_field.currentEditor) exit(1);
        _field.currentEditor.selectedRange = [op isEqual:@"select"] ? NSMakeRange(1, 1) : NSMakeRange(2, 0);
    } else if ([op isEqual:@"focus"]) {
        if (![_window makeFirstResponder:_neighbor]) exit(1);
    } else if ([op isEqual:@"plain"]) {
        _button.accessibilityIdentifier = nil;
    } else if ([op isEqual:@"range"]) {
        _bar.position = 1;
        _bar.needsDisplay = YES;
    } else if ([op isEqual:@"ignore-scroll"]) {
        ignoreScroll = YES;
    } else if ([op isEqual:@"ignore-up"]) {
        ignoreRelease = YES;
    } else if ([op isEqual:@"wrong-key"]) {
        wrongReceipt = YES;
    } else {
        exit(2);
    }
    [_window displayIfNeeded];
    printf("CHANGED %s\n", op.UTF8String);
}

- (void)announce {
    if (_ready || NSApp.activationPolicy != NSApplicationActivationPolicyAccessory ||
        _window.level != NSNormalWindowLevel) exit(1);
    if (!NSApp.isActive || !_window.isMainWindow || !_window.isKeyWindow || !_window.isVisible ||
        !(_window.occlusionState & NSWindowOcclusionStateVisible)) {
        if (_samples) exit(1);
    } else {
        if (!_samples) {
            if (![_window makeFirstResponder:_button]) exit(1);
            [_window displayIfNeeded];
            _number = _window.windowNumber;
            _frame = _window.frame;
            _scale = _window.backingScaleFactor;
        }
        if (_number <= 0 || _window.windowNumber != _number || !NSEqualRects(_frame, _window.frame) ||
            !NSEqualRects(NSIntegralRect(_frame), _frame) || _frame.size.width != 400 ||
            _frame.size.height < 210 || _frame.size.height > 260 || _window.firstResponder != _button ||
            !(_scale == 1 || _scale == 2) || _scale != _window.backingScaleFactor) exit(1);
        if (++_samples == 6) {
            _ready = YES;
            printf("READY %d 400 %d %d\n", getpid(), (int)_frame.size.height, (int)_scale);
            return;
        }
    }
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW, NSEC_PER_SEC / 10),
                   dispatch_get_main_queue(), ^{ [self announce]; });
}

- (void)applicationDidFinishLaunching:(NSNotification *)note {
    (void)note;
    _window = [[NSWindow alloc] initWithContentRect:NSMakeRect(0, 0, 400, 210)
        styleMask:NSWindowStyleMaskTitled backing:NSBackingStoreBuffered defer:NO];
    _window.titleVisibility = NSWindowTitleHidden;
    _window.animationBehavior = NSWindowAnimationBehaviorNone;
    _window.opaque = YES;
    _window.backgroundColor = NSColor.redColor;
    _button = [[TalosTestMarker alloc] initWithFrame:NSMakeRect(24, 126, 136, 48)];
    _neighbor = [[TalosTestMarker alloc] initWithFrame:NSMakeRect(220, 126, 136, 48)];
    _neighbor.neighbor = YES;
    _neighbor.accessibilityIdentifier = nil;
    _button.title = @"Open";
    _neighbor.title = @"Other";
    for (TalosTestMarker *item in @[_button, _neighbor]) {
        item.bordered = NO;
        item.target = self;
        item.action = @selector(clicked:);
        [_window.contentView addSubview:item];
    }
    _bar = [[TalosTestBar alloc] initWithFrame:sample ? NSMakeRect(184, 64, 32, 56)
                                                     : NSMakeRect(24, 78, 352, 32)];
    _bar.position = 5;
    _field = [[TalosTestEditor alloc] initWithFrame:NSMakeRect(24, 24, 352, 32)];
    _field.stringValue = @"LR";
    _field.editable = YES;
    _field.bezeled = NO;
    _field.bordered = NO;
    [_window.contentView addSubview:_bar];
    [_window.contentView addSubview:_field];
    _window.initialFirstResponder = _button;
    NSRect visible = NSScreen.screens.firstObject.visibleFrame;
    NSRect target = _window.frame;
    target.origin = NSMakePoint(ceil(NSMinX(visible) + 24), floor(NSMaxY(visible) - target.size.height - 32));
    if (!NSContainsRect(visible, target) ||
        NSPointInRect(NSMakePoint(NSMidX(visible), NSMidY(visible)), target)) exit(1);
    [_window setFrameOrigin:target.origin];
    [_window makeKeyAndOrderFront:nil];
    [NSApp activate];
    [self announce];
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 5 * NSEC_PER_SEC),
                   dispatch_get_main_queue(), ^{ if (!self->_ready) exit(1); });
    dispatch_async(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED, 0), ^{
        char buf[32];
        while (fgets(buf, sizeof(buf), stdin)) {
            @autoreleasepool {
                NSString *op = [[NSString stringWithUTF8String:buf]
                    stringByTrimmingCharactersInSet:NSCharacterSet.newlineCharacterSet];
                dispatch_async(dispatch_get_main_queue(), ^{ [self command:op]; });
            }
        }
        dispatch_async(dispatch_get_main_queue(), ^{ exit(1); });
    });
}
@end

int main(int argc, char **argv) {
    @autoreleasepool {
        if (argc != 2) return 2;
        if (!strcmp(argv[1], "--check")) {
            sample = YES;
            unsigned count = 0;
            for (unsigned code = 0; code <= UINT16_MAX; ++code) {
                if (TalosKeyName(code)) ++count;
            }
            return !(count == 8 && [TalosKeyName(36) isEqual:@"enter"] &&
                     [TalosKeyName(126) isEqual:@"up"] && !TalosKeyName(0) &&
                     content(@"LR") == 0 && content(@"L中文🦀R") == 1 &&
                     content(@"目标✓") == 2 && content(@"L中文✓R") == 3 && content(@"L中文R") == -1);
        }
        sample = !strcmp(argv[1], "--isolated-sample");
        if ((!sample && strcmp(argv[1], "--isolated")) || !getuid() || getuid() != geteuid() ||
            getenv("CI") || getenv("GITHUB_ACTIONS")) return 77;
        setvbuf(stdout, NULL, _IONBF, 0);
        alarm(65);
        NSApplication *app = NSApplication.sharedApplication;
        if (![app setActivationPolicy:NSApplicationActivationPolicyAccessory]) return 1;
        __attribute__((objc_precise_lifetime)) TalosTestFixture *scene = [TalosTestFixture new];
        app.delegate = scene;
        [app run];
    }
    return 1;
}
