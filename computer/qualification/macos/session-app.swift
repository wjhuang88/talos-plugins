// Disposable AppKit target. Never launches the helper or contacts another process.
import AppKit
import Darwin
import Foundation

let expectedValue = "目标✓"
let initialValue = "initial"
let sentinel = "unchanged"

let mutations = ["move", "replace", "destroy"]

func matches(_ mode: String, _ value: String, _ count: Int, _ intact: Bool, _ mutated: Bool = false) -> Bool {
    guard intact && mutations.contains(mode) == mutated else { return false }
    if mode == "refuse" || mutations.contains(mode) { return count == 0 && value == initialValue }
    return (mode == "deliver" || mode == "delay") && count == 1 && value == expectedValue
}

struct DelayReview {
    private(set) var confirmed = false

    mutating func confirm(visible: Bool, valid: Bool) -> Bool {
        guard !confirmed, visible, valid else { return false }
        confirmed = true
        return true
    }

    func canFinish(visible: Bool, valid: Bool) -> Bool {
        confirmed && visible && valid
    }
}

final class ObservedField: NSTextField {
    var writes = 0
    var delay = false

    override func setAccessibilityValue(_ value: Any?) {
        writes += 1
        guard isEnabled, isEditable, let text = value as? String else { return }
        stringValue = text
        print("TARGET AX setters=\(writes) expected=\(stringValue == expectedValue)")
        fflush(stdout)
        if delay && writes == 1 { Thread.sleep(forTimeInterval: 20) }
    }
}

@MainActor final class Fixture: NSObject {
    let mode: String
    let target: NSWindow
    let guardWindow: NSWindow
    let field = ObservedField(frame: NSRect(x: 20, y: 120, width: 350, height: 24))
    let disabled = NSTextField(frame: NSRect(x: 20, y: 80, width: 350, height: 24))
    let secure = NSSecureTextField(frame: NSRect(x: 20, y: 120, width: 350, height: 24))
    let readOnly = NSTextField(frame: NSRect(x: 20, y: 85, width: 350, height: 24))
    var review = DelayReview()
    var reviewButton: NSButton?
    var finishButton: NSButton?
    var mutated = false
    var replacement: ObservedField?

    init(_ mode: String) {
        self.mode = mode
        target = NSWindow(contentRect: NSRect(x: 40, y: 160, width: 420, height: 170),
                          styleMask: [.titled], backing: .buffered, defer: false)
        guardWindow = NSWindow(contentRect: NSRect(x: 490, y: 160, width: 420, height: 170),
                               styleMask: [.titled], backing: .buffered, defer: false)
        super.init()
        target.isReleasedWhenClosed = false
        guardWindow.isReleasedWhenClosed = false
        target.title = "Talos test target"
        guardWindow.title = "Talos test guard"
        field.stringValue = initialValue
        field.delay = mode == "delay"
        disabled.isEnabled = false
        readOnly.isEditable = false
        for box in [disabled, secure, readOnly] { box.stringValue = sentinel }
        target.contentView?.addSubview(field)
        target.contentView?.addSubview(disabled)
        guardWindow.contentView?.addSubview(secure)
        guardWindow.contentView?.addSubview(readOnly)
        var actions: [(String, Selector)] = [("Finish", #selector(finish))]
        if mode == "delay" {
            actions.append(("I checked both", #selector(confirmReview)))
            actions.append(("Cannot verify", #selector(cancelReview)))
            let hint = NSTextField(labelWithString: "Check 目标✓, both unchanged fields and the mask.")
            hint.frame = NSRect(x: 10, y: 48, width: 400, height: 22)
            guardWindow.contentView?.addSubview(hint)
        }
        if mutations.contains(mode) { actions.append((mode.uppercased(), #selector(mutate))) }
        for (index, action) in actions.enumerated() {
            let button = NSButton(title: action.0, target: self, action: action.1)
            button.frame = NSRect(x: CGFloat(5 + index * 138), y: 8, width: 135, height: 32)
            if mode == "delay" {
                if action.1 == #selector(finish) { finishButton = button }
                if action.1 == #selector(confirmReview) { reviewButton = button }
                button.isEnabled = action.1 == #selector(cancelReview)
            }
            guardWindow.contentView?.addSubview(button)
        }
    }

    @objc func mutate() {
        guard !mutated else { return }
        switch mode {
        case "move":
            field.removeFromSuperview()
            field.setFrameOrigin(NSPoint(x: 20, y: 48))
            guardWindow.contentView?.addSubview(field)
        case "replace":
            let other = ObservedField(frame: field.frame)
            other.stringValue = initialValue
            field.removeFromSuperview()
            target.contentView?.addSubview(other)
            replacement = other
        case "destroy":
            target.close()
        default:
            exit(1)
        }
        mutated = true
        print("MUTATION \(mode)")
        fflush(stdout)
    }

    // AppKit visibility cannot establish what the operator actually saw.
    var bothVisible: Bool {
        NSApp.isActive && !target.frame.intersects(guardWindow.frame)
            && [target, guardWindow].allSatisfy {
                $0.isVisible && !$0.isMiniaturized && $0.occlusionState.contains(.visible)
                    && $0.screen?.visibleFrame.contains($0.frame) == true
            }
    }

    @objc func cancelReview() {
        print("REVIEW_CANCELLED")
        exit(1)
    }

    @objc func confirmReview() {
        let result = readback()
        guard review.confirm(visible: bothVisible, valid: result.ok) else { cancelReview(); return }
        field.isEditable = false
        reviewButton?.isEnabled = false
        reviewButton?.title = "Checked"
        print("VISUAL_CONFIRMED")
        print("BEFORE_RECOVERY " + result.line)
        fflush(stdout)
    }

    func readback() -> (ok: Bool, line: String) {
        let intact = [disabled, secure, readOnly].allSatisfy { $0.stringValue == sentinel }
            && (replacement == nil || (replacement?.stringValue == initialValue && replacement?.writes == 0))
        let ok = matches(mode, field.stringValue, field.writes, intact, mutated)
        return (ok, "READBACK mode=\(mode) AX setters=\(field.writes) protected=\(intact) mutated=\(mutated) pass=\(ok)")
    }

    @objc func finish() {
        let result = readback()
        if mode == "delay" && !review.canFinish(visible: bothVisible, valid: result.ok) {
            cancelReview()
            return
        }
        print(result.line)
        exit(result.ok ? 0 : 1)
    }

    func show() {
        NSApp.activate(ignoringOtherApps: true)
        target.orderFrontRegardless()
        guardWindow.orderFrontRegardless()
        print("READY pid=\(getpid()) scale=\(target.backingScaleFactor) mode=\(mode)")
        fflush(stdout)
        if mode == "delay" {
            Timer.scheduledTimer(withTimeInterval: 0.2, repeats: true) { _ in
                MainActor.assumeIsolated {
                    let ready = self.bothVisible && self.readback().ok
                    self.reviewButton?.isEnabled = ready && !self.review.confirmed
                    self.finishButton?.isEnabled = ready && self.review.confirmed
                }
            }
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 300) { exit(1) }
    }
}

let args = CommandLine.arguments
if args.count == 2 && args[1] == "--check" {
    let fieldOK = MainActor.assumeIsolated {
        let field = ObservedField(frame: .zero)
        field.stringValue = initialValue
        field.setAccessibilityValue("different" as NSString)
        guard field.stringValue == "different", field.writes == 1 else { return false }
        field.setAccessibilityValue(expectedValue as NSString)
        guard field.stringValue == expectedValue, field.writes == 2 else { return false }
        field.setAccessibilityValue(NSNumber(value: 42))
        field.isEnabled = false
        field.setAccessibilityValue("disabled")
        field.isEnabled = true
        field.isEditable = false
        field.setAccessibilityValue("read-only")
        return field.stringValue == expectedValue && field.writes == 5
    }
    var review = DelayReview()
    guard !review.canFinish(visible: true, valid: true),
          !review.confirm(visible: false, valid: true),
          !review.confirm(visible: true, valid: false),
          review.confirm(visible: true, valid: true),
          !review.confirm(visible: true, valid: true),
          !review.canFinish(visible: false, valid: true),
          !review.canFinish(visible: true, valid: false),
          review.canFinish(visible: true, valid: true) else { exit(1) }
    let ok = fieldOK && matches("refuse", initialValue, 0, true) && matches("deliver", expectedValue, 1, true)
        && matches("delay", expectedValue, 1, true) && !matches("refuse", expectedValue, 1, true)
        && !matches("deliver", expectedValue, 2, true) && !matches("deliver", expectedValue, 1, false)
        && !matches("deliver", initialValue, 1, true)
        && !matches("move", initialValue, 0, true) && matches("replace", initialValue, 0, true, true)
        && !matches("destroy", expectedValue, 1, true, true)
    exit(ok ? 0 : 1)
}
guard args.count == 3, args[1] == "--desktop",
      (["deliver", "refuse", "delay"] + mutations).contains(args[2]) else { exit(2) }
// The command-line entry is on the main thread. Keep the owner and all controls
// on the AppKit actor until the app exits.
MainActor.assumeIsolated {
    let app = NSApplication.shared
    app.setActivationPolicy(.regular)
    let fixture = Fixture(args[2])
    DispatchQueue.main.async { fixture.show() }
    withExtendedLifetime(fixture) { app.run() }
}
