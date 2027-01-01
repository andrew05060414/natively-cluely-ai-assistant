// Persistent Apple Vision OCR worker. Reads one JSON request per stdin line:
//   {"id": "...", "image": "/abs/path.png", "level": "accurate"|"fast", "correction": false, "words": true}
// Writes one JSON response per line with line + word geometry in ORIGINAL image pixels,
// TOP-LEFT origin ([x_min, y_min, x_max, y_max]); raw Vision normalized boxes are kept too.
import Foundation
import Vision
import ImageIO
import CoreGraphics

func nowMs() -> Double { Double(DispatchTime.now().uptimeNanoseconds) / 1e6 }

func loadImage(_ path: String) -> CGImage? {
    guard let src = CGImageSourceCreateWithURL(URL(fileURLWithPath: path) as CFURL, nil) else { return nil }
    return CGImageSourceCreateImageAtIndex(src, 0, nil)
}

func toPx(_ r: CGRect, _ w: Int, _ h: Int) -> [Double] {
    // Vision: normalized, origin bottom-left. Convert to top-left pixel coords.
    let x0 = Double(r.minX) * Double(w), x1 = Double(r.maxX) * Double(w)
    let y0 = (1.0 - Double(r.maxY)) * Double(h), y1 = (1.0 - Double(r.minY)) * Double(h)
    return [max(0, x0), max(0, y0), min(Double(w), x1), min(Double(h), y1)]
}

let encoder = JSONSerialization.self
FileHandle.standardError.write("apple_vision worker ready\n".data(using: .utf8)!)
print("{\"ready\":true}"); fflush(stdout)

while let line = readLine() {
    guard let data = line.data(using: .utf8),
          let req = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else { continue }
    let id = req["id"] as? String ?? ""
    let path = req["image"] as? String ?? ""
    let level = req["level"] as? String ?? "accurate"
    let correction = req["correction"] as? Bool ?? false
    let wantWords = req["words"] as? Bool ?? true
    var resp: [String: Any] = ["id": id]
    let t0 = nowMs()
    guard let img = loadImage(path) else {
        resp["error"] = "cannot load image"; 
        if let o = try? JSONSerialization.data(withJSONObject: resp), let s = String(data: o, encoding: .utf8) { print(s); fflush(stdout) }
        continue
    }
    let t1 = nowMs()
    let w = img.width, h = img.height
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = (level == "fast") ? .fast : .accurate
    request.usesLanguageCorrection = correction
    request.recognitionLanguages = ["en-US"]
    request.automaticallyDetectsLanguage = false
    if #available(macOS 13.0, *) { request.revision = VNRecognizeTextRequestRevision3 }
    let handler = VNImageRequestHandler(cgImage: img, options: [:])
    var lines: [[String: Any]] = []
    do {
        try handler.perform([request])
        for obs in request.results ?? [] {
            guard let cand = obs.topCandidates(1).first else { continue }
            var item: [String: Any] = [
                "text": cand.string,
                "confidence": Double(cand.confidence),
                "bbox": toPx(obs.boundingBox, w, h),
                "raw_norm_bbox_bl": [Double(obs.boundingBox.minX), Double(obs.boundingBox.minY), Double(obs.boundingBox.width), Double(obs.boundingBox.height)],
            ]
            if wantWords {
                var words: [[String: Any]] = []
                let s = cand.string
                var idx = s.startIndex
                while idx < s.endIndex {
                    // split on spaces, keep each token's box
                    while idx < s.endIndex && s[idx] == " " { idx = s.index(after: idx) }
                    if idx >= s.endIndex { break }
                    var end = idx
                    while end < s.endIndex && s[end] != " " { end = s.index(after: end) }
                    if let box = try? cand.boundingBox(for: idx..<end) {
                        words.append(["text": String(s[idx..<end]), "bbox": toPx(box.boundingBox, w, h)])
                    }
                    idx = end
                }
                item["words"] = words
            }
            lines.append(item)
        }
    } catch {
        resp["error"] = "\(error)"
    }
    let t2 = nowMs()
    resp["width"] = w; resp["height"] = h
    resp["lines"] = lines
    resp["timings_ms"] = ["image_io": t1 - t0, "recognize": t2 - t1, "total": t2 - t0]
    resp["config"] = ["level": level, "correction": correction, "revision": 3]
    if let o = try? JSONSerialization.data(withJSONObject: resp), let s = String(data: o, encoding: .utf8) { print(s); fflush(stdout) }
}
