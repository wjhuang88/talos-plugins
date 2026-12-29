// Passive checks of this probe's responsible identity, never another app.
// No AX inventory, permission requests, window enumeration or screen access.
import ApplicationServices
import CoreGraphics
import Darwin

func report(ax: Bool, recording: Bool) -> String {
    "accessibility=\(ax) screen_recording=\(recording)"
}

switch Array(CommandLine.arguments.dropFirst()) {
case ["--check"]:
    guard report(ax: false, recording: false) == "accessibility=false screen_recording=false",
          report(ax: true, recording: false) == "accessibility=true screen_recording=false",
          report(ax: false, recording: true) == "accessibility=false screen_recording=true",
          report(ax: true, recording: true) == "accessibility=true screen_recording=true"
    else { exit(1) }
case ["--isolated-macos"]:
    guard #available(macOS 11.0, *) else { exit(77) }
    let ax = AXIsProcessTrusted()
    let recording = CGPreflightScreenCaptureAccess()
    print(report(ax: ax, recording: recording))
default:
    exit(2)
}
