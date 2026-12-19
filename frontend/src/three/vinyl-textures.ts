import * as THREE from "three";

// All vinyl textures are drawn in code: no image files, and the grooves stay sharp at any size

const TRACKS = 5;

/** colour, roughness and anisotropy maps for one side of a 12" record */
export function makeGrooveTextures(size = 1024) {
  const c = size / 2;
  const deadwax = c * 0.4; // smooth ring near the label, where the matrix number lives
  const leadIn = c * 0.975;
  const trackW = (leadIn - deadwax) / TRACKS;
  const inGap = (r: number) => (r - deadwax) % trackW > trackW * 0.965;

  // colour: almost black with tiny variation between grooves
  const color = document.createElement("canvas");
  color.width = color.height = size;
  const g = color.getContext("2d")!;
  g.fillStyle = "#0c0c0c";
  g.fillRect(0, 0, size, size);
  g.lineWidth = 0.7;
  for (let r = deadwax; r < leadIn; r += 1.15) {
    if (inGap(r)) continue;
    const v = 13 + Math.random() * 9;
    g.strokeStyle = `rgb(${v},${v},${v})`;
    g.beginPath();
    g.arc(c, c, r, 0, Math.PI * 2);
    g.stroke();
  }

  // roughness: grooves scatter light, gaps between tracks and the dead wax are glossy
  const rough = document.createElement("canvas");
  rough.width = rough.height = size;
  const rg = rough.getContext("2d")!;
  rg.fillStyle = "rgb(60,60,60)";
  rg.fillRect(0, 0, size, size);
  rg.lineWidth = 1.2;
  for (let r = deadwax; r < leadIn; r += 1.2) {
    const v = inGap(r) ? 45 : 120 + Math.random() * 25;
    rg.strokeStyle = `rgb(${v},${v},${v})`;
    rg.beginPath();
    rg.arc(c, c, r, 0, Math.PI * 2);
    rg.stroke();
  }

  // anisotropy: direction is the tangent of the groove circle, this gives the famous light "bow tie"
  const n = 512;
  const data = new Uint8Array(n * n * 4);
  const h = n / 2;
  for (let j = 0; j < n; j++) {
    for (let i = 0; i < n; i++) {
      const x = i - h;
      const y = j - h; // DataTexture rows go bottom to top, same as uv.v
      const r = Math.hypot(x, y) || 1;
      const k = (j * n + i) * 4;
      data[k] = (-y / r) * 127.5 + 127.5;
      data[k + 1] = (x / r) * 127.5 + 127.5;
      const rr = r * (c / h);
      data[k + 2] = rr > deadwax && rr < leadIn && !inGap(rr) ? 255 : 40;
      data[k + 3] = 255;
    }
  }

  const map = new THREE.CanvasTexture(color);
  map.colorSpace = THREE.SRGBColorSpace;
  map.anisotropy = 8;
  const roughnessMap = new THREE.CanvasTexture(rough);
  roughnessMap.anisotropy = 8;
  const anisotropyMap = new THREE.DataTexture(data, n, n);
  anisotropyMap.needsUpdate = true;
  return { map, roughnessMap, anisotropyMap };
}

function isLight(hex: string) {
  const v = parseInt(hex.slice(1), 16);
  return ((v >> 16) & 255) * 0.299 + ((v >> 8) & 255) * 0.587 + (v & 255) * 0.114 > 150;
}

/** paper label: colour, title, artist, side and the spindle hole */
export function makeLabelTexture(bg: string, title: string, artist: string, side = "A") {
  const s = 512;
  const cv = document.createElement("canvas");
  cv.width = cv.height = s;
  const g = cv.getContext("2d")!;
  const ink = isLight(bg) ? "#141414" : "#f3efe6";
  g.fillStyle = bg;
  g.beginPath();
  g.arc(s / 2, s / 2, s / 2, 0, Math.PI * 2);
  g.fill();

  g.strokeStyle = ink;
  g.globalAlpha = 0.25;
  g.lineWidth = 2;
  g.beginPath();
  g.arc(s / 2, s / 2, s / 2 - 22, 0, Math.PI * 2);
  g.stroke();
  g.globalAlpha = 1;

  g.fillStyle = ink;
  g.textAlign = "center";
  g.font = "500 30px 'Inter Tight Variable', sans-serif";
  g.fillText("deadwax", s / 2, 120);
  g.font = "300 34px 'Inter Tight Variable', sans-serif";
  g.fillText(title.length > 24 ? title.slice(0, 23) + "…" : title, s / 2, 345);
  g.font = "400 22px 'JetBrains Mono', monospace";
  g.globalAlpha = 0.75;
  g.fillText(artist.toUpperCase(), s / 2, 385);
  g.fillText(`SIDE ${side} · 33⅓ RPM`, s / 2, 430);
  g.globalAlpha = 1;

  // spindle hole
  g.fillStyle = "#050505";
  g.beginPath();
  g.arc(s / 2, s / 2, 12, 0, Math.PI * 2);
  g.fill();

  const t = new THREE.CanvasTexture(cv);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}
