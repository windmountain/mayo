#!/usr/bin/env swift
import AppKit
import CoreImage
import Foundation

_ = NSApplication.shared

let outputDir = CommandLine.arguments.count > 1
    ? CommandLine.arguments[1]
    : FileManager.default.currentDirectoryPath

let sizes: [(String, Int)] = [
    ("icon_16x16.png",      16),
    ("icon_16x16@2x.png",   32),
    ("icon_32x32.png",      32),
    ("icon_32x32@2x.png",   64),
    ("icon_128x128.png",    128),
    ("icon_128x128@2x.png", 256),
    ("icon_256x256.png",    256),
    ("icon_256x256@2x.png", 512),
    ("icon_512x512.png",    512),
    ("icon_512x512@2x.png", 1024),
]

let ciContext = CIContext()

// SF Symbols render as black-on-transparent template images.
// CIColorInvert flips RGB (0→1) while preserving alpha, yielding white-on-transparent.
func whiteTintedSymbol(pointSize: CGFloat) -> NSImage? {
    let config = NSImage.SymbolConfiguration(pointSize: pointSize, weight: .regular)
    guard
        let sym = NSImage(systemSymbolName: "phone.circle", accessibilityDescription: nil),
        let configured = sym.withSymbolConfiguration(config),
        let cgSym = configured.cgImage(forProposedRect: nil, context: nil, hints: nil)
    else { return nil }

    let ci = CIImage(cgImage: cgSym)
    guard
        let inverted = CIFilter(name: "CIColorInvert",
                                parameters: [kCIInputImageKey: ci])?.outputImage,
        let cgResult = ciContext.createCGImage(inverted, from: inverted.extent)
    else { return nil }

    return NSImage(cgImage: cgResult, size: configured.size)
}

func renderIcon(pixels: Int) -> NSBitmapImageRep {
    let ptSize = max(CGFloat(pixels) * 0.62, 8)
    let symbol = whiteTintedSymbol(pointSize: ptSize)

    let rep = NSBitmapImageRep(
        bitmapDataPlanes: nil,
        pixelsWide: pixels, pixelsHigh: pixels,
        bitsPerSample: 8, samplesPerPixel: 4,
        hasAlpha: true, isPlanar: false,
        colorSpaceName: .deviceRGB,
        bitmapFormat: [], bytesPerRow: 0, bitsPerPixel: 0
    )!

    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)

    let size = CGFloat(pixels)

    NSColor(red: 0.20, green: 0.52, blue: 0.95, alpha: 1.0).setFill()
    NSBezierPath(
        roundedRect: NSRect(x: 0, y: 0, width: size, height: size),
        xRadius: size * 0.22, yRadius: size * 0.22
    ).fill()

    if let symbol {
        let sw = symbol.size.width
        let sh = symbol.size.height
        symbol.draw(in: NSRect(x: (size - sw) / 2, y: (size - sh) / 2,
                               width: sw, height: sh),
                    from: .zero, operation: .sourceOver, fraction: 1)
    }

    NSGraphicsContext.restoreGraphicsState()
    return rep
}

for (filename, pixels) in sizes {
    let rep = renderIcon(pixels: pixels)
    guard let data = rep.representation(using: .png, properties: [:]) else {
        print("error: could not encode \(filename)"); continue
    }
    let url = URL(fileURLWithPath: outputDir).appendingPathComponent(filename)
    do {
        try data.write(to: url)
        print("wrote \(url.lastPathComponent)")
    } catch {
        print("error writing \(filename): \(error)")
    }
}
