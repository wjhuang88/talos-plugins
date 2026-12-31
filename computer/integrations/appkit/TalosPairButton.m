// An application responder only. No event creation, observation outside
// this responder, posting, focus changes or interaction with other windows.
#import "TalosPairButton.h"
#import <CoreGraphics/CoreGraphics.h>

NSString *TalosKeyName(unsigned short code) {
    switch (code) {
        case 36: return @"enter";
        case 53: return @"escape";
        case 48: return @"tab";
        case 51: return @"backspace";
        case 123: return @"left";
        case 124: return @"right";
        case 126: return @"up";
        case 125: return @"down";
        default: return nil;
    }
}

@implementation TalosPairButton {
    uint32_t _sequence;
    uint64_t _pending;
    unsigned short _code;
    BOOL _handled;
    BOOL _dispatching;
}

- (instancetype)initWithFrame:(NSRect)frame {
    self = [super initWithFrame:frame];
    if (self) {
        self.accessibilityIdentifier = @"talos-key.receipt-0-none-0000000000000000";
    }
    return self;
}

- (BOOL)acceptsFirstResponder { return YES; }

- (BOOL)talosKey:(NSString *)key down:(BOOL)down {
    (void)key;
    (void)down;
    return NO;
}

- (BOOL)eligible {
    NSWindow *target = self.window;
    return NSApp.isActive && target && target.isKeyWindow && target.isMainWindow &&
        target.firstResponder == self && self.isEnabled && !self.isHiddenOrHasHiddenAncestor;
}

- (BOOL)pairEvent:(NSEvent *)event down:(BOOL)down {
    CGEventRef raw = event.CGEvent;
    if (!raw) return NO;
    uint64_t tag = (uint64_t)CGEventGetIntegerValueField(raw, kCGEventSourceUserData);
    // This prefix distinguishes an opt-in pair from ordinary user input.
    // It is correlation metadata, not authentication.
    if ((tag >> 48) != 0x544b) return NO;
    NSString *token = TalosKeyName(event.keyCode);
    if (!token || event.isARepeat || _dispatching || _sequence == UINT32_MAX ||
        (event.modifierFlags & NSEventModifierFlagDeviceIndependentFlagsMask) ||
        event.window != self.window || ![self eligible]) return YES;
    _dispatching = YES;
    if (down && !_pending) {
        _pending = tag;
        _code = event.keyCode;
        _handled = [self talosKey:token down:YES] && [self eligible];
    } else if (!down && _pending == tag && _code == event.keyCode) {
        BOOL released = [self talosKey:token down:NO];
        if (_handled && released && [self eligible]) {
            ++_sequence;
            self.accessibilityIdentifier = [NSString stringWithFormat:
                @"talos-key.receipt-%u-%@-%016llx", _sequence, token, (unsigned long long)tag];
        }
        _pending = 0;
        _handled = NO;
    }
    _dispatching = NO;
    return YES;
}

- (void)keyDown:(NSEvent *)event {
    if (![self pairEvent:event down:YES]) [super keyDown:event];
}

- (void)keyUp:(NSEvent *)event {
    if (![self pairEvent:event down:NO]) [super keyUp:event];
}
@end
