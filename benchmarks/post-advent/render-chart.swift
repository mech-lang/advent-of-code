import AppKit

for source in CommandLine.arguments.dropFirst() {
    let input = URL(fileURLWithPath: source)
    guard let image = NSImage(contentsOf: input) else { fatalError("Invalid SVG") }
    let width = Int(image.size.width.rounded(.up)) * 2
    let height = Int(image.size.height.rounded(.up)) * 2
    guard let canvas = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: width,
        pixelsHigh: height, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
        colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0),
        let context = NSGraphicsContext(bitmapImageRep: canvas) else { fatalError("Invalid canvas") }
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = context
    image.draw(in: NSRect(x: 0, y: 0, width: width, height: height))
    NSGraphicsContext.restoreGraphicsState()
    guard let data = canvas.representation(using: .png, properties: [:]) else {
        fatalError("PNG encoding failed")
    }
    try data.write(to: input.deletingPathExtension().appendingPathExtension("png"))
}
