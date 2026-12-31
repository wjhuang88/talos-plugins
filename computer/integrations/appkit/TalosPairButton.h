#import <AppKit/AppKit.h>

// Application-side opt-in. Subclass and handle the eight tokens in
// talosKey:down:. Neither the button nor the receipt grants permission.
@interface TalosPairButton : NSButton
- (BOOL)talosKey:(NSString *)key down:(BOOL)down;
@end

NSString *TalosKeyName(unsigned short code);
