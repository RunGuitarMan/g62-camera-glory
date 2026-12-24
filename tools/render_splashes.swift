import AppKit
import CoreGraphics

let repoRoot = URL(fileURLWithPath: #file).deletingLastPathComponent().deletingLastPathComponent().path
let brandDir = "\(repoRoot)/assets/brand"
let outDir = "\(repoRoot)/assets/glory_splashes"
try? FileManager.default.createDirectory(atPath: outDir, withIntermediateDirectories: true)

func loadRep(_ path: String) -> NSBitmapImageRep {
    let img = NSImage(contentsOfFile: path)!
    var r = NSRect.zero
    return NSBitmapImageRep(cgImage: img.cgImage(forProposedRect: &r, context: nil, hints: nil)!)
}

let logoSrc = loadRep("\(brandDir)/glory_logo.png")
let statSrc = loadRep("\(brandDir)/glory_statuette.png")

func extractLogoMask(x0: Int, x1: Int, y0: Int, y1: Int) -> CGImage {
    let w = x1 - x0 + 1, h = y1 - y0 + 1
    let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: w, pixelsHigh: h, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
    for y in 0..<h {
        for x in 0..<w {
            let c = logoSrc.colorAt(x: x0 + x, y: y0 + y)!.usingColorSpace(.deviceRGB)!
            let lum = 0.299 * Double(c.redComponent) + 0.587 * Double(c.greenComponent) + 0.114 * Double(c.blueComponent)
            let a = max(0.0, min(1.0, (lum - 0.08) / 0.84))
            rep.setColor(NSColor(deviceRed: 1.0, green: 1.0, blue: 1.0, alpha: CGFloat(a)), atX: x, y: y)
        }
    }
    return rep.cgImage!
}

func extractStatuetteForDark() -> CGImage {
    let x0 = 670, x1 = 1234, y0 = 140, y1 = 785
    let w = x1 - x0 + 1, h = y1 - y0 + 1
    let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: w, pixelsHigh: h, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
    for y in 0..<h {
        let ty = Double(y) / Double(h - 1)
        let botFade = ty > 0.84 ? max(0.0, 1.0 - (ty - 0.84) / 0.16) : 1.0
        for x in 0..<w {
            let c = statSrc.colorAt(x: x0 + x, y: y0 + y)!.usingColorSpace(.deviceRGB)!
            let a = pow(Double(c.alphaComponent), 1.25) * botFade
            let r = min(1.0, Double(c.redComponent) * 1.04)
            let g = min(1.0, Double(c.greenComponent) * 1.03)
            let b = Double(c.blueComponent)
            rep.setColor(NSColor(deviceRed: CGFloat(r), green: CGFloat(g), blue: CGFloat(b), alpha: CGFloat(a)), atX: x, y: y)
        }
    }
    return rep.cgImage!
}

let fullLogoWhite = extractLogoMask(x0: 28, x1: 678, y0: 44, y1: 157)
let statuetteCG = extractStatuetteForDark()
let cs = CGColorSpaceCreateDeviceRGB()

func renderCanvas(_ W: Int, _ H: Int, _ block: (CGContext, CGFloat, CGFloat) -> Void) -> NSBitmapImageRep {
    let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: W, pixelsHigh: H, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
    NSGraphicsContext.saveGraphicsState()
    let ns = NSGraphicsContext(bitmapImageRep: rep)!
    NSGraphicsContext.current = ns
    ns.cgContext.interpolationQuality = .high
    block(ns.cgContext, CGFloat(W), CGFloat(H))
    NSGraphicsContext.restoreGraphicsState()
    return rep
}

func savePNG(_ rep: NSBitmapImageRep, _ path: String) {
    try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: path))
}

func drawObsidianBase(_ ctx: CGContext, _ W: CGFloat, _ H: CGFloat, glowX: CGFloat, glowY: CGFloat, glowScaleX: CGFloat, glowScaleY: CGFloat, glowAlpha: CGFloat) {
    let bgGrad = CGGradient(colorsSpace: cs, colors: [
        NSColor(deviceRed: 0.03, green: 0.035, blue: 0.05, alpha: 1).cgColor,
        NSColor(deviceRed: 0.065, green: 0.07, blue: 0.095, alpha: 1).cgColor
    ] as CFArray, locations: [0.0, 1.0])!
    ctx.drawLinearGradient(bgGrad, start: CGPoint(x: W/2, y: H), end: CGPoint(x: W/2, y: 0), options: [])

    let glowGrad = CGGradient(colorsSpace: cs, colors: [
        NSColor(deviceRed: 1.0, green: 0.85, blue: 0.16, alpha: glowAlpha).cgColor,
        NSColor(deviceRed: 1.0, green: 0.72, blue: 0.05, alpha: glowAlpha * 0.34).cgColor,
        NSColor(deviceRed: 1.0, green: 0.70, blue: 0.0, alpha: 0.0).cgColor
    ] as CFArray, locations: [0.0, 0.45, 1.0])!
    ctx.saveGState()
    ctx.translateBy(x: glowX, y: glowY)
    ctx.scaleBy(x: glowScaleX, y: glowScaleY)
    ctx.drawRadialGradient(glowGrad, startCenter: .zero, startRadius: 0, endCenter: .zero, endRadius: 215, options: [.drawsBeforeStartLocation])
    ctx.restoreGState()
}

let welcome640 = renderCanvas(640, 320) { ctx, W, H in
    drawObsidianBase(ctx, W, H, glowX: W/2, glowY: 0, glowScaleX: 1.85, glowScaleY: 0.90, glowAlpha: 0.44)
    let barCount = 21, totalBarW: CGFloat = 252, startX = (W - totalBarW) / 2
    for i in 0..<barCount {
        let bx = startX + CGFloat(i) * (totalBarW / CGFloat(barCount))
        let dist = abs(CGFloat(i) - CGFloat(barCount - 1)/2.0) / (CGFloat(barCount)/2.0)
        let bh: CGFloat = 52.0 * (1.0 - 0.22 * dist * dist)
        let alpha: CGFloat = 0.85 * (1.0 - 0.50 * dist)
        let barGrad = CGGradient(colorsSpace: cs, colors: [
            NSColor(deviceRed: 1.0, green: 0.90, blue: 0.32, alpha: alpha).cgColor,
            NSColor(deviceRed: 1.0, green: 0.75, blue: 0.05, alpha: 0.12).cgColor
        ] as CFArray, locations: [0.0, 1.0])!
        ctx.saveGState()
        ctx.clip(to: CGRect(x: bx, y: 0, width: 6, height: bh))
        ctx.drawLinearGradient(barGrad, start: CGPoint(x: bx, y: bh), end: CGPoint(x: bx, y: 0), options: [])
        ctx.restoreGState()
    }
    let rimGrad = CGGradient(colorsSpace: cs, colors: [
        NSColor(deviceRed: 1.0, green: 0.87, blue: 0.18, alpha: 0.0).cgColor,
        NSColor(deviceRed: 1.0, green: 0.89, blue: 0.24, alpha: 0.96).cgColor,
        NSColor(deviceRed: 1.0, green: 0.87, blue: 0.18, alpha: 0.0).cgColor
    ] as CFArray, locations: [0.0, 0.5, 1.0])!
    ctx.saveGState()
    ctx.clip(to: CGRect(x: (W - 280)/2, y: 52, width: 280, height: 4))
    ctx.drawLinearGradient(rimGrad, start: CGPoint(x: (W - 280)/2, y: 54), end: CGPoint(x: (W + 280)/2, y: 54), options: [])
    ctx.restoreGState()

    let lw: CGFloat = 556, lh: CGFloat = lw * (114.0 / 651.0)
    let ly: CGFloat = 56.0 + (264.0 - lh) / 2.0 - 4.0
    ctx.draw(fullLogoWhite, in: CGRect(x: (W - lw)/2, y: ly, width: lw, height: lh))
}

let goodbye640 = renderCanvas(640, 320) { ctx, W, H in
    drawObsidianBase(ctx, W, H, glowX: 142, glowY: 85, glowScaleX: 0.95, glowScaleY: 0.95, glowAlpha: 0.45)
    ctx.draw(statuetteCG, in: CGRect(x: 10, y: -6, width: 262, height: 306))

    let lw: CGFloat = 195, lh: CGFloat = lw * (114.0 / 651.0)
    ctx.draw(fullLogoWhite, in: CGRect(x: 278, y: 222, width: lw, height: lh))

    NSAttributedString(string: "СНЯТО!", attributes: [
        .font: NSFont.systemFont(ofSize: 74, weight: .black),
        .kern: 2.0,
        .foregroundColor: NSColor.white
    ]).draw(at: CGPoint(x: 274, y: 112))

    ctx.setFillColor(NSColor(deviceRed: 1.0, green: 0.86, blue: 0.16, alpha: 1.0).cgColor)
    ctx.fill(CGRect(x: 278, y: 74, width: 42, height: 7))

    NSAttributedString(string: "В ИСТОРИЮ", attributes: [
        .font: NSFont.systemFont(ofSize: 24, weight: .heavy),
        .kern: 3.5,
        .foregroundColor: NSColor(deviceWhite: 0.88, alpha: 1)
    ]).draw(at: CGPoint(x: 334, y: 63))
}

for (name, rep) in [("welcome", welcome640), ("goodbye", goodbye640)] {
    savePNG(rep, "\(outDir)/\(name)_640x320.png")
    let cg = rep.cgImage!
    let small = renderCanvas(160, 80) { ctx, w, h in ctx.draw(cg, in: CGRect(x: 0, y: 0, width: w, height: h)) }
    savePNG(small, "\(outDir)/\(name)_160x80.png")
}
print("Rendered splash PNGs into \(outDir)")
