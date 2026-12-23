import React from 'react';
import {breath, clamp, kf, lerp, ramp, rnd, C} from './lib';

export type Pose = {b: number; hate: number; smile: number; lid: number; gx: number; gy: number; hands: number; droop: number; lean: number; tilt: number; worry: number; mouse: number; type: number; tremble: number};
const BLINKS = [28, 104, 158, 345, 372, 418, 476, 540, 588, 634, 676, 712, 1512, 1540, 1668, 1735];
export const poseAt = (f: number): Pose => {
  const blink = Math.max(0, ...BLINKS.map((b) => 1 - Math.abs(f - b) / 3.2));
  const closed = f < 1200 ? ramp(f, 744, 760) : f < 1600 ? 1 - ramp(f, 1470, 1492) : 0;
  const soft = 0.55 * ramp(f, 1580, 1596) * (1 - ramp(f, 1622, 1640));
  const hands = f < 1200 ? kf(f, [[590, 0], [672, 1]]) : 1 - ramp(f, 1488, 1536);
  const hate = f < 1200 ? kf(f, [[268, 0], [388, 0.32], [560, 0.7], [700, 1]]) : 1 - ramp(f, 1446, 1552);
  const saccade = (rnd(Math.floor(f / 23)) - 0.5) * 2, sv = (rnd(Math.floor(f / 23) + 50) - 0.5);
  return {
    b: breath(f), hate, hands,
    smile: f < 1200 ? kf(f, [[0, 0.3], [62, 0.3], [82, 0.85], [322, 0.8], [368, -0.35], [560, -0.7], [700, -1]]) : kf(f, [[1440, -0.7], [1545, -0.1], [1596, 0.1], [1630, 0.8]]),
    lid: Math.max(blink, closed, soft),
    gx: lerp(saccade * 3, saccade * 7, hate) + kf(f, [[60, 0], [70, 3], [100, 0]]), gy: 5 + sv * 4 - 7 * ramp(f, 1500, 1530),
    droop: f < 1200 ? kf(f, [[320, 0], [400, 10], [600, 22]]) : 22 * (1 - ramp(f, 1582, 1636)) - 4 * ramp(f, 1582, 1636),
    lean: f < 1200 ? kf(f, [[430, 0], [690, 1]]) : 1 - ramp(f, 1490, 1545),
    tilt: Math.sin(f / 47) * 1.3 + (f < 1200 ? kf(f, [[320, 0], [370, -2.5], [600, 1], [690, 3]]) : kf(f, [[1440, 3], [1545, 0], [1640, -3]])),
    worry: f < 1200 ? kf(f, [[322, 0], [372, 0.6], [640, 1]]) : 1 - ramp(f, 1500, 1590),
    mouse: kf(f, [[78, 0], [122, 1]]), type: f < 54 ? 1 : 0, tremble: f < 1200 ? kf(f, [[600, 0], [700, 1]]) : 1 - ramp(f, 1440, 1500),
  };
};

type P = [number, number];
/** Tapered capsule from a to b. */
const limb = (a: P, b: P, ra: number, rb: number) => {
  const an = Math.atan2(b[1] - a[1], b[0] - a[0]), n: P = [-Math.sin(an), Math.cos(an)];
  return `M${a[0] + n[0] * ra},${a[1] + n[1] * ra} A${ra},${ra} 0 1 1 ${a[0] - n[0] * ra},${a[1] - n[1] * ra} L${b[0] - n[0] * rb},${b[1] - n[1] * rb} A${rb},${rb} 0 1 1 ${b[0] + n[0] * rb},${b[1] + n[1] * rb}Z`;
};
const SK = '#c98d68', SKD = '#a2643f', SKL = '#e6b18c', HAIR = '#2a1b22', HAIRL = '#5d3d42', HOOD = '#d59b45', HOODD = '#a5692a', HOODL = '#edbf73';

const curls: [number, number, number][] = [];
for (let i = 0; i <= 12; i++) { const a = Math.PI * (1.06 - (i / 12) * 1.12); curls.push([Math.cos(a) * 99, -48 - Math.sin(a) * 72, 30 + rnd(i) * 11]); }
for (let i = 0; i <= 7; i++) { const a = Math.PI * (0.9 - (i / 7) * 0.8); curls.push([Math.cos(a) * 62, -52 - Math.sin(a) * 62, 34 + rnd(i + 30) * 8]); }
const fringe: [number, number, number][] = [[-84, -62, 25], [-58, -78, 27], [-28, -84, 26], [4, -82, 27], [36, -86, 27], [64, -74, 26], [86, -56, 23]];
export const HairBack: React.FC = () => <g fill={HAIR}><ellipse cx={0} cy={-34} rx={112} ry={96} />{curls.map(([x, y, r], i) => <circle key={i} cx={x} cy={y} r={r} />)}<circle cx={-104} cy={-8} r={25} /><circle cx={104} cy={-8} r={25} /></g>;
export const HairShine: React.FC<{o?: number}> = ({o = 0.8}) => <g fill="none" stroke={HAIRL} strokeWidth={4} strokeLinecap="round" opacity={o}>
  {[...curls, ...fringe].map(([x, y, r], i) => { const s = rnd(i + 9) * 1.4 - 2.6, q = r * 0.62; return <path key={i} d={`M${x + Math.cos(s) * q},${y + Math.sin(s) * q} A${q},${q} 0 0 1 ${x + Math.cos(s + 1.5) * q},${y + Math.sin(s + 1.5) * q}`} opacity={0.35 + rnd(i) * 0.6} />; })}</g>;

const Eye: React.FC<{s: 1 | -1; p: Pose}> = ({s, p}) => {
  const open = 1 - p.lid, w = 21, up = lerp(4, -14 - p.worry * 1.5 + Math.max(0, p.smile) * 1.5, open), lo = lerp(5, 9 - Math.max(0, p.smile) * 2.5, open);
  const shape = `M${-w},1 C${-w * 0.55},${up} ${w * 0.55},${up} ${w},0 C${w * 0.5},${lo} ${-w * 0.5},${lo} ${-w},1Z`, id = `eye${s}`;
  return <g transform={`translate(${s * 41},4) scale(${s},1)`}>
    <path d={`M-25,-6 C-12,${up - 9} 12,${up - 9} 25,-5`} fill="none" stroke={SKD} strokeWidth={2.5} opacity={0.6} />
    <clipPath id={id}><path d={shape} /></clipPath>
    <path d={shape} fill="#fbf4ef" />
    <g clipPath={`url(#${id})`}><g transform={`translate(${s * p.gx},${p.gy * 0.5 - 1})`}><circle r={11.2} fill="#4a2b1c" /><circle r={9} fill="#7b4a2c" /><circle r={5.2} fill="#160d0c" /><circle cx={s * 3.4} cy={-4} r={3.1} fill="#fff" /><circle cx={s * -3.5} cy={4} r={1.6} fill="#fff" opacity={0.6} /></g>
      <path d={`M${-w},-1 C${-w * 0.55},${up + 5} ${w * 0.55},${up + 5} ${w},0`} fill="none" stroke="#6b3b2a" strokeWidth={6} opacity={0.28} /></g>
    <path d={`M${-w - 1},2 C${-w * 0.55},${up - 1} ${w * 0.55},${up - 1} ${w + 4},-2`} fill="none" stroke="#24141a" strokeWidth={4.6} strokeLinecap="round" />
    {p.lid > 0.7 && <path d={`M${w - 4},3 L${w + 3},7 M${w - 11},5 L${w - 7},10`} stroke="#24141a" strokeWidth={2.6} strokeLinecap="round" />}
    <path d={`M-24,${-31 - p.worry * 9} C-10,${-39 - p.worry * 3} 12,${-38 + p.worry * 3} 27,${-28 + p.worry * 5}`} fill="none" stroke={HAIR} strokeWidth={8} strokeLinecap="round" transform={`translate(0,${-Math.max(0, p.smile) * 3 + p.lid * 2})`} />
  </g>;
};
const Hand: React.FC<{s: 1 | -1; curl: number}> = ({s, curl}) => <g transform={`scale(${s},1)`}>
  {/* back of a cupped hand; +x is away from the face */}
  <g stroke={SKD} strokeLinecap="round" fill="none">{[[-17, -1], [-5, -8], [8, -8], [19, 0]].map(([x, y], i) => <path key={i} d={`M${x * 0.9},${y} Q${x * 1.05 - 3},${y - 28} ${x * 0.8 - 14 * curl},${y - 52 + i * 2}`} strokeWidth={18} />)}<path d="M-18,20 Q-40,10 -41,-12" strokeWidth={18} /></g>
  <g stroke={SK} strokeLinecap="round" fill="none">{[[-17, -1], [-5, -8], [8, -8], [19, 0]].map(([x, y], i) => <path key={i} d={`M${x * 0.9},${y} Q${x * 1.05 - 3},${y - 28} ${x * 0.8 - 14 * curl},${y - 52 + i * 2}`} strokeWidth={14.5} />)}<path d="M-18,20 Q-40,10 -41,-12" strokeWidth={14.5} /></g>
  <path d="M-27,2 C-26,-14 26,-14 28,2 C30,24 20,46 14,52 L-14,52 C-22,42 -28,24 -27,2Z" fill={SK} />
  <g stroke={SKD} strokeWidth={2} opacity={0.5} fill="none">{[-10, 1, 13].map((x) => <path key={x} d={`M${x},-6 q1,8 0,13`} />)}</g>
  <path d="M10,-6 C28,-2 26,26 13,50" stroke={SKL} strokeWidth={5} opacity={0.45} fill="none" strokeLinecap="round" />
</g>;

export const geometry = (p: Pose, f: number) => {
  const sh = -p.b * 7 + p.droop, tr = p.tremble * Math.sin(f * 1.9) * 1.1;
  return {sh, head: [tr + p.lean * 4, 398 + sh * 0.55 + p.lean * 46] as P, hs: 1 + p.lean * 0.05};
};
/** Body drawn behind the desk. Origin: x = body centre, y = scene pixels. */
export const Body: React.FC<{p: Pose; f: number}> = ({p, f}) => {
  const {sh, head, hs} = geometry(p, f), k = 1 + p.b * 0.012, m = p.smile, ch = clamp(p.b, 0, 1.8);
  const mouthY = 74, mw = 25 + Math.max(0, m) * 9 - Math.max(0, -m) * 3, cr = m * 10;
  const exhale = f > C.sigh.exhale[0] - 4 && f < C.sigh.exhale[1] ? ramp(f, C.sigh.exhale[0] - 4, C.sigh.exhale[0] + 8) * (1 - ramp(f, C.sigh.exhale[1] - 26, C.sigh.exhale[1])) : 0;
  const mo = Math.max(exhale * 9, p.tremble * (2 + 4 * p.b));
  return <g>
    <defs>
      <linearGradient id="hood" x1="0" x2="1"><stop offset="0" stopColor={HOODD} /><stop offset="0.45" stopColor={HOOD} /><stop offset="1" stopColor={HOODL} /></linearGradient>
      <linearGradient id="skin" x1="0" x2="1"><stop offset="0" stopColor="#b3754f" /><stop offset="0.5" stopColor={SK} /><stop offset="1" stopColor={SKL} /></linearGradient>
      <linearGradient id="neck" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#8f5434" /><stop offset="1" stopColor={SK} /></linearGradient>
      <radialGradient id="blush"><stop offset="0" stopColor="#d9604f" stopOpacity="0.45" /><stop offset="1" stopColor="#d9604f" stopOpacity="0" /></radialGradient>
      <radialGradient id="glowUp" cx="0.5" cy="1.05" r="0.9"><stop offset="0" stopColor="#fff" stopOpacity="0.42" /><stop offset="1" stopColor="#fff" stopOpacity="0" /></radialGradient>
    </defs>
    <g transform={`translate(0,${sh}) `}>
      <path d="M-112,585 C-128,500 -70,482 0,482 C70,482 128,500 112,585 C80,622 -80,622 -112,585Z" fill={HOODD} />
    </g>
    <path d={`M-40,${470 + sh * 0.5 + p.lean * 40} L-46,${590 + sh} Q0,${632 + sh} 46,${590 + sh} L40,${470 + sh * 0.5 + p.lean * 40}Z`} fill="url(#neck)" />
    <g transform={`translate(0,${900}) scale(${k},1) translate(0,-900)`}>
      <path d={`M-52,${566 + sh} C-90,${584 + sh} -160,${590 + sh} -196,${642 + sh} C-222,${700 + sh * 0.6} -214,820 -216,960 L216,960 C214,820 222,${700 + sh * 0.6} 196,${642 + sh} C160,${590 + sh} 90,${584 + sh} 52,${566 + sh} C40,${618 + sh} -40,${618 + sh} -52,${566 + sh}Z`} fill="url(#hood)" />
      <path d={`M-104,${572 + sh} C-80,${634 + sh} -30,${652 + sh} 0,${654 + sh} C30,${652 + sh} 80,${634 + sh} 104,${572 + sh} C70,${560 + sh} 56,${560 + sh} 50,${566 + sh} C40,${618 + sh} -40,${618 + sh} -50,${566 + sh} C-56,${560 + sh} -70,${560 + sh} -104,${572 + sh}Z`} fill={HOOD} stroke={HOODD} strokeWidth={3} />
      <g stroke="#f7ead2" strokeWidth={6} strokeLinecap="round" fill="none"><path d={`M-34,${640 + sh} q-6,${38 + ch * 3} 2,74`} /><path d={`M34,${640 + sh} q8,${36 + ch * 3} 0,66`} /></g>
      <g stroke={HOODD} strokeWidth={4} opacity={0.5} fill="none" strokeLinecap="round"><path d={`M-150,${690 + sh} q26,70 14,150`} /><path d={`M150,${690 + sh} q-26,70 -14,150`} /></g>
    </g>
    <g transform={`translate(${head[0]},${head[1]}) rotate(${p.tilt},0,120) scale(${hs})`}>
      <HairBack />
      {[-1, 1].map((s) => <g key={s} transform={`translate(${s * 96},14) scale(${s},1)`}><path d="M-6,-24 C18,-34 24,-4 12,16 C6,28 -6,26 -8,18Z" fill={s < 0 ? '#b3754f' : SKL} /><path d="M2,-14 C12,-16 12,2 4,10" stroke={SKD} strokeWidth={3} fill="none" opacity={0.6} /></g>)}
      <path d="M-93,-44 C-98,24 -88,74 -52,110 C-28,133 28,133 52,110 C88,74 98,24 93,-44 C92,-124 -92,-124 -93,-44Z" fill="url(#skin)" />
      <clipPath id="faceClip"><path d="M-93,-44 C-98,24 -88,74 -52,110 C-28,133 28,133 52,110 C88,74 98,24 93,-44 C92,-124 -92,-124 -93,-44Z" /></clipPath>
      <g clipPath="url(#faceClip)">
        <path d="M-110,-90 C-50,-50 50,-50 110,-90 L110,-46 C60,-36 -60,-36 -110,-46Z" fill="#7d4730" opacity={0.35} />
        <path d="M-100,-60 C-96,40 -70,90 -20,132 L-110,140Z" fill="#8a4f36" opacity={0.22} />
        <ellipse cx={-54} cy={46} rx={30} ry={20} fill="url(#blush)" opacity={0.5 + Math.max(0, m) * 0.5} /><ellipse cx={54} cy={46} rx={30} ry={20} fill="url(#blush)" opacity={0.5 + Math.max(0, m) * 0.5} />
        <rect x={-110} y={-20} width={220} height={160} fill="url(#glowUp)" opacity={0.75} />
      </g>
      <Eye s={-1} p={p} /><Eye s={1} p={p} />
      <path d="M-3,8 C-6,26 -14,38 -10,44 C-6,49 7,49 11,44" fill="none" stroke={SKD} strokeWidth={3.6} strokeLinecap="round" />
      <path d="M5,6 C7,22 9,30 8,36" fill="none" stroke={SKL} strokeWidth={4} strokeLinecap="round" opacity={0.7} />
      {mo > 0.8 ? <path d={`M${-mw * 0.6},${mouthY - cr * 0.2} Q0,${mouthY - 4 - mo * 0.5} ${mw * 0.6},${mouthY - cr * 0.2} Q0,${mouthY + mo * 1.9 + 3} ${-mw * 0.6},${mouthY - cr * 0.2}Z`} fill="#5d2424" stroke="#8d4636" strokeWidth={3.4} strokeLinejoin="round" />
        : <><path d={`M${-mw},${mouthY - cr * 0.55} Q0,${mouthY + cr * 1.25} ${mw},${mouthY - cr * 0.55}`} fill="none" stroke="#7d3529" strokeWidth={4.6} strokeLinecap="round" />
          <path d={`M-10,${mouthY + 13 + cr * 0.5} q10,4 20,0`} fill="none" stroke={SKD} strokeWidth={3} opacity={0.5} strokeLinecap="round" />
          {m > 0.45 && <path d={`M${-mw - 5},${mouthY - 11} q-4,6 0,11 M${mw + 5},${mouthY - 11} q4,6 0,11`} fill="none" stroke={SKD} strokeWidth={2.8} opacity={0.55} strokeLinecap="round" />}</>}
      <g fill={HAIR}>{fringe.map(([x, y, r], i) => <circle key={i} cx={x} cy={y} r={r} />)}<path d="M-108,-60 C-60,-130 60,-130 108,-60 L96,-84 L0,-116 L-96,-84Z" /></g>
      <HairShine />
    </g>
  </g>;
};
/** Arms and hands, drawn above the desk. */
export const Arms: React.FC<{p: Pose; f: number; side: 1 | -1}> = ({p, f, side: s}) => {
  const {sh, head, hs} = geometry(p, f), t = p.hands;
  const S: P = [s * 170, 646 + sh];
  const typ = p.type * Math.abs(Math.sin(f * 0.75 + s)) * 7;
  const restH: P = s < 0 ? [-318 + p.mouse * 34, 902 - p.mouse * 14] : [118, 876 - typ];
  const restE: P = s < 0 ? [-262, 806 + sh * 0.4] : [252, 812 + sh * 0.4];
  const ang = (p.tilt * Math.PI) / 180, hx = s * 112 * hs, hy = 14 * hs;
  const upH: P = [head[0] + hx * Math.cos(ang) - (hy - 120) * Math.sin(ang), head[1] + 120 + hx * Math.sin(ang) + (hy - 120) * Math.cos(ang)];
  const arc = Math.sin(Math.PI * t) * 46;
  const H: P = [lerp(restH[0], upH[0], t) + s * arc, lerp(restH[1], upH[1], t)], E: P = [lerp(restE[0], s * 268, t) + s * arc * 0.5, lerp(restE[1], 772 + sh * 0.5, t)];
  const rot = lerp(s < 0 ? 176 : -120, s * 6 + p.tilt, t);
  const a = ((rot + 90) * Math.PI) / 180, W: P = [H[0] + Math.cos(a) * 52, H[1] + Math.sin(a) * 52];
  const base = s < 0 ? '#b0752f' : '#e0ab58', hi = s < 0 ? '#c78c40' : HOODL, M: P = [lerp(S[0], E[0], 0.55), lerp(S[1], E[1], 0.55)];
  const off = (q: P, d: number): P => [q[0] + d, q[1] - d * 0.4];
  return <g>
    <path d={limb(S, E, 47, 41)} fill={base} /><path d={limb(off(M, 8), off(E, 8), 24, 22)} fill={hi} opacity={0.5} filter="url(#soft)" />
    <g transform={`translate(${H[0]},${H[1]}) rotate(${rot})`}><Hand s={s} curl={t} /></g>
    <path d={limb(E, W, 41, 29)} fill={base} stroke="#8a5520" strokeOpacity={0.25} strokeWidth={2} /><path d={limb(off(E, 7), off(W, 6), 24, 15)} fill={hi} opacity={0.55} filter="url(#soft)" />
    <path d={limb([lerp(E[0], W[0], 0.9), lerp(E[1], W[1], 0.9)], W, 31, 30)} fill={HOODD} opacity={0.7} />
  </g>;
};
export const BackView: React.FC<{b: number; droop: number}> = ({b, droop}) => { const y = -b * 5 + droop; return <g>
  <path d={`M-330,640 C-330,${300 + y} -230,${230 + y} -110,${196 + y} L110,${196 + y} C230,${230 + y} 330,${300 + y} 330,640Z`} fill="#6e4720" />
  <path d={`M-128,${190 + y} C-120,${110 + y} 120,${110 + y} 128,${190 + y} C150,${290 + y} 60,${330 + y} 0,${334 + y} C-60,${330 + y} -150,${290 + y} -128,${190 + y}Z`} fill="#8a5a28" stroke="#5a3916" strokeWidth={4} />
  <g transform={`translate(0,${y * 0.5}) scale(1.12)`}><path d="M-42,60 L-46,150 L46,150 L42,60Z" fill="#7b4a30" /><ellipse cx={-101} cy={8} rx={12} ry={24} fill="#8f5a3c" /><ellipse cx={101} cy={8} rx={12} ry={24} fill="#a86c48" /><HairBack /><ellipse cx={0} cy={6} rx={96} ry={88} fill={HAIR} /><HairShine o={0.55} /></g>
</g>; };
