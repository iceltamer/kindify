import {continueRender, delayRender, interpolate, staticFile, Easing} from 'remotion';
import C from '../config.json';
export {C};
export const FONT = 'CairoLocal';
if (typeof document !== 'undefined') {
  const h = delayRender('Cairo font');
  Promise.all([['cairo-arabic-wght-normal.woff2', 'U+0600-06FF,U+0750-077F,U+08A0-08FF,U+FB50-FDFF,U+FE70-FEFC'], ['cairo-latin-wght-normal.woff2', 'U+0000-00FF,U+2000-206F']].map(async ([f, r]) => {
    const face = new FontFace(FONT, `url(${staticFile('fonts/' + f)})`, {weight: '200 1000', unicodeRange: r}); document.fonts.add(await face.load());
  })).then(() => continueRender(h));
}
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
/** Eased keyframes: [[frame, value], ...] */
export const kf = (f: number, k: number[][]) => interpolate(f, k.map((x) => x[0]), k.map((x) => x[1]), {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.sin)});
export const ramp = (f: number, a: number, b: number) => interpolate(f, [a, b], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic)});
export const out = (f: number, a: number, b: number) => interpolate(f, [a, b], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic)});
export const rnd = (n: number) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
// Breathing phase is the integral of breathRate, so sound (scripts/make_audio.py) and shoulders use the same clock.
const phase: number[] = []; { let p = 0; for (let i = 0; i < C.frames; i++) { phase.push(p); p += interpolate(i, C.breathRate.map((x) => x[0]), C.breathRate.map((x) => x[1]), {extrapolateRight: 'clamp'}) / C.fps; } }
export const breath = (f: number) => {
  const [i0, i1] = C.sigh.inhale, [e0, e1] = C.sigh.exhale;
  if (f >= C.scenes.s7[0]) {
    if (f < i0) return 0.35 + 0.22 * Math.sin((f - i0) / 13) * (1 - ramp(f, i0 - 14, i0)) - 0.2 * ramp(f, i0 - 14, i0);
    if (f < e0) return lerp(0.15, 1.75, ramp(f, i0, i1));
    if (f < e1 + 6) return lerp(1.75, -0.35, ramp(f, e0, e1));
    return -0.35 + 0.35 * (0.5 - 0.5 * Math.cos((f - e1 - 6) / 20));
  }
  return 0.5 - 0.5 * Math.cos(2 * Math.PI * phase[Math.min(Math.max(0, Math.floor(f)), C.frames - 1)]);
};
