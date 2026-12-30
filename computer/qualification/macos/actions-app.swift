// Disposable target for the explicit macOS action profile. The driver
// communicates only over private pipes. This application never calls AX.
import AppKit
import Darwin
import Foundation

let initial = "initial"
let replacement = "目标✓"
let sentinel = "unchanged"

func event(_ value: String) {
    print(value)
    fflush(stdout)
}

func valid(_ clicks: Int, _ edits: Int, _ guards: Int, _ actual: String, _ intact: Bool) -> Bool {
    (0...1).contains(clicks) && (0...1).contains(edits) && guards == 0 && intact
        && actual == (edits == 1 ? replacement : initial)
}

final class Field: NSTextField {
    var writes = 0
    var announce = false

    override func setAccessibilityValue(_ value: Any?) {
        writes += 1
        guard isEnabled, isEditable, let text = value as? String else { return }
        stringValue = text
        if announce { event("REPLACED \(writes)") }
    }
}

final class ProtectedField: NSSecureTextField {
    var writes = 0

    override func setAccessibilityValue(_ value: Any?) {
        writes += 1
    }
}

@MainActor final class Scene: NSObject {
    let window = NSWindow(contentRect: NSRect(x: 100, y: 100, width: 500, height: 300),
                          styleMask: [.titled], backing: .buffered, defer: false)
    var button = NSButton(title: "待办", target: nil, action: nil)
    let neighbor = NSButton(title: "Other", target: nil, action: nil)
    let disabled = NSButton(title: "Disabled", target: nil, action: nil)
    let field = Field(frame: NSRect(x: 30, y: 180, width: 350, height: 24))
    let readOnly = NSTextField(frame: NSRect(x: 30, y: 125, width: 350, height: 24))
    let secret = ProtectedField(frame: NSRect(x: 30, y: 70, width: 350, height: 24))
    var second: NSWindow?
    var clicks = 0
    var guards = 0
    var ready = false

    override init() {
        super.init()
        window.title = "Talos isolated actions"
        window.isReleasedWhenClosed = false
        button.target = self
        button.action = #selector(invoke)
        for item in [neighbor, disabled] {
            item.target = self
            item.action = #selector(unexpected)
        }
        disabled.isEnabled = false
        for (index, item) in [button, neighbor, disabled].enumerated() {
            item.frame = NSRect(x: 20 + 155 * CGFloat(index), y: 225, width: 135, height: 38)
            window.contentView?.addSubview(item)
        }
        field.stringValue = initial
        field.announce = true
        readOnly.isEditable = false
        readOnly.stringValue = sentinel
        secret.stringValue = sentinel
        for item in [field as NSTextField, readOnly, secret] {
            window.contentView?.addSubview(item)
        }
        window.center()
        window.initialFirstResponder = field
    }

    @objc func invoke() {
        clicks += 1
        button.title = "已选择"
        event("INVOKED \(clicks)")
    }

    @objc func unexpected() {
        guards += 1
        event("GUARD")
    }

    func waitUntilReady() {
        if NSApp.isActive && window.isKeyWindow && window.isMainWindow && window.isVisible {
            ready = true
            event("READY \(getpid())")
            return
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.05) { self.waitUntilReady() }
    }

    func command(_ op: String) {
        guard ready else { exit(1) }
        switch op {
        case "rename":
            button.title = "Different"
        case "duplicate":
            neighbor.title = button.title
        case "disable":
            button.isEnabled = false
        case "move":
            var origin = button.frame.origin
            origin.y -= 12
            button.setFrameOrigin(origin)
        case "replace":
            let next = NSButton(title: button.title, target: self, action: #selector(unexpected))
            next.frame = button.frame
            window.contentView?.replaceSubview(button, with: next)
            button = next
        case "hide":
            button.isHidden = true
        case "dialog":
            let dialog = NSWindow(contentRect: NSRect(x: 130, y: 140, width: 250, height: 120),
                                  styleMask: [.titled], backing: .buffered, defer: false)
            dialog.title = "Talos guard"
            second = dialog
            dialog.makeKeyAndOrderFront(nil)
            guard dialog.isVisible && dialog.isKeyWindow else { exit(1) }
        case "finish":
            let intact = readOnly.stringValue == sentinel && secret.stringValue == sentinel
            guard valid(clicks, field.writes, guards + secret.writes, field.stringValue, intact)
                else { exit(1) }
            event("READBACK \(clicks) \(field.writes) 0")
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
        DispatchQueue.main.async { self.waitUntilReady() }
        // One line at a time from the private test controller. No GUI thread
        // ever waits on I/O from the helper under test.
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
    guard valid(0, 0, 0, initial, true), valid(1, 1, 0, replacement, true),
          !valid(1, 1, 1, replacement, true), !valid(2, 1, 0, replacement, true),
          !valid(1, 2, 0, replacement, true), !valid(1, 0, 0, replacement, true),
          !valid(1, 1, 0, initial, true), !valid(0, 0, 0, initial, false)
    else { exit(1) }
case ["--isolated"]:
    MainActor.assumeIsolated {
        let app = NSApplication.shared
        app.setActivationPolicy(.regular)
        let scene = Scene()
        scene.run()
    }
default:
    exit(2)
}
