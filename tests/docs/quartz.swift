import AppKit
let html = try! Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1]))
let s = NSAttributedString(html: html, options: [.characterEncoding: String.Encoding.utf8.rawValue], documentAttributes: nil)!
let fs = CTFramesetterCreateWithAttributedString(s)
var box = CGRect(x: 0, y: 0, width: 595, height: 842)
let c = CGContext(URL(fileURLWithPath: CommandLine.arguments[2]) as CFURL, mediaBox: &box, nil)!
var at = 0
while at < s.length {
  c.beginPDFPage(nil)
  let f = CTFramesetterCreateFrame(fs, CFRange(location: at, length: 0), CGPath(rect: box.insetBy(dx: 56, dy: 60), transform: nil), nil)
  CTFrameDraw(f, c); c.endPDFPage()
  let n = CTFrameGetVisibleStringRange(f).length
  if n == 0 { break }
  at += n
}
c.closePDF()
