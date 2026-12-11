#!/usr/bin/env python3
"""Image cropping, coordinate grids, gallery stitching, and plot calibration for Paperpile figures.

Zero third-party Python dependencies are required. Image operations automatically pick the
best available backend on the host (`pillow` -> `macos` CoreGraphics/AppKit -> `magick`),
or you can force one with `--backend`.

Default bounding-box coordinates (`--coords norm1000`) run from 0 to 1000 along both axes
with (0, 0) at the top-left corner and (1000, 1000) at the bottom-right corner — matching
the labels drawn by `grid`.

Subcommands:
    python3 figure_tools.py fetch-zip <url_or_zip> --out-dir <dir>
    python3 figure_tools.py info <img1> [<img2> ...] [--json]
    python3 figure_tools.py grid <image> --out <grid.jpg> [--step 100] [--fine]
    python3 figure_tools.py crop <image> --box x0,y0,x1,y1 [--box ...] --out <crop.jpg> [--trim] [--pad 12]
    python3 figure_tools.py crop-batch <spec.json>
    python3 figure_tools.py gallery <img1> [<img2> ...] --out <gallery.jpg> [--label "Figure 1" ...]
    python3 figure_tools.py calibrate <spec.json> [--csv <out.csv>]
"""

import argparse
import csv
import hashlib
import json
import math
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile

# --------------------------------------------------------------------------- Embedded macOS Swift helper

MACOS_SWIFT_SOURCE = r"""
import AppKit
import CoreGraphics
import Foundation

struct CropItem: Decodable {
    let src: String
    let boxes_px: [[Int]]
    let out: String
    let trim: Bool
    let pad: Int
    let gap: Int
    let quality: Double
}

struct GalleryItem: Decodable {
    let src: String
    let label: String?
}

struct CommandPayload: Decodable {
    let op: String
    // info
    let paths: [String]?
    // grid
    let src: String?
    let out: String?
    let step: Int?
    let minor_step: Int?
    let quality: Double?
    // crop
    let items: [CropItem]?
    // gallery
    let gallery_items: [GalleryItem]?
    let target_height: Int?
    let max_item_width: Int?
    let max_per_row: Int?
    let gap: Int?
    let margin: Int?
}

func fail(_ msg: String) -> Never {
    FileHandle.standardError.write(Data((msg + "\n").utf8))
    exit(1)
}

func loadCGImage(_ path: String) -> CGImage {
    let url = URL(fileURLWithPath: path) as CFURL
    guard let src = CGImageSourceCreateWithURL(url, nil),
          let cg = CGImageSourceCreateImageAtIndex(src, 0, nil) else {
        fail("Failed to load image: \(path)")
    }
    return cg
}

func makeContext(width: Int, height: Int) -> CGContext {
    let cs = CGColorSpaceCreateDeviceRGB()
    guard let ctx = CGContext(
        data: nil,
        width: width,
        height: height,
        bitsPerComponent: 8,
        bytesPerRow: width * 4,
        space: cs,
        bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue
    ) else {
        fail("Failed to allocate bitmap context \(width)x\(height)")
    }
    ctx.interpolationQuality = .high
    return ctx
}

func saveImage(_ cg: CGImage, to outPath: String, quality: Double) {
    let rep = NSBitmapImageRep(cgImage: cg)
    let ext = URL(fileURLWithPath: outPath).pathExtension.lowercased()
    let data: Data?
    if ext == "png" {
        data = rep.representation(using: .png, properties: [:])
    } else {
        data = rep.representation(using: .jpeg, properties: [.compressionFactor: quality])
    }
    guard let bytes = data else {
        fail("Failed to encode image: \(outPath)")
    }
    let outURL = URL(fileURLWithPath: outPath)
    try? FileManager.default.createDirectory(
        at: outURL.deletingLastPathComponent(),
        withIntermediateDirectories: true
    )
    do {
        try bytes.write(to: outURL)
    } catch {
        fail("Failed to write \(outPath): \(error)")
    }
}

func trimWhite(_ cg: CGImage, threshold: UInt8 = 248, pad: Int = 12) -> CGImage {
    let w = cg.width
    let h = cg.height
    let ctx = makeContext(width: w, height: h)
    ctx.setFillColor(CGColor(red: 1, green: 1, blue: 1, alpha: 1))
    ctx.fill(CGRect(x: 0, y: 0, width: w, height: h))
    ctx.draw(cg, in: CGRect(x: 0, y: 0, width: w, height: h))
    guard let raw = ctx.data else { return cg }
    let ptr = raw.bindMemory(to: UInt8.self, capacity: w * h * 4)

    var minX = w, minY = h, maxX = -1, maxY = -1
    // Note: CGContext buffer row 0 is top row in memory!
    for y in 0..<h {
        let rowOffset = y * w * 4
        for x in 0..<w {
            let i = rowOffset + x * 4
            let r = ptr[i], g = ptr[i + 1], b = ptr[i + 2]
            if r < threshold || g < threshold || b < threshold {
                if x < minX { minX = x }
                if x > maxX { maxX = x }
                if y < minY { minY = y }
                if y > maxY { maxY = y }
            }
        }
    }
    if maxX < minX || maxY < minY {
        return cg
    }
    let cropW = maxX - minX + 1
    let cropH = maxY - minY + 1
    guard let trimmed = cg.cropping(to: CGRect(x: minX, y: minY, width: cropW, height: cropH)) else {
        return cg
    }
    if pad <= 0 {
        return trimmed
    }
    let outW = cropW + pad * 2
    let outH = cropH + pad * 2
    let outCtx = makeContext(width: outW, height: outH)
    outCtx.setFillColor(CGColor(red: 1, green: 1, blue: 1, alpha: 1))
    outCtx.fill(CGRect(x: 0, y: 0, width: outW, height: outH))
    outCtx.draw(trimmed, in: CGRect(x: pad, y: pad, width: cropW, height: cropH))
    return outCtx.makeImage() ?? trimmed
}

func drawPillText(
    _ text: String,
    centerX: CGFloat,
    centerY: CGFloat,
    fontSize: CGFloat,
    fg: NSColor,
    border: NSColor
) {
    let attrs: [NSAttributedString.Key: Any] = [
        .font: NSFont.monospacedDigitSystemFont(ofSize: fontSize, weight: .bold),
        .foregroundColor: fg
    ]
    let ns = NSString(string: text)
    let size = ns.size(withAttributes: attrs)
    let padX: CGFloat = 4
    let padY: CGFloat = 2
    let rect = NSRect(
        x: round(centerX - size.width / 2 - padX),
        y: round(centerY - size.height / 2 - padY),
        width: ceil(size.width + padX * 2),
        height: ceil(size.height + padY * 2)
    )
    let path = NSBezierPath(roundedRect: rect, xRadius: 3, yRadius: 3)
    NSColor(calibratedWhite: 1.0, alpha: 0.90).setFill()
    path.fill()
    border.setStroke()
    path.lineWidth = 1.0
    path.stroke()
    ns.draw(
        at: NSPoint(x: rect.minX + padX, y: rect.minY + padY),
        withAttributes: attrs
    )
}

func runGrid(src: String, out: String, step: Int, minorStep: Int, quality: Double) {
    let cg = loadCGImage(src)
    let w = cg.width
    let h = cg.height
    let rep = NSBitmapImageRep(
        bitmapDataPlanes: nil,
        pixelsWide: w,
        pixelsHigh: h,
        bitsPerSample: 8,
        samplesPerPixel: 4,
        hasAlpha: true,
        isPlanar: false,
        colorSpaceName: .deviceRGB,
        bytesPerRow: 0,
        bitsPerPixel: 0
    )!
    NSGraphicsContext.saveGraphicsState()
    let nsCtx = NSGraphicsContext(bitmapImageRep: rep)!
    NSGraphicsContext.current = nsCtx
    let cgCtx = nsCtx.cgContext
    cgCtx.draw(cg, in: CGRect(x: 0, y: 0, width: w, height: h))

    // Flip to top-left origin for 0..1000 coordinates
    cgCtx.translateBy(x: 0, y: CGFloat(h))
    cgCtx.scaleBy(x: 1, y: -1)

    let xMinorColor = NSColor(calibratedRed: 0.10, green: 0.38, blue: 0.82, alpha: 0.20)
    let xMajorColor = NSColor(calibratedRed: 0.10, green: 0.38, blue: 0.82, alpha: 0.50)
    let xTextColor  = NSColor(calibratedRed: 0.06, green: 0.26, blue: 0.65, alpha: 1.0)

    let yMinorColor = NSColor(calibratedRed: 0.82, green: 0.16, blue: 0.22, alpha: 0.20)
    let yMajorColor = NSColor(calibratedRed: 0.82, green: 0.16, blue: 0.22, alpha: 0.50)
    let yTextColor  = NSColor(calibratedRed: 0.68, green: 0.08, blue: 0.15, alpha: 1.0)

    var v = minorStep
    while v < 1000 {
        let isMajor = (v % step == 0)
        let x = CGFloat(v) / 1000.0 * CGFloat(w)
        let p = NSBezierPath()
        p.move(to: NSPoint(x: x, y: 0))
        p.line(to: NSPoint(x: x, y: CGFloat(h)))
        p.lineWidth = isMajor ? 1.5 : 0.8
        if !isMajor {
            let dash: [CGFloat] = [4, 4]
            p.setLineDash(dash, count: 2, phase: 0)
        }
        (isMajor ? xMajorColor : xMinorColor).setStroke()
        p.stroke()

        let y = CGFloat(v) / 1000.0 * CGFloat(h)
        let py = NSBezierPath()
        py.move(to: NSPoint(x: 0, y: y))
        py.line(to: NSPoint(x: CGFloat(w), y: y))
        py.lineWidth = isMajor ? 1.5 : 0.8
        if !isMajor {
            let dash: [CGFloat] = [4, 4]
            py.setLineDash(dash, count: 2, phase: 0)
        }
        (isMajor ? yMajorColor : yMinorColor).setStroke()
        py.stroke()
        v += minorStep
    }

    // Labels in unflipped coordinates so text is right-side-up
    cgCtx.scaleBy(x: 1, y: -1)
    cgCtx.translateBy(x: 0, y: -CGFloat(h))
    let fontSize = max(11.0, min(18.0, CGFloat(min(w, h)) * 0.012))
    let edgeOffset = fontSize * 1.15

    var lv = step
    while lv < 1000 {
        let x = CGFloat(lv) / 1000.0 * CGFloat(w)
        drawPillText("\(lv)", centerX: x, centerY: CGFloat(h) - edgeOffset, fontSize: fontSize, fg: xTextColor, border: xMajorColor)
        drawPillText("\(lv)", centerX: x, centerY: edgeOffset, fontSize: fontSize, fg: xTextColor, border: xMajorColor)

        let yTopDown = CGFloat(lv) / 1000.0 * CGFloat(h)
        let yNS = CGFloat(h) - yTopDown
        drawPillText("\(lv)", centerX: edgeOffset * 1.35, centerY: yNS, fontSize: fontSize, fg: yTextColor, border: yMajorColor)
        drawPillText("\(lv)", centerX: CGFloat(w) - edgeOffset * 1.35, centerY: yNS, fontSize: fontSize, fg: yTextColor, border: yMajorColor)
        lv += step
    }

    NSGraphicsContext.restoreGraphicsState()
    guard let outCG = rep.cgImage else { fail("Failed to extract grid image") }
    saveImage(outCG, to: out, quality: quality)
    print(jsonString(["path": out, "width": w, "height": h]))
}

func jsonString(_ dict: [String: Any]) -> String {
    let data = try! JSONSerialization.data(withJSONObject: dict, options: [])
    return String(data: data, encoding: .utf8)!
}

let inputData = FileHandle.standardInput.readDataToEndOfFile()
let payload: CommandPayload
do {
    payload = try JSONDecoder().decode(CommandPayload.self, from: inputData)
} catch {
    fail("Invalid JSON payload: \(error)")
}

switch payload.op {
case "info":
    var outList: [[String: Any]] = []
    for p in payload.paths ?? [] {
        let cg = loadCGImage(p)
        outList.append(["path": p, "width": cg.width, "height": cg.height])
    }
    let data = try! JSONSerialization.data(withJSONObject: outList, options: [])
    print(String(data: data, encoding: .utf8)!)

case "grid":
    runGrid(
        src: payload.src!,
        out: payload.out!,
        step: payload.step ?? 100,
        minorStep: payload.minor_step ?? 50,
        quality: payload.quality ?? 0.92
    )

case "crop":
    var results: [[String: Any]] = []
    var cache: [String: CGImage] = [:]
    for item in payload.items ?? [] {
        let cg: CGImage
        if let cached = cache[item.src] {
            cg = cached
        } else {
            let loaded = loadCGImage(item.src)
            cache[item.src] = loaded
            cg = loaded
        }
        var slices: [CGImage] = []
        for b in item.boxes_px {
            let rect = CGRect(x: b[0], y: b[1], width: b[2] - b[0], height: b[3] - b[1])
            guard let sub = cg.cropping(to: rect) else {
                fail("Crop out of bounds for \(item.src): \(b)")
            }
            slices.append(item.trim ? trimWhite(sub, pad: 0) : sub)
        }
        var combined: CGImage
        if slices.count == 1 && item.pad <= 0 {
            combined = slices[0]
        } else {
            let maxW = slices.map { $0.width }.max() ?? 1
            let totalSliceH = slices.reduce(0) { $0 + $1.height } + item.gap * (slices.count - 1)
            let pad = max(0, item.pad)
            let canvasW = maxW + pad * 2
            let canvasH = totalSliceH + pad * 2
            let ctx = makeContext(width: canvasW, height: canvasH)
            ctx.setFillColor(CGColor(red: 1, green: 1, blue: 1, alpha: 1))
            ctx.fill(CGRect(x: 0, y: 0, width: canvasW, height: canvasH))
            var curTop = pad
            for s in slices {
                let drawY = canvasH - curTop - s.height
                ctx.draw(s, in: CGRect(x: pad, y: drawY, width: s.width, height: s.height))
                curTop += s.height + item.gap
            }
            combined = ctx.makeImage()!
        }
        saveImage(combined, to: item.out, quality: item.quality)
        results.append(["out": item.out, "width": combined.width, "height": combined.height])
    }
    let data = try! JSONSerialization.data(withJSONObject: results, options: [])
    print(String(data: data, encoding: .utf8)!)

case "gallery":
    let items = payload.gallery_items ?? []
    if items.isEmpty { fail("No gallery items given") }
    let targetH = CGFloat(payload.target_height ?? 900)
    let maxItemW = CGFloat(payload.max_item_width ?? 1600)
    let gap = CGFloat(payload.gap ?? 48)
    let margin = CGFloat(payload.margin ?? 44)
    let maxPerRow = payload.max_per_row ?? 0
    let hasLabels = items.contains { ($0.label ?? "").isEmpty == false }
    let headerH: CGFloat = hasLabels ? 46 : 0

    struct ScaledItem {
        let cg: CGImage
        let label: String?
        let drawW: CGFloat
        let drawH: CGFloat
    }
    var scaled: [ScaledItem] = []
    for it in items {
        let cg = loadCGImage(it.src)
        let w = CGFloat(cg.width)
        let h = CGFloat(cg.height)
        var scale = targetH / h
        if w * scale > maxItemW {
            scale = maxItemW / w
        }
        scaled.append(ScaledItem(cg: cg, label: it.label, drawW: round(w * scale), drawH: round(h * scale)))
    }

    var rows: [[ScaledItem]] = []
    if maxPerRow > 0 {
        var idx = 0
        while idx < scaled.count {
            let end = min(scaled.count, idx + maxPerRow)
            rows.append(Array(scaled[idx..<end]))
            idx = end
        }
    } else {
        rows.append(scaled)
    }

    let rowWidths = rows.map { row in
        row.reduce(CGFloat(0)) { $0 + $1.drawW } + gap * CGFloat(max(0, row.count - 1))
    }
    let rowHeights = rows.map { row in
        (row.map { $0.drawH }.max() ?? targetH) + headerH
    }
    let maxRowW: CGFloat = rowWidths.max() ?? 100.0
    let sumRowH: CGFloat = rowHeights.reduce(CGFloat(0), +)
    let rowGaps: CGFloat = gap * CGFloat(max(0, rows.count - 1))
    let totalW = Int(ceil(maxRowW + margin * 2.0))
    let totalH = Int(ceil(sumRowH + rowGaps + margin * 2.0))

    let rep = NSBitmapImageRep(
        bitmapDataPlanes: nil,
        pixelsWide: totalW,
        pixelsHigh: totalH,
        bitsPerSample: 8,
        samplesPerPixel: 4,
        hasAlpha: true,
        isPlanar: false,
        colorSpaceName: .deviceRGB,
        bytesPerRow: 0,
        bitsPerPixel: 0
    )!
    NSGraphicsContext.saveGraphicsState()
    let nsCtx = NSGraphicsContext(bitmapImageRep: rep)!
    NSGraphicsContext.current = nsCtx
    let cgCtx = nsCtx.cgContext
    cgCtx.interpolationQuality = CGInterpolationQuality.high
    NSColor.white.setFill()
    NSBezierPath.fill(NSRect(x: 0, y: 0, width: totalW, height: totalH))

    let labelAttrs: [NSAttributedString.Key: Any] = [
        .font: NSFont.systemFont(ofSize: 24, weight: .semibold),
        .foregroundColor: NSColor(calibratedWhite: 0.15, alpha: 1.0)
    ]

    var curTop = margin
    for (rIdx, row) in rows.enumerated() {
        let rowContentH = (row.map { $0.drawH }.max() ?? targetH)
        var curX = margin
        for it in row {
            if let lbl = it.label, !lbl.isEmpty {
                let ns = NSString(string: lbl)
                let sz = ns.size(withAttributes: labelAttrs)
                let lx = curX + (it.drawW - sz.width) / 2
                let ly = CGFloat(totalH) - curTop - sz.height - 6
                ns.draw(at: NSPoint(x: lx, y: ly), withAttributes: labelAttrs)
            }
            let vOffset = (rowContentH - it.drawH) / 2
            let imgTop = curTop + headerH + vOffset
            let drawY = CGFloat(totalH) - imgTop - it.drawH
            cgCtx.draw(it.cg, in: CGRect(x: curX, y: drawY, width: it.drawW, height: it.drawH))
            curX += it.drawW + gap
        }
        curTop += rowHeights[rIdx] + gap
    }

    NSGraphicsContext.restoreGraphicsState()
    guard let outCG = rep.cgImage else { fail("Failed to finalize gallery") }
    saveImage(outCG, to: payload.out!, quality: payload.quality ?? 0.92)
    print(jsonString(["out": payload.out!, "width": totalW, "height": totalH]))

default:
    fail("Unknown op: \(payload.op)")
}
"""


# --------------------------------------------------------------------------- Backend detection

def has_pillow():
    try:
        import PIL.Image  # noqa: F401
        return True
    except ImportError:
        return False


def find_magick():
    if shutil.which("magick"):
        return "magick"
    if shutil.which("convert") and shutil.which("identify"):
        return "convert"
    return None


def has_macos_swift():
    return platform.system() == "Darwin" and shutil.which("swift") is not None


def select_backend(requested):
    if requested and requested != "auto":
        if requested == "pillow" and not has_pillow():
            sys.exit("Error: --backend pillow requested, but Pillow (PIL) is not installed.")
        if requested == "macos" and not has_macos_swift():
            sys.exit("Error: --backend macos requested, but macOS swift is not available.")
        if requested == "magick" and not find_magick():
            sys.exit("Error: --backend magick requested, but ImageMagick is not installed.")
        return requested
    if has_pillow():
        return "pillow"
    if has_macos_swift():
        return "macos"
    if find_magick():
        return "magick"
    sys.exit(
        "Error: no supported image backend found. Install Pillow (`pip install pillow`) "
        "or ImageMagick (`magick`), or run on macOS with Command Line Tools."
    )


def run_macos_helper(payload):
    digest = hashlib.sha1(MACOS_SWIFT_SOURCE.encode("utf-8")).hexdigest()[:12]
    bin_path = os.path.join(tempfile.gettempdir(), "pp_figure_tools_macos_%s" % digest)
    cmd = None
    if os.path.exists(bin_path) and os.access(bin_path, os.X_OK):
        cmd = [bin_path]
    elif shutil.which("swiftc"):
        src_path = bin_path + ".swift"
        tmp_bin = bin_path + ".tmp.%d" % os.getpid()
        try:
            with open(src_path, "w", encoding="utf-8") as handle:
                handle.write(MACOS_SWIFT_SOURCE)
            comp = subprocess.run(
                ["swiftc", "-O", src_path, "-o", tmp_bin],
                capture_output=True,
                text=True,
            )
            if comp.returncode == 0:
                os.replace(tmp_bin, bin_path)
                cmd = [bin_path]
            else:
                sys.exit("macOS swiftc compilation failed:\n%s" % (comp.stderr.strip() or comp.stdout.strip()))
        except OSError:
            pass
        finally:
            for p in (src_path, tmp_bin):
                if os.path.exists(p):
                    try:
                        os.remove(p)
                    except OSError:
                        pass

    if cmd is None:
        # Fallback to interpreted swift
        src_fd, src_path = tempfile.mkstemp(suffix=".swift", prefix="pp_fig_")
        os.close(src_fd)
        with open(src_path, "w", encoding="utf-8") as handle:
            handle.write(MACOS_SWIFT_SOURCE)
        try:
            proc = subprocess.run(
                ["swift", src_path],
                input=json.dumps(payload),
                capture_output=True,
                text=True,
            )
        finally:
            try:
                os.remove(src_path)
            except OSError:
                pass
    else:
        proc = subprocess.run(
            cmd,
            input=json.dumps(payload),
            capture_output=True,
            text=True,
        )

    if proc.returncode != 0:
        sys.exit("macOS image helper failed:\n%s" % (proc.stderr.strip() or proc.stdout.strip()))
    return json.loads(proc.stdout.strip().splitlines()[-1])


# --------------------------------------------------------------------------- Coordinate helpers

def parse_box_str(box_str):
    parts = [p.strip() for p in box_str.split(",")]
    if len(parts) != 4:
        sys.exit("Error: --box '%s' must have 4 comma-separated numbers: x0,y0,x1,y1" % box_str)
    try:
        return [float(p) for p in parts]
    except ValueError:
        sys.exit("Error: --box '%s' contains non-numeric values" % box_str)


def to_pixel_box(raw_box, width, height, coords_mode):
    if len(raw_box) != 4:
        sys.exit("Error: box %r must have 4 values [x0, y0, x1, y1]" % (raw_box,))
    x0, y0, x1, y1 = [float(v) for v in raw_box]
    mode = coords_mode
    if mode == "auto":
        # If any value has a decimal and all fit in [0, 1], interpret as fractional 0..1
        if all(0.0 <= v <= 1.0 for v in (x0, y0, x1, y1)) and max(x1, y1) <= 1.0 and max(x1, y1) > 0:
            mode = "frac"
            sys.stderr.write("Note: interpreting box %r as fractional 0..1 coordinates.\n" % (raw_box,))
        else:
            mode = "norm1000"

    if mode == "norm1000":
        if any(v < -10 or v > 1010 for v in (x0, y0, x1, y1)):
            sys.exit(
                "Error: box %r exceeds 0..1000 range. Pass `--coords px` if using raw pixel coordinates."
                % (raw_box,)
            )
        px0 = int(round(x0 / 1000.0 * width))
        py0 = int(round(y0 / 1000.0 * height))
        px1 = int(round(x1 / 1000.0 * width))
        py1 = int(round(y1 / 1000.0 * height))
    elif mode == "frac":
        px0 = int(round(x0 * width))
        py0 = int(round(y0 * height))
        px1 = int(round(x1 * width))
        py1 = int(round(y1 * height))
    elif mode == "px":
        px0, py0, px1, py1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
    else:
        sys.exit("Error: unknown coords mode '%s'" % mode)

    px0 = max(0, min(width - 1, px0))
    py0 = max(0, min(height - 1, py0))
    px1 = max(1, min(width, px1))
    py1 = max(1, min(height, py1))
    if px1 <= px0 or py1 <= py0:
        sys.exit("Error: invalid/empty crop box after clamping: [%d, %d, %d, %d]" % (px0, py0, px1, py1))
    return [px0, py0, px1, py1]


# --------------------------------------------------------------------------- Backend implementations

def get_image_infos(paths, backend):
    for p in paths:
        if not os.path.isfile(p):
            sys.exit("Error: file not found: %s" % p)
    if backend == "pillow":
        from PIL import Image
        out = []
        for p in paths:
            with Image.open(p) as im:
                w, h = im.size
            out.append({"path": p, "width": w, "height": h})
        return out
    if backend == "macos":
        return run_macos_helper({"op": "info", "paths": paths})
    if backend == "magick":
        magick_bin = find_magick()
        out = []
        for p in paths:
            cmd = ["magick", "identify", "-format", "%w %h", p] if magick_bin == "magick" else ["identify", "-format", "%w %h", p]
            proc = subprocess.run(cmd, capture_output=True, text=True)
            if proc.returncode != 0:
                sys.exit("ImageMagick identify failed on %s: %s" % (p, proc.stderr.strip()))
            w_str, h_str = proc.stdout.strip().split()[:2]
            out.append({"path": p, "width": int(w_str), "height": int(h_str)})
        return out
    sys.exit("Unsupported backend: %s" % backend)


def pillow_trim_white(im, threshold=248, pad=0):
    from PIL import Image
    rgb = im.convert("RGB")
    # Mask pixels where any channel < threshold
    mask = rgb.point(lambda p: 255 if p < threshold else 0).convert("L")
    bbox = mask.getbbox()
    if bbox:
        im = rgb.crop(bbox)
    else:
        im = rgb
    if pad > 0:
        padded = Image.new("RGB", (im.width + pad * 2, im.height + pad * 2), (255, 255, 255))
        padded.paste(im, (pad, pad))
        return padded
    return im


def pillow_save(im, out_path, quality=92):
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    ext = os.path.splitext(out_path)[1].lower()
    if ext == ".png":
        im.save(out_path, format="PNG")
    else:
        im.convert("RGB").save(out_path, format="JPEG", quality=int(round(quality)))


def run_grid_op(src, out_path, step, minor_step, quality, backend):
    if backend == "macos":
        return run_macos_helper({
            "op": "grid",
            "src": src,
            "out": out_path,
            "step": step,
            "minor_step": minor_step,
            "quality": quality / 100.0,
        })

    if backend == "pillow":
        from PIL import Image, ImageDraw, ImageFont
        base = Image.open(src).convert("RGBA")
        w, h = base.size
        overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)

        x_minor = (26, 97, 209, 55)
        x_major = (26, 97, 209, 135)
        x_text = (15, 66, 166, 255)
        y_minor = (209, 41, 56, 55)
        y_major = (209, 41, 56, 135)
        y_text = (173, 20, 38, 255)

        v = minor_step
        while v < 1000:
            is_major = (v % step == 0)
            x = int(round(v / 1000.0 * w))
            y = int(round(v / 1000.0 * h))
            draw.line([(x, 0), (x, h)], fill=(x_major if is_major else x_minor), width=(2 if is_major else 1))
            draw.line([(0, y), (w, y)], fill=(y_major if is_major else y_minor), width=(2 if is_major else 1))
            v += minor_step

        font_px = max(11, min(18, int(min(w, h) * 0.012)))
        try:
            font = ImageFont.load_default(size=font_px)
        except TypeError:
            font = ImageFont.load_default()

        def pill(txt, cx, cy, fg, border):
            bbox = draw.textbbox((0, 0), txt, font=font)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            rx0 = int(round(cx - tw / 2 - 4))
            ry0 = int(round(cy - th / 2 - 2))
            rx1 = rx0 + tw + 8
            ry1 = ry0 + th + 4
            draw.rectangle([rx0, ry0, rx1, ry1], fill=(255, 255, 255, 230), outline=border, width=1)
            draw.text((rx0 + 4 - bbox[0], ry0 + 2 - bbox[1]), txt, fill=fg, font=font)

        edge = font_px * 1.2
        lv = step
        while lv < 1000:
            x = lv / 1000.0 * w
            y = lv / 1000.0 * h
            pill(str(lv), x, edge, x_text, x_major)
            pill(str(lv), x, h - edge, x_text, x_major)
            pill(str(lv), edge * 1.4, y, y_text, y_major)
            pill(str(lv), w - edge * 1.4, y, y_text, y_major)
            lv += step

        combined = Image.alpha_composite(base, overlay)
        pillow_save(combined, out_path, quality=quality)
        return {"path": out_path, "width": w, "height": h}

    if backend == "magick":
        info = get_image_infos([src], "magick")[0]
        w, h = info["width"], info["height"]
        magick_bin = find_magick()
        cmd = [magick_bin, src]
        draw_ops = []
        v = minor_step
        while v < 1000:
            is_major = (v % step == 0)
            x = int(round(v / 1000.0 * w))
            y = int(round(v / 1000.0 * h))
            x_col = "rgba(26,97,209,0.52)" if is_major else "rgba(26,97,209,0.22)"
            y_col = "rgba(209,41,56,0.52)" if is_major else "rgba(209,41,56,0.22)"
            sw = 2 if is_major else 1
            draw_ops.append("stroke %s stroke-width %d line %d,0 %d,%d" % (x_col, sw, x, x, h))
            draw_ops.append("stroke %s stroke-width %d line 0,%d %d,%d" % (y_col, sw, y, w, y))
            v += minor_step
        font_px = max(12, min(18, int(min(w, h) * 0.012)))
        lv = step
        while lv < 1000:
            x = int(round(lv / 1000.0 * w))
            y = int(round(lv / 1000.0 * h))
            draw_ops.append(
                "stroke none fill rgba(255,255,255,0.88) rectangle %d,%d %d,%d "
                "fill rgb(15,66,166) text %d,%d '%d'"
                % (x - 16, 4, x + 16, 4 + font_px + 6, x - 12, 4 + font_px + 1, lv)
            )
            draw_ops.append(
                "stroke none fill rgba(255,255,255,0.88) rectangle %d,%d %d,%d "
                "fill rgb(173,20,38) text %d,%d '%d'"
                % (4, y - font_px // 2 - 4, 38, y + font_px // 2 + 4, 6, y + font_px // 2 - 1, lv)
            )
            lv += step
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        cmd += ["-pointsize", str(font_px), "-draw", " ".join(draw_ops), "-quality", str(quality), out_path]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            sys.exit("ImageMagick grid failed: %s" % proc.stderr.strip())
        return {"path": out_path, "width": w, "height": h}

    sys.exit("Unsupported backend: %s" % backend)


def run_crop_items(items, backend):
    """Each item: {src, boxes_px: [[x0,y0,x1,y1], ...], out, trim, pad, gap, quality}."""
    if backend == "macos":
        swift_items = [
            {
                "src": it["src"],
                "boxes_px": it["boxes_px"],
                "out": it["out"],
                "trim": bool(it["trim"]),
                "pad": int(it["pad"]),
                "gap": int(it["gap"]),
                "quality": it["quality"] / 100.0,
            }
            for it in items
        ]
        return run_macos_helper({"op": "crop", "items": swift_items})

    if backend == "pillow":
        from PIL import Image
        results = []
        cache = {}
        for it in items:
            src = it["src"]
            if src not in cache:
                cache[src] = Image.open(src).convert("RGB")
            im = cache[src]
            slices = []
            for b in it["boxes_px"]:
                sub = im.crop((b[0], b[1], b[2], b[3]))
                if it["trim"]:
                    sub = pillow_trim_white(sub, pad=0)
                slices.append(sub)
            if len(slices) == 1 and it["pad"] <= 0:
                combined = slices[0]
            else:
                pad = int(it["pad"])
                gap = int(it["gap"])
                max_w = max(s.width for s in slices)
                total_h = sum(s.height for s in slices) + gap * (len(slices) - 1)
                combined = Image.new("RGB", (max_w + pad * 2, total_h + pad * 2), (255, 255, 255))
                cur_y = pad
                for s in slices:
                    combined.paste(s, (pad, cur_y))
                    cur_y += s.height + gap
            pillow_save(combined, it["out"], quality=it["quality"])
            results.append({"out": it["out"], "width": combined.width, "height": combined.height})
        return results

    if backend == "magick":
        magick_bin = find_magick()
        results = []
        for it in items:
            os.makedirs(os.path.dirname(os.path.abspath(it["out"])), exist_ok=True)
            cmd = [magick_bin]
            for b in it["boxes_px"]:
                w, h = b[2] - b[0], b[3] - b[1]
                part = ["(", it["src"], "-crop", "%dx%d+%d+%d" % (w, h, b[0], b[1]), "+repage"]
                if it["trim"]:
                    part += ["-fuzz", "3%", "-trim", "+repage"]
                part += [")"]
                cmd += part
            if len(it["boxes_px"]) > 1:
                if it["gap"] > 0:
                    cmd += ["-background", "white", "-gravity", "North", "-splice", "0x%d" % it["gap"], "-gravity", "NorthWest", "-append", "-chop", "0x%d" % it["gap"]]
                else:
                    cmd += ["-background", "white", "-gravity", "NorthWest", "-append"]
            if it["pad"] > 0:
                cmd += ["-bordercolor", "white", "-border", "%dx%d" % (it["pad"], it["pad"])]
            cmd += ["-quality", str(it["quality"]), it["out"]]
            proc = subprocess.run(cmd, capture_output=True, text=True)
            if proc.returncode != 0:
                sys.exit("ImageMagick crop failed on %s: %s" % (it["src"], proc.stderr.strip()))
            info = get_image_infos([it["out"]], "magick")[0]
            results.append({"out": it["out"], "width": info["width"], "height": info["height"]})
        return results

    sys.exit("Unsupported backend: %s" % backend)


def run_gallery_op(items, out_path, target_height, max_item_width, max_per_row, gap, margin, quality, backend):
    """items: list of {'src': path, 'label': str | None}."""
    if backend == "macos":
        return run_macos_helper({
            "op": "gallery",
            "gallery_items": items,
            "out": out_path,
            "target_height": target_height,
            "max_item_width": max_item_width,
            "max_per_row": max_per_row,
            "gap": gap,
            "margin": margin,
            "quality": quality / 100.0,
        })

    if backend == "pillow":
        from PIL import Image, ImageDraw, ImageFont
        has_labels = any(bool(it.get("label")) for it in items)
        header_h = 46 if has_labels else 0
        scaled = []
        for it in items:
            im = Image.open(it["src"]).convert("RGB")
            scale = target_height / float(im.height)
            if im.width * scale > max_item_width:
                scale = max_item_width / float(im.width)
            dw = max(1, int(round(im.width * scale)))
            dh = max(1, int(round(im.height * scale)))
            resized = im.resize((dw, dh), Image.Resampling.LANCZOS if hasattr(Image, "Resampling") else Image.LANCZOS)
            scaled.append((resized, it.get("label")))

        rows = []
        if max_per_row and max_per_row > 0:
            for idx in range(0, len(scaled), max_per_row):
                rows.append(scaled[idx:idx + max_per_row])
        else:
            rows.append(scaled)

        row_widths = [sum(im.width for im, _ in r) + gap * max(0, len(r) - 1) for r in rows]
        row_heights = [max(im.height for im, _ in r) + header_h for r in rows]
        total_w = max(row_widths) + margin * 2
        total_h = sum(row_heights) + gap * max(0, len(rows) - 1) + margin * 2

        canvas = Image.new("RGB", (total_w, total_h), (255, 255, 255))
        draw = ImageDraw.Draw(canvas)
        try:
            font = ImageFont.load_default(size=22)
        except TypeError:
            font = ImageFont.load_default()

        cur_y = margin
        for r_idx, row in enumerate(rows):
            row_img_h = max(im.height for im, _ in row)
            cur_x = margin
            for im, lbl in row:
                if lbl:
                    bbox = draw.textbbox((0, 0), lbl, font=font)
                    tw = bbox[2] - bbox[0]
                    draw.text((cur_x + (im.width - tw) / 2, cur_y + 6), lbl, fill=(38, 38, 38), font=font)
                v_off = (row_img_h - im.height) // 2
                canvas.paste(im, (cur_x, cur_y + header_h + v_off))
                cur_x += im.width + gap
            cur_y += row_heights[r_idx] + gap

        pillow_save(canvas, out_path, quality=quality)
        return {"out": out_path, "width": total_w, "height": total_h}

    if backend == "magick":
        magick_bin = find_magick()
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        has_labels = any(bool(it.get("label")) for it in items)
        rows = [items[i:i + max_per_row] for i in range(0, len(items), max_per_row)] if max_per_row > 0 else [items]
        with tempfile.TemporaryDirectory(prefix="pp_gal_") as tmpdir:
            row_files = []
            for r_idx, row in enumerate(rows):
                tile_files = []
                for t_idx, it in enumerate(row):
                    t_path = os.path.join(tmpdir, "r%d_t%d.png" % (r_idx, t_idx))
                    t_cmd = [
                        magick_bin, it["src"],
                        "-resize", "%dx%d" % (max_item_width, target_height),
                    ]
                    if has_labels and it.get("label"):
                        t_cmd += [
                            "-background", "white", "-gravity", "North",
                            "-splice", "0x42", "-pointsize", "22", "-fill", "#262626",
                            "-annotate", "+0+8", it["label"],
                        ]
                    t_cmd.append(t_path)
                    proc = subprocess.run(t_cmd, capture_output=True, text=True)
                    if proc.returncode != 0:
                        sys.exit("ImageMagick gallery tile failed: %s" % proc.stderr.strip())
                    tile_files.append(t_path)

                r_path = os.path.join(tmpdir, "row_%d.png" % r_idx)
                r_cmd = [magick_bin] + tile_files + [
                    "-background", "white",
                    "-gravity", "West", "-splice", "%dx0" % gap,
                    "-gravity", "Center", "+append",
                    "-gravity", "West", "-chop", "%dx0" % gap,
                    r_path,
                ]
                proc = subprocess.run(r_cmd, capture_output=True, text=True)
                if proc.returncode != 0:
                    sys.exit("ImageMagick gallery row failed: %s" % proc.stderr.strip())
                row_files.append(r_path)

            f_cmd = [magick_bin] + row_files
            if len(row_files) > 1:
                f_cmd += [
                    "-background", "white",
                    "-gravity", "North", "-splice", "0x%d" % gap,
                    "-gravity", "NorthWest", "-append",
                    "-gravity", "North", "-chop", "0x%d" % gap,
                ]
            f_cmd += ["-gravity", "Center", "-bordercolor", "white", "-border", "%dx%d" % (margin, margin), "-quality", str(quality), out_path]
            proc = subprocess.run(f_cmd, capture_output=True, text=True)
            if proc.returncode != 0:
                sys.exit("ImageMagick gallery composite failed: %s" % proc.stderr.strip())
        info = get_image_infos([out_path], "magick")[0]
        return {"out": out_path, "width": info["width"], "height": info["height"]}

    sys.exit("Unsupported backend: %s" % backend)


# --------------------------------------------------------------------------- Subcommand handlers

def cmd_fetch_zip(args):
    os.makedirs(args.out_dir, exist_ok=True)
    src = args.source
    tmp_zip = None
    if src.startswith("http://") or src.startswith("https://"):
        fd, tmp_zip = tempfile.mkstemp(suffix=".zip", prefix="pp_pages_")
        os.close(fd)
        downloaded = False
        try:
            req = urllib.request.Request(src, headers={"User-Agent": "Paperpile-FigureTools/1.0"})
            with urllib.request.urlopen(req, timeout=60) as resp, open(tmp_zip, "wb") as out_f:
                shutil.copyfileobj(resp, out_f)
            downloaded = True
        except (urllib.error.URLError, OSError) as exc:
            if shutil.which("curl"):
                proc = subprocess.run(["curl", "-fsSL", src, "-o", tmp_zip], capture_output=True, text=True)
                if proc.returncode == 0:
                    downloaded = True
                else:
                    sys.exit("Error downloading ZIP via urllib (%s) and curl (%s)" % (exc, proc.stderr.strip()))
            else:
                sys.exit("Error downloading ZIP: %s" % exc)
        if not downloaded:
            sys.exit("Error: failed to download %s" % src)
        zip_path = tmp_zip
    else:
        if not os.path.isfile(src):
            sys.exit("Error: ZIP file not found: %s" % src)
        zip_path = src

    extracted_images = []
    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            for member in zf.namelist():
                safe_name = os.path.basename(member)
                if not safe_name:
                    continue
                dest = os.path.join(args.out_dir, safe_name)
                with zf.open(member) as src_f, open(dest, "wb") as dst_f:
                    shutil.copyfileobj(src_f, dst_f)
                if safe_name.lower().endswith((".jpg", ".jpeg", ".png")):
                    extracted_images.append(dest)
    finally:
        if tmp_zip and os.path.exists(tmp_zip):
            os.remove(tmp_zip)

    extracted_images.sort()
    backend = select_backend(args.backend)
    infos = get_image_infos(extracted_images, backend) if extracted_images else []
    manifest_path = os.path.join(args.out_dir, "manifest.json")
    manifest = None
    if os.path.isfile(manifest_path):
        with open(manifest_path, encoding="utf-8") as handle:
            manifest = json.load(handle)

    if args.json:
        print(json.dumps({"out_dir": os.path.abspath(args.out_dir), "images": infos, "manifest": manifest}, indent=2))
    else:
        print("Extracted %d image(s) to %s (backend=%s):" % (len(infos), os.path.abspath(args.out_dir), backend))
        for item in infos:
            print("  %s  (%dx%d)" % (item["path"], item["width"], item["height"]))


def cmd_info(args):
    backend = select_backend(args.backend)
    infos = get_image_infos(args.images, backend)
    if args.json:
        print(json.dumps(infos, indent=2))
    else:
        for item in infos:
            size_kb = os.path.getsize(item["path"]) / 1024.0
            print("%s: %dx%d (%.1f KB, backend=%s)" % (item["path"], item["width"], item["height"], size_kb, backend))


def cmd_grid(args):
    backend = select_backend(args.backend)
    step = 50 if args.fine and args.step == 100 else args.step
    minor = 25 if args.fine else max(10, step // 2)
    res = run_grid_op(args.image, args.out, step, minor, args.quality, backend)
    print("Wrote coordinate grid (0..1000, step=%d, minor=%d): %s (%dx%d, backend=%s)" % (
        step, minor, res["path"], res["width"], res["height"], backend
    ))


def cmd_crop(args):
    backend = select_backend(args.backend)
    info = get_image_infos([args.image], backend)[0]
    w, h = info["width"], info["height"]
    raw_boxes = [parse_box_str(b) for b in args.box]
    px_boxes = [to_pixel_box(rb, w, h, args.coords) for rb in raw_boxes]
    pad = args.pad if args.pad is not None else (12 if args.trim else 0)
    res = run_crop_items([{
        "src": args.image,
        "boxes_px": px_boxes,
        "out": args.out,
        "trim": args.trim,
        "pad": pad,
        "gap": args.gap,
        "quality": args.quality,
    }], backend)[0]
    print("Cropped %s -> %s (%dx%d, backend=%s)" % (args.image, res["out"], res["width"], res["height"], backend))


def cmd_crop_batch(args):
    backend = select_backend(args.backend)
    with open(args.spec, encoding="utf-8") as handle:
        spec = json.load(handle)
    default_coords = spec.get("coords", "norm1000")
    default_trim = bool(spec.get("trim", False))
    default_pad = spec.get("pad")
    default_gap = int(spec.get("gap", 16))
    default_quality = int(spec.get("quality", 92))

    raw_items = spec.get("items", [])
    if not raw_items:
        sys.exit("Error: crop-batch spec contains no 'items'.")

    unique_srcs = sorted({it["src"] for it in raw_items})
    dim_map = {d["path"]: (d["width"], d["height"]) for d in get_image_infos(unique_srcs, backend)}

    prepared = []
    for it in raw_items:
        src = it["src"]
        w, h = dim_map[src]
        coords = it.get("coords", default_coords)
        boxes = it.get("boxes") or ([it["box"]] if "box" in it else None)
        if not boxes:
            sys.exit("Error: item %r needs 'box' or 'boxes'" % (it,))
        px_boxes = [to_pixel_box(b, w, h, coords) for b in boxes]
        trim = bool(it.get("trim", default_trim))
        pad = it.get("pad", default_pad)
        if pad is None:
            pad = 12 if trim else 0
        prepared.append({
            "src": src,
            "boxes_px": px_boxes,
            "out": it["out"],
            "trim": trim,
            "pad": int(pad),
            "gap": int(it.get("gap", default_gap)),
            "quality": int(it.get("quality", default_quality)),
        })

    results = run_crop_items(prepared, backend)
    for res in results:
        print("Cropped -> %s (%dx%d, backend=%s)" % (res["out"], res["width"], res["height"], backend))


def cmd_gallery(args):
    backend = select_backend(args.backend)
    labels = []
    if args.label:
        labels.extend(args.label)
    elif args.labels:
        sep = "|" if "|" in args.labels else ","
        labels.extend([s.strip() for s in args.labels.split(sep)])

    if labels and len(labels) != len(args.images):
        sys.exit("Error: got %d label(s) for %d image(s)" % (len(labels), len(args.images)))

    items = [
        {"src": img, "label": (labels[i] if labels else None)}
        for i, img in enumerate(args.images)
    ]
    res = run_gallery_op(
        items=items,
        out_path=args.out,
        target_height=args.target_height,
        max_item_width=args.max_item_width,
        max_per_row=args.max_per_row,
        gap=args.gap,
        margin=args.margin,
        quality=args.quality,
        backend=backend,
    )
    print("Built gallery (%d images) -> %s (%dx%d, backend=%s)" % (
        len(items), res["out"], res["width"], res["height"], backend
    ))


def interpolate_axis(p, axis):
    p1 = float(axis["p1"])
    p2 = float(axis["p2"])
    v1 = float(axis["v1"])
    v2 = float(axis["v2"])
    scale = axis.get("scale", "linear").lower()
    if abs(p2 - p1) < 1e-9:
        sys.exit("Error: axis p1 and p2 cannot be identical (%s)" % axis)
    t = (float(p) - p1) / (p2 - p1)
    if scale in ("log", "log10"):
        if v1 <= 0 or v2 <= 0:
            sys.exit("Error: log10 axis values must be > 0 (got v1=%s, v2=%s)" % (v1, v2))
        lv1, lv2 = math.log10(v1), math.log10(v2)
        return 10.0 ** (lv1 + t * (lv2 - lv1))
    if scale == "linear":
        return v1 + t * (v2 - v1)
    sys.exit("Error: unsupported axis scale '%s' (use 'linear' or 'log10')" % scale)


def fmt_num(val):
    if val is None:
        return ""
    aval = abs(val)
    if aval == 0:
        return "0"
    if aval >= 1000 or aval < 0.01:
        return "%.4g" % val
    if aval >= 100:
        return "%.1f" % val
    if aval >= 10:
        return "%.2f" % val
    return "%.3g" % val


def cmd_calibrate(args):
    """Interpolate plot data points from pixel or norm1000 coordinates.

    Spec JSON schema:
    {
      "x_axis": {"name": "Time (h)", "p1": 140, "v1": 0, "p2": 910, "v2": 24, "scale": "linear"},
      "y_axis": {"name": "Response (%)", "p1": 860, "v1": 0, "p2": 110, "v2": 100, "scale": "linear"},
      "tolerance_units": 3,
      "points": [
        {"series": "Control", "label": "t=12h", "x": 525, "y": 485, "y_err_top": 450, "y_err_bottom": 520}
      ]
    }
    `x_axis` is optional (omit for categorical bar/box plots).
    """
    with open(args.spec, encoding="utf-8") as handle:
        spec = json.load(handle)

    x_axis = spec.get("x_axis")
    y_axis = spec.get("y_axis")
    if not y_axis:
        sys.exit("Error: calibrate spec requires 'y_axis'.")
    tol = float(spec.get("tolerance_units", 3.0))
    points = spec.get("points", [])
    if not points:
        sys.exit("Error: calibrate spec requires a non-empty 'points' list.")

    has_series = any("series" in pt for pt in points)
    has_label = any("label" in pt for pt in points)
    has_x = x_axis is not None and any("x" in pt for pt in points)
    has_err = any("y_err_top" in pt or "y_err_bottom" in pt for pt in points)

    x_name = x_axis.get("name", "X (est.)") if x_axis else "Category"
    y_name = y_axis.get("name", "Y (est.)")

    headers = []
    if has_series:
        headers.append("Series")
    if has_label:
        headers.append("Label")
    if has_x:
        headers.append(x_name)
    headers.append(y_name + " (visual est.)")
    headers.append("Reading precision (±)")
    if has_err:
        headers.append("Error bar range (est.)")

    rows = []
    for pt in points:
        row = []
        if has_series:
            row.append(str(pt.get("series", "")))
        if has_label:
            row.append(str(pt.get("label", "")))
        if has_x:
            xv = interpolate_axis(pt["x"], x_axis)
            row.append("~" + fmt_num(xv))
        yv = interpolate_axis(pt["y"], y_axis)
        y_plus = interpolate_axis(float(pt["y"]) - tol, y_axis)
        y_minus = interpolate_axis(float(pt["y"]) + tol, y_axis)
        half_span = abs(y_plus - y_minus) / 2.0
        row.append("~" + fmt_num(yv))
        row.append("±" + fmt_num(half_span))
        if has_err:
            if "y_err_top" in pt and "y_err_bottom" in pt:
                et = interpolate_axis(pt["y_err_top"], y_axis)
                eb = interpolate_axis(pt["y_err_bottom"], y_axis)
                lo, hi = min(et, eb), max(et, eb)
                row.append("~%s to ~%s" % (fmt_num(lo), fmt_num(hi)))
            else:
                row.append("")
        rows.append(row)

    if args.csv:
        os.makedirs(os.path.dirname(os.path.abspath(args.csv)), exist_ok=True)
        with open(args.csv, "w", newline="", encoding="utf-8") as csv_f:
            writer = csv.writer(csv_f)
            writer.writerow(headers)
            writer.writerows(rows)
        sys.stderr.write("Wrote calibrated CSV (%d rows) to %s\n" % (len(rows), args.csv))

    print("| " + " | ".join(headers) + " |")
    print("| " + " | ".join(["---"] * len(headers)) + " |")
    for r in rows:
        print("| " + " | ".join(r) + " |")


# --------------------------------------------------------------------------- CLI parser

def build_parser():
    parser = argparse.ArgumentParser(
        description="Crop figures, overlay 0..1000 grids, build galleries, and calibrate plot axes."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    def add_backend(p):
        p.add_argument(
            "--backend",
            choices=["auto", "pillow", "macos", "magick"],
            default="auto",
            help="Image processing backend (default: auto).",
        )

    p_zip = sub.add_parser("fetch-zip", help="Download or unpack a get_page_images DOWNLOAD ZIP.")
    p_zip.add_argument("source", help="Signed HTTPS download URL or local .zip path.")
    p_zip.add_argument("--out-dir", required=True, help="Directory to extract page JPEGs into.")
    p_zip.add_argument("--json", action="store_true", help="Emit JSON summary.")
    add_backend(p_zip)
    p_zip.set_defaults(func=cmd_fetch_zip)

    p_info = sub.add_parser("info", help="Print pixel dimensions of one or more images.")
    p_info.add_argument("images", nargs="+", help="Image paths.")
    p_info.add_argument("--json", action="store_true", help="Emit JSON.")
    add_backend(p_info)
    p_info.set_defaults(func=cmd_info)

    p_grid = sub.add_parser("grid", help="Overlay a 0..1000 coordinate ruler grid on an image.")
    p_grid.add_argument("image", help="Source image path.")
    p_grid.add_argument("--out", required=True, help="Output grid image path.")
    p_grid.add_argument("--step", type=int, default=100, help="Major grid interval in 0..1000 units (default: 100).")
    p_grid.add_argument("--fine", action="store_true", help="Use denser 50/25 grid intervals (useful for plot digitization).")
    p_grid.add_argument("--quality", type=int, default=92, help="JPEG quality 1-100 (default: 92).")
    add_backend(p_grid)
    p_grid.set_defaults(func=cmd_grid)

    p_crop = sub.add_parser("crop", help="Crop one box (or vertically stack multiple --box regions) from an image.")
    p_crop.add_argument("image", help="Source page image path.")
    p_crop.add_argument("--box", action="append", required=True, help="Bounding box x0,y0,x1,y1 (repeatable to stack regions).")
    p_crop.add_argument("--out", required=True, help="Output cropped image path.")
    p_crop.add_argument(
        "--coords",
        choices=["norm1000", "frac", "px", "auto"],
        default="auto",
        help="Coordinate space: norm1000 (0..1000, default), frac (0..1), or px.",
    )
    p_crop.add_argument("--trim", action="store_true", help="Auto-trim outer white margins around cropped artwork.")
    p_crop.add_argument("--pad", type=int, default=None, help="White border padding in pixels (default: 12 with --trim, else 0).")
    p_crop.add_argument("--gap", type=int, default=16, help="Vertical gap in pixels when stacking multiple --box regions.")
    p_crop.add_argument("--quality", type=int, default=92, help="JPEG quality 1-100 (default: 92).")
    add_backend(p_crop)
    p_crop.set_defaults(func=cmd_crop)

    p_batch = sub.add_parser("crop-batch", help="Batch-crop multiple figures or sub-panels from a JSON spec.")
    p_batch.add_argument("spec", help="Path to JSON batch specification.")
    add_backend(p_batch)
    p_batch.set_defaults(func=cmd_crop_batch)

    p_gal = sub.add_parser("gallery", help="Composite cropped figures into a clean horizontal gallery (or multi-row grid).")
    p_gal.add_argument("images", nargs="+", help="Cropped figure paths in display order.")
    p_gal.add_argument("--out", required=True, help="Output gallery image path.")
    p_gal.add_argument("--label", action="append", help="Header label per image (repeat once per image).")
    p_gal.add_argument("--labels", help="Comma- or pipe-separated labels for all images (e.g. 'Figure 1,Figure 2').")
    p_gal.add_argument("--target-height", type=int, default=900, help="Target figure height in pixels (default: 900).")
    p_gal.add_argument("--max-item-width", type=int, default=1600, help="Maximum scaled width per figure in pixels (default: 1600).")
    p_gal.add_argument("--max-per-row", type=int, default=0, help="Wrap into rows of N figures (default: 0 = single horizontal strip).")
    p_gal.add_argument("--gap", type=int, default=48, help="Gap between figures in pixels (default: 48).")
    p_gal.add_argument("--margin", type=int, default=44, help="Outer canvas margin in pixels (default: 44).")
    p_gal.add_argument("--quality", type=int, default=92, help="JPEG quality 1-100 (default: 92).")
    add_backend(p_gal)
    p_gal.set_defaults(func=cmd_gallery)

    p_cal = sub.add_parser("calibrate", help="Interpolate linear or log10 plot data points from a JSON spec.")
    p_cal.add_argument("spec", help="Path to JSON calibration spec.")
    p_cal.add_argument("--csv", help="Optional path to write calibrated data as CSV.")
    p_cal.set_defaults(func=cmd_calibrate)

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
