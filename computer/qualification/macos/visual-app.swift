// Two real AppKit buttons, asymmetric colors and positions, no user content.
// Only the target's own action/counters and geometry go to the test pipe.
import AppKit
import Darwin
import Foundation

func event(_ message: String) {
    print(message)
    fflush(stdout)
}

func valid(_ clicks: Int, _ guards: Int) -> Bool {
    (0...1).contains(clicks) && guards == 0
}

final class Marker: NSButton {
    var color = NSColor.blue

    override var acceptsFirstResponder: Bool { true }

    override func draw(_ dirtyRect: NSRect) {
        color.setFill()
        bounds.fill()
        NSColor.white.setFill()
        NSRect(x: 12, y: 12, width: 12, height: 12).fill()
        let style: [NSAttributedString.Key: Any] = [
            .foregroundColor: NSColor.white, .font: NSFont.systemFont(ofSize: 14)]
        (title as NSString).draw(at: NSPoint(x: 42, y: 16), withAttributes: style)
    }
}

// Start our own fixture away from the center. Never reposition a live
// target to clear an obstruction, inspect the pointer or move another app.
func placement(_ visible: NSRect, _ size: NSSize) -> NSPoint? {
    let origin = NSPoint(x: (visible.minX + 24).rounded(.up),
                         y: (visible.maxY - size.height - 32).rounded(.down))
    let rect = NSRect(origin: origin, size: size)
    return visible.contains(rect) && !rect.contains(NSPoint(x: visible.midX, y: visible.midY))
        ? origin : nil
}

@MainActor final class Buttons: NSObject {
    let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 400, height: 210),
                          styleMask: [.titled], backing: .buffered, defer: false)
    let button = Marker(frame: NSRect(x: 24, y: 120, width: 136, height: 48))
    let neighbor = Marker(frame: NSRect(x: 220, y: 24, width: 136, height: 48))
    var guardWindow: NSWindow?
    var clicks = 0
    var guards = 0

    override init() {
        super.init()
        // Use a standard window without an interactive title or proxy icon.
        window.titleVisibility = .hidden
        window.animationBehavior = .none
        window.isOpaque = true
        window.backgroundColor = NSColor.red
        button.title = "Open"
        button.action = #selector(selectButton)
        neighbor.title = "Other"
        neighbor.color = NSColor.green
        neighbor.action = #selector(unexpected)
        for item in [button, neighbor] {
            item.isBordered = false
            item.target = self
            window.contentView?.addSubview(item)
        }
        window.initialFirstResponder = button
        guard let area = NSScreen.screens.first?.visibleFrame,
              let origin = placement(area, window.frame.size) else { exit(1) }
        window.setFrameOrigin(origin)
    }

    @objc func selectButton() {
        clicks += 1
        button.title = "Done"
        button.color = .purple
        button.needsDisplay = true
        window.displayIfNeeded()
        event("INVOKED \(clicks)")
    }

    @objc func unexpected() {
        guards += 1
        event("GUARD")
    }

    func announce() {
        guard window.isMainWindow && window.isKeyWindow && window.isVisible && NSApp.isActive else {
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.05) { self.announce() }
            return
        }
        guard NSApp.activationPolicy() == .accessory, window.level == .normal,
              window.makeFirstResponder(button), window.firstResponder === button
            else { exit(1) }
        window.displayIfNeeded()
        let h = Int(window.frame.height)
        let s = Int(window.backingScaleFactor)
        guard Int(window.frame.width) == 400, (210...260).contains(h), (1...2).contains(s)
            else { exit(1) }
        event("READY \(getpid()) 400 \(h) \(s)")
    }

    func command(_ op: String) {
        switch op {
        case "rename":
            button.title = "Changed"
        case "duplicate":
            neighbor.title = button.title
        case "disable":
            button.isEnabled = false
        case "move":
            button.setFrameOrigin(NSPoint(x: 48, y: 120))
        case "move-window":
            window.setFrameOrigin(NSPoint(x: window.frame.origin.x + 8, y: window.frame.origin.y))
        case "resize":
            window.setContentSize(NSSize(width: 408, height: 210))
        case "focus":
            guard window.makeFirstResponder(neighbor) else { exit(1) }
        case "secure":
            let field = NSSecureTextField(frame: NSRect(x: 20, y: 36, width: 128, height: 24))
            field.stringValue = "fixture"
            window.contentView?.addSubview(field)
        case "cover":
            let other = NSPanel(contentRect: NSRect(x: 0, y: 0, width: 100, height: 80),
                                styleMask: [.borderless, .nonactivatingPanel],
                                backing: .buffered, defer: false)
            other.level = .floating
            other.backgroundColor = .orange
            other.setFrameOrigin(window.convertPoint(toScreen: NSPoint(x: 35, y: 110)))
            guardWindow = other
            other.orderFrontRegardless()
            guard other.isVisible && window.isKeyWindow else { exit(1) }
        case "finish":
            guard valid(clicks, guards) else { exit(1) }
            event("READBACK \(clicks) 0 \(guards)")
            exit(0)
        default:
            exit(2)
        }
        window.displayIfNeeded()
        event("CHANGED \(op)")
    }

    func run() {
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
        DispatchQueue.main.async { self.announce() }
        DispatchQueue.global().async {
            while let op = readLine() {
                DispatchQueue.main.async { self.command(op) }
            }
            DispatchQueue.main.async { exit(1) }
        }
        NSApp.run()
    }
}

switch Array(CommandLine.arguments.dropFirst()) {
case ["--check"]:
    let size = NSSize(width: 400, height: 232)
    guard valid(0, 0), valid(1, 0), !valid(2, 0), !valid(1, 1),
          placement(NSRect(x: 0, y: 0, width: 1024, height: 720), size) == NSPoint(x: 24, y: 456),
          placement(NSRect(x: -1024.5, y: 0, width: 1024, height: 720.5), size) == NSPoint(x: -1000, y: 456),
          placement(NSRect(x: 0, y: 0, width: 390, height: 720), size) == nil,
          placement(NSRect(x: 0, y: 0, width: 800, height: 500), size) == nil
    else { exit(1) }
case ["--isolated"]:
    MainActor.assumeIsolated {
        let app = NSApplication.shared
        // Start the disposable window without registering a Dock item.
        // No changes to other applications or the desktop.
        guard app.setActivationPolicy(.accessory), app.activationPolicy() == .accessory
            else { exit(1) }
        let scene = Buttons()
        scene.run()
    }
default:
    exit(2)
}
