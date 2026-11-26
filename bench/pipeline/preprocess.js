// Cleans up photographed / scanned sheet music before recognition.
// Usage: osascript -l JavaScript preprocess.js <input.pdf|png|jpg|tif> <output.tif>
// Writes a multi-page grayscale TIFF: even lighting, white paper, dark ink.
// Uses only frameworks built into macOS (PDFKit, Core Image, AppKit).
// BENCH COPY of src/preprocess.js: only change is an optional leading '--dpi N' argument
// (PDF rasterisation resolution, default 300 as in the app).
ObjC.import('AppKit');
ObjC.import('Quartz');
ObjC.import('CoreImage');

function log(s) { $.NSFileHandle.fileHandleWithStandardError.writeData($(s + '\n').dataUsingEncoding($.NSUTF8StringEncoding)); }

const ctx = $.CIContext.contextWithOptions($({}));

function filter(name, params) {
  const f = $.CIFilter.filterWithName(name);
  f.setDefaults;
  for (const k in params) f.setValueForKey(params[k], k);
  return f.outputImage;
}

// Load every page as a CGImage. PDF pages are rendered at 300 dpi.
let DPI = 300;
function loadPages(path) {
  const url = $.NSURL.fileURLWithPath(path);
  const pages = [];
  if (path.toLowerCase().endsWith('.pdf')) {
    const doc = $.PDFDocument.alloc.initWithURL(url);
    if (!doc || doc.isNil()) throw new Error('Cannot open PDF');
    for (let i = 0; i < doc.pageCount; i++) {
      const page = doc.pageAtIndex(i);
      const b = page.boundsForBox($.kPDFDisplayBoxMediaBox);
      const scale = DPI / 72;
      const w = Math.round(b.size.width * scale), h = Math.round(b.size.height * scale);
      const rep = $.NSBitmapImageRep.alloc.initWithBitmapDataPlanesPixelsWidePixelsHighBitsPerSampleSamplesPerPixelHasAlphaIsPlanarColorSpaceNameBytesPerRowBitsPerPixel(
        null, w, h, 8, 4, true, false, $.NSDeviceRGBColorSpace, 0, 0);
      const g = $.NSGraphicsContext.graphicsContextWithBitmapImageRep(rep);
      $.NSGraphicsContext.saveGraphicsState;
      $.NSGraphicsContext.setCurrentContext(g);
      const cg = g.CGContext;
      $.CGContextSetRGBFillColor(cg, 1, 1, 1, 1);
      $.CGContextFillRect(cg, $.CGRectMake(0, 0, w, h));
      $.CGContextScaleCTM(cg, scale, scale);
      $.CGContextTranslateCTM(cg, -b.origin.x, -b.origin.y);
      page.drawWithBoxToContext($.kPDFDisplayBoxMediaBox, cg);
      $.NSGraphicsContext.restoreGraphicsState;
      pages.push($.CIImage.alloc.initWithBitmapImageRep(rep));
    }
  } else {
    const img = $.CIImage.imageWithContentsOfURL(url);
    if (!img || img.isNil()) throw new Error('Cannot open image');
    pages.push(img);
  }
  return pages;
}

function clean(img) {
  const ext = img.extent;
  const H = Math.max(ext.size.width, ext.size.height);
  // 1. Grayscale
  let gray = filter('CIColorControls', { inputImage: img, inputSaturation: 0, inputBrightness: 0, inputContrast: 1 });
  // 2. Estimate the paper (background) brightness everywhere: erase the ink with a
  //    morphological max filter, then smooth. This captures shadows and tints.
  const r = Math.max(8, Math.round(H / 120));
  let bg = filter('CIMorphologyMaximum', { inputImage: gray, inputRadius: r });
  bg = filter('CIGaussianBlur', { inputImage: bg, inputRadius: r * 2 }).imageByCroppingToRect(ext);
  // 3. Divide image by background -> paper becomes uniformly white
  let norm = filter('CIDivideBlendMode', { inputImage: bg, inputBackgroundImage: gray }).imageByCroppingToRect(ext);
  // 4. Push light grays to white and darken ink
  norm = filter('CIToneCurve', {
    inputImage: norm,
    inputPoint0: $.CIVector.vectorWithXY(0.0, 0.0),
    inputPoint1: $.CIVector.vectorWithXY(0.45, 0.05),
    inputPoint2: $.CIVector.vectorWithXY(0.70, 0.45),
    inputPoint3: $.CIVector.vectorWithXY(0.85, 0.95),
    inputPoint4: $.CIVector.vectorWithXY(1.0, 1.0),
  });
  const cg = ctx.createCGImageFromRect(norm, ext);
  const rgb = $.NSBitmapImageRep.alloc.initWithCGImage(cg);
  const grayRep = rgb.bitmapImageRepByConvertingToColorSpaceRenderingIntent($.NSColorSpace.deviceGrayColorSpace, 0);
  return straighten(straighten(grayRep));   // second pass removes leftover bend
}

// ---------- Pixel transfer between AppKit and JavaScript ----------
const B64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
const B64I = new Int16Array(128).fill(-1); for (let i = 0; i < 64; i++) B64I[B64.charCodeAt(i)] = i;
function b64decode(s) {
  let n = s.length; while (s[n - 1] === '=') n--;
  const out = new Uint8Array((n * 3) >> 2); let o = 0, buf = 0, bits = 0;
  for (let i = 0; i < n; i++) { buf = (buf << 6) | B64I[s.charCodeAt(i)]; bits += 6; if (bits >= 8) { bits -= 8; out[o++] = (buf >> bits) & 255; } }
  return out;
}
function b64encode(u) {
  const parts = []; const CH = 3 * 16384;
  for (let start = 0; start < u.length; start += CH) {
    let s = ''; const end = Math.min(u.length, start + CH);
    for (let i = start; i < end; i += 3) {
      const a = u[i], b = i + 1 < end ? u[i + 1] : 0, c = i + 2 < end ? u[i + 2] : 0, t = (a << 16) | (b << 8) | c;
      s += B64[t >> 18] + B64[(t >> 12) & 63] + (i + 1 < end ? B64[(t >> 6) & 63] : '=') + (i + 2 < end ? B64[t & 63] : '=');
    }
    parts.push(s);
  }
  return parts.join('');
}
// JXA can't touch raw pixel pointers, so pixels travel as an in-memory BMP file.
function repToPixels(rep) {
  const bmp = b64decode(rep.representationUsingTypeProperties($.NSBitmapImageFileTypeBMP, $({})).base64EncodedStringWithOptions(0).js);
  const dv = new DataView(bmp.buffer);
  const off = dv.getUint32(10, true), w = dv.getInt32(18, true), hs = dv.getInt32(22, true), bpp = dv.getUint16(28, true);
  const h = Math.abs(hs), Bpp = bpp >> 3, bpr = Math.ceil((w * bpp) / 32) * 4;
  const px = new Uint8Array(w * h);
  for (let y = 0; y < h; y++) {
    const src = off + (hs > 0 ? h - 1 - y : y) * bpr, dst = y * w;   // BMP rows are bottom-up
    if (Bpp === 1) px.set(bmp.subarray(src, src + w), dst);
    else for (let x = 0; x < w; x++) { const i = src + x * Bpp; px[dst + x] = (bmp[i] + bmp[i + 1] + bmp[i + 2]) / 3; }
  }
  return { w, h, px };
}
function pixelsToRep(w, h, px) {
  const bpr = Math.ceil(w / 4) * 4, off = 54 + 1024, size = off + bpr * h;
  const bmp = new Uint8Array(size), dv = new DataView(bmp.buffer);
  bmp[0] = 66; bmp[1] = 77; dv.setUint32(2, size, true); dv.setUint32(10, off, true);
  dv.setUint32(14, 40, true); dv.setInt32(18, w, true); dv.setInt32(22, h, true);
  dv.setUint16(26, 1, true); dv.setUint16(28, 8, true); dv.setUint32(34, bpr * h, true);
  dv.setInt32(38, 11811, true); dv.setInt32(42, 11811, true); dv.setUint32(46, 256, true);
  for (let i = 0; i < 256; i++) { bmp[54 + 4 * i] = bmp[55 + 4 * i] = bmp[56 + 4 * i] = i; }
  for (let y = 0; y < h; y++) bmp.set(px.subarray(y * w, y * w + w), off + (h - 1 - y) * bpr);
  const data = $.NSData.alloc.initWithBase64EncodedStringOptions($(b64encode(bmp)), 0);
  const rgb = $.NSBitmapImageRep.imageRepWithData(data);
  return rgb.bitmapImageRepByConvertingToColorSpaceRenderingIntent($.NSColorSpace.deviceGrayColorSpace, 0);
}

// ---------- Page-curl correction ----------
// Staff lines should be straight and horizontal. We split the page into vertical
// strips, measure how far the staff lines in each strip are shifted up/down
// compared with the neighbouring strip, and shift the pixels back.
function straighten(rep) {
  const { w, h, px } = repToPixels(rep);
  const S = 24, sw = Math.floor(w / S);
  // Row "line-ness" profile for each strip: fraction of dark pixels, squared
  const prof = [];
  for (let s = 0; s < S; s++) {
    const p = new Float32Array(h), x0 = s * sw;
    for (let y = 0; y < h; y++) {
      let c = 0; const row = y * w + x0;
      for (let x = 0; x < sw; x++) if (px[row + x] < 128) c++;
      const f = c / sw; p[y] = f > 0.5 ? f * f : 0;   // keep only long horizontal runs
    }
    prof.push(p);
  }
  // Shift between adjacent strips, measured in overlapping vertical windows
  const step = 50, win = 300, R = 14;
  const nW = Math.ceil(h / step);
  const rel = []; // rel[s][k]: shift of strip s vs strip s-1 toward the centre, NaN if unknown
  const c = Math.floor(S / 2);
  for (let s = 0; s < S; s++) {
    const arr = new Float32Array(nW).fill(NaN); rel.push(arr);
    if (s === c) { arr.fill(0); continue; }
    const a = prof[s], b = prof[s < c ? s + 1 : s - 1];
    for (let k = 0; k < nW; k++) {
      const yc = k * step, y0 = Math.max(R, yc - win / 2), y1 = Math.min(h - R, yc + win / 2);
      let ea = 0, eb = 0; for (let y = y0; y < y1; y++) { ea += a[y] * a[y]; eb += b[y] * b[y]; }
      if (ea < 3 || eb < 3) continue;           // fewer than ~3 staff lines here
      let best = -1, bd = 0, sc = new Float32Array(2 * R + 1);
      for (let d = -R; d <= R; d++) {
        let v = 0; for (let y = y0; y < y1; y++) v += a[y + d] * b[y];
        sc[d + R] = v; if (v > best) { best = v; bd = d; }
      }
      if (best < 0.5 * Math.sqrt(ea * eb) || Math.abs(bd) === R) continue;
      // sub-pixel refinement
      const i = bd + R, l = sc[i - 1], m = sc[i], r = sc[i + 1];
      const den = l - 2 * m + r; arr[k] = bd + (den < 0 ? 0.5 * (l - r) / den : 0);
    }
  }
  // Fill gaps along each strip by linear interpolation; no data at all -> 0
  for (let s = 0; s < S; s++) {
    const a = rel[s], known = [];
    for (let k = 0; k < nW; k++) if (!isNaN(a[k])) known.push(k);
    if (!known.length) { a.fill(0); continue; }
    for (let k = 0; k < nW; k++) {
      if (!isNaN(a[k])) continue;
      let j = 0; while (j < known.length && known[j] < k) j++;
      if (j === 0) a[k] = a[known[0]]; else if (j === known.length) a[k] = a[known[j - 1]];
      else { const k0 = known[j - 1], k1 = known[j]; a[k] = a[k0] + (a[k1] - a[k0]) * (k - k0) / (k1 - k0); }
    }
  }
  // Accumulate from the centre strip outward -> absolute shift per strip
  const D = []; for (let s = 0; s < S; s++) D.push(new Float32Array(nW));
  for (let s = c + 1; s < S; s++) for (let k = 0; k < nW; k++) D[s][k] = D[s - 1][k] + rel[s][k];
  for (let s = c - 1; s >= 0; s--) for (let k = 0; k < nW; k++) D[s][k] = D[s + 1][k] + rel[s][k];
  // Smooth vertically
  for (let s = 0; s < S; s++) {
    const a = D[s], t = Float32Array.from(a);
    for (let k = 0; k < nW; k++) { let v = 0, n = 0; for (let j = k - 3; j <= k + 3; j++) if (j >= 0 && j < nW) { v += t[j]; n++; } a[k] = v / n; }
  }
  let maxShift = 0; for (const a of D) for (const v of a) maxShift = Math.max(maxShift, Math.abs(v));
  log('  page curl: max shift ' + maxShift.toFixed(1) + ' px');
  if (maxShift < 1.5) return rep;   // already flat
  // Remap: out(x, y) = in(x, y + D(x, y)), bilinear in the shift grid, linear in y
  const out = new Uint8Array(w * h);
  const colS = new Float32Array(w), colF = new Float32Array(w);
  for (let x = 0; x < w; x++) {
    const sp = Math.min(S - 1, Math.max(0, (x - sw / 2) / sw));
    colS[x] = Math.min(S - 2, Math.floor(sp)); colF[x] = sp - colS[x];
  }
  for (let y = 0; y < h; y++) {
    const kp = Math.min(nW - 1, y / step), k0 = Math.min(nW - 2, Math.floor(kp)), kf = kp - k0;
    for (let x = 0; x < w; x++) {
      const s0 = colS[x], f = colF[x];
      const d0 = D[s0][k0] * (1 - kf) + D[s0][k0 + 1] * kf;
      const d1 = D[s0 + 1][k0] * (1 - kf) + D[s0 + 1][k0 + 1] * kf;
      const sy = y + d0 * (1 - f) + d1 * f;
      const y0 = Math.floor(sy), fy = sy - y0;
      if (y0 < 0 || y0 + 1 >= h) { out[y * w + x] = 255; continue; }
      out[y * w + x] = px[y0 * w + x] * (1 - fy) + px[(y0 + 1) * w + x] * fy;
    }
  }
  return pixelsToRep(w, h, out);
}

// Saves the untouched pages as PNG files (page-001.png, ...) into a folder.
function exportRawPages(pages, dir) {
  pages.forEach((p, i) => {
    const cg = ctx.createCGImageFromRect(p, p.extent);
    const rep = $.NSBitmapImageRep.alloc.initWithCGImage(cg);
    const png = rep.representationUsingTypeProperties($.NSBitmapImageFileTypePNG, $({}));
    const name = dir + '/page-' + String(i + 1).padStart(3, '0') + '.png';
    if (!png.writeToFileAtomically(name, true)) throw new Error('Cannot write ' + name);
  });
}

// Modes:
//   preprocess.js <input> <output.tif>        cleaned multi-page TIFF (for Audiveris)
//   preprocess.js --pages <input> <folder>    untouched pages as PNGs (for homr)
function run(argv) {
  argv = Array.from(argv);
  if (argv[0] === '--dpi') { DPI = parseFloat(argv[1]); argv = argv.slice(2); }
  if (argv[0] === '--pages') {
    exportRawPages(loadPages(argv[1]), argv[2]);
    return '';
  }
  const [inPath, outPath] = argv;
  const pages = loadPages(inPath);
  const reps = $.NSMutableArray.array;
  pages.forEach((p, i) => { reps.addObject(clean(p)); log('page ' + (i + 1) + ' cleaned'); });
  const data = $.NSBitmapImageRep.TIFFRepresentationOfImageRepsInArrayUsingCompressionFactor(reps, $.NSTIFFCompressionLZW, 0);
  if (!data.writeToFileAtomically(outPath, true)) throw new Error('Cannot write ' + outPath);
  return '';
}
