// Typeset the Figure 3A workflow and Figure S6A color key and marker axis on macOS.
// Run from the repository root with Swift and a checkout containing the source commit.
// swift figures/current_manuscript/render_marker_labels.swift OUTPUT_DIRECTORY
import AppKit
import CryptoKit
import CoreText
import ImageIO

let source = "7d736af0372061890efd9866e13d4db5e4d04c61"
let output = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
try FileManager.default.createDirectory(at: output, withIntermediateDirectories: true)
struct Label {
    let bounds: CGRect
    let text: String
    let size: CGFloat
    let baseline: CGFloat
    init(_ x: Int, _ y: Int, _ w: Int, _ h: Int, _ baseline: CGFloat, _ size: CGFloat, _ text: String) {
        self.bounds = CGRect(x: x, y: y, width: w, height: h)
        self.text = text
        self.size = size
        self.baseline = baseline
    }
}

// The frozen dot plot has one column per marker in the B004 profile order.
func drawMarkerAxis(_ canvas: CGContext) throws {
    let path = "data/frozen/clustering47_primary_20261108/marker_columns.json"
    let markers = try JSONDecoder().decode([String].self, from: Data(contentsOf: URL(fileURLWithPath: path)))
    precondition(markers.count == 47 && Set(markers).count == 47)
    let font = NSFont(name: "Arial", size: 45)!
    let top = CGFloat(canvas.height) - 1550
    let pitch: CGFloat = 68.256
    canvas.setFillColor(gray: 1, alpha: 1)
    canvas.fill(CGRect(x: 665, y: top - 195, width: 3210, height: 200))
    for (index, marker) in markers.enumerated() {
        let line = CTLineCreateWithAttributedString(NSAttributedString(string: marker,
            attributes: [.font: font, .foregroundColor: NSColor.black]))
        let bounds = CTLineGetBoundsWithOptions(line, [.useGlyphPathBounds])
        precondition(bounds.height < pitch - 8 && bounds.width < 360)
        canvas.saveGState()
        canvas.translateBy(x: (699.5 + CGFloat(index) * pitch).rounded(), y: top)
        canvas.rotate(by: .pi / 2)
        canvas.textPosition = CGPoint(x: -bounds.maxX, y: -bounds.midY)
        CTLineDraw(line, canvas)
        canvas.restoreGState()
    }
}

func render(_ number: String, _ hash: String, _ labels: [Label]) throws {
    let name = "Figure_\(number).png"
    let command = Process()
    command.executableURL = URL(fileURLWithPath: "/usr/bin/git")
    command.arguments = ["show", "\(source):figures/current_manuscript/PNG/\(name)"]
    let pipe = Pipe()
    command.standardOutput = pipe
    try command.run()
    let data = pipe.fileHandleForReading.readDataToEndOfFile()
    command.waitUntilExit()
    precondition(command.terminationStatus == 0 && SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined() == hash)
    let input = CGImageSourceCreateWithData(data as CFData, nil)!
    let panels = CGImageSourceCreateImageAtIndex(input, 0, nil)!
    let canvas = CGContext(data: nil, width: panels.width, height: panels.height,
        bitsPerComponent: 8, bytesPerRow: panels.width * 4, space: CGColorSpaceCreateDeviceRGB(),
        bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
    canvas.draw(panels, in: CGRect(x: 0, y: 0, width: panels.width, height: panels.height))
    let height = CGFloat(panels.height)
    for label in labels {
        var box = label.bounds
        box.origin.y = height - box.maxY
        let font = NSFont(name: "Arial", size: label.size)!
        let line = CTLineCreateWithAttributedString(NSAttributedString(string: label.text,
            attributes: [.font: font, .foregroundColor: NSColor.black]))
        let extent = CTLineGetBoundsWithOptions(line, [.useGlyphPathBounds])
        let origin = CGPoint(x: (box.midX - extent.midX).rounded(), y: height - label.baseline)
        precondition(box.contains(extent.offsetBy(dx: origin.x, dy: origin.y)))
        canvas.setFillColor(gray: 1, alpha: 1)
        canvas.fill(box)
        canvas.textPosition = origin
        CTLineDraw(line, canvas)
    }
    if number == "S6" { try drawMarkerAxis(canvas) }
    let target = CGImageDestinationCreateWithURL(output.appendingPathComponent(name) as CFURL, "public.png" as CFString, 1, nil)!
    CGImageDestinationAddImage(target, canvas.makeImage()!, [kCGImagePropertyDPIWidth: 440, kCGImagePropertyDPIHeight: 440] as CFDictionary)
    precondition(CGImageDestinationFinalize(target))
}

try render("3", "0606a5bc1c8d740c9291abbe9f54facfda25a0c73f91aedfa5ad097e0488672f", [
    Label(1487, 25, 620, 85, 82, 51, "47 markers per cluster"),
    Label(2213, 25, 680, 85, 82, 51, "Marker representations"),
    Label(1517, 275, 560, 75, 334, 51, "Marker means"),
    Label(1517, 350, 560, 69, 396, 51, "Positive fractions"),
    Label(2283, 275, 540, 75, 334, 51, "Cluster 1"),
    Label(2283, 350, 540, 69, 396, 51, "Cluster 2, …")
])
try render("S6", "0d428849cbfe190c64cae93c2523b441c263db0b3daf33496a2764040e7e4499", [
    Label(1106, 59, 600, 60, 109, 47, "Marker means")
])
