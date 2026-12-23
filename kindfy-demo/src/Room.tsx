import React from 'react';
import {AbsoluteFill} from 'remotion';
import {Arms, Body, Pose} from './Character';
import {lerp} from './lib';
export type Cam = {x: number; y: number; z: number};
/** Parallax plane. d: 0 = far wall, 1 = character, >1 = foreground. */
export const Plane: React.FC<{cam: Cam; d: number; style?: React.CSSProperties; children: React.ReactNode}> = ({cam, d, style, children}) => {
  const s = 1 + (cam.z - 1) * (0.5 + 0.5 * d);
  return <AbsoluteFill style={{transform: `translate(960px,540px) scale(${s}) translate(${-960 - (cam.x - 960) * (0.6 + 0.4 * d)}px,${-540 - (cam.y - 540) * (0.6 + 0.4 * d)}px)`, transformOrigin: '0 0', ...style}}>{children}</AbsoluteFill>;
};
const Svg: React.FC<{children: React.ReactNode}> = ({children}) => <svg width={1920} height={1080} viewBox="0 0 1920 1080" style={{overflow: 'visible', position: 'absolute'}}>{children}</svg>;
export const CX = 900;

const Wall: React.FC<{f: number}> = ({f}) => <Svg>
  <defs>
    <linearGradient id="wall" x1="0" x2="1" y1="0" y2="0.3"><stop offset="0" stopColor="#4b3a63" /><stop offset="0.55" stopColor="#7a5570" /><stop offset="1" stopColor="#a87362" /></linearGradient>
    <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#2c2f63" /><stop offset="0.6" stopColor="#8a5a8c" /><stop offset="1" stopColor="#f0a070" /></linearGradient>
    <linearGradient id="curt" x1="0" x2="1"><stop offset="0" stopColor="#6d4f7d" /><stop offset="0.3" stopColor="#8d6b98" /><stop offset="0.55" stopColor="#6a4c79" /><stop offset="0.8" stopColor="#9273a0" /><stop offset="1" stopColor="#5b4068" /></linearGradient>
    <radialGradient id="lampWall"><stop offset="0" stopColor="#ffd08a" stopOpacity="0.95" /><stop offset="0.4" stopColor="#ffb366" stopOpacity="0.4" /><stop offset="1" stopColor="#ffb366" stopOpacity="0" /></radialGradient>
  </defs>
  <rect x={-700} y={-500} width={3400} height={2100} fill="url(#wall)" />
  {/* window, dusk skyline */}
  <g transform="translate(130,60)">
    <rect x={-16} y={-16} width={432} height={522} rx={10} fill="#e9d3c4" /><rect width={400} height={490} fill="url(#sky)" />
    <circle cx={300} cy={120} r={26} fill="#fff1d6" opacity={0.9} />
    <g fill="#3a2c55">{[[0, 330, 70], [64, 290, 56], [116, 350, 80], [190, 270, 50], [236, 320, 76], [306, 300, 94]].map(([x, y, w], i) => <rect key={i} x={x} y={y} width={w} height={490 - y} />)}<path d="M205,270 q10,-46 20,0Z" /></g>
    <g fill="#ffd58a">{Array.from({length: 34}).map((_, i) => <rect key={i} x={8 + ((i * 47) % 384)} y={345 + ((i * 29) % 130)} width={7} height={9} opacity={0.35 + 0.5 * Math.abs(Math.sin(i * 3 + f / 160))} />)}</g>
    <path d="M200,0 V490 M0,235 H400" stroke="#e9d3c4" strokeWidth={12} /><rect x={-34} y={500} width={468} height={22} rx={6} fill="#f3e0d2" />
    <path d="M-60,-40 H60 C54,160 30,330 -14,540 H-60Z" fill="url(#curt)" /><path d="M460,-40 H345 C350,160 372,330 414,540 H460Z" fill="url(#curt)" /><rect x={-80} y={-48} width={560} height={14} rx={7} fill="#3b2a45" />
  </g>
  {/* frames */}
  <g transform="translate(1010,70)"><rect width={170} height={210} rx={6} fill="#f1ddc8" /><rect x={16} y={16} width={138} height={178} fill="#3f5a74" /><circle cx={100} cy={74} r={26} fill="#f3b562" /><path d="M16,194 V140 L62,96 L104,146 L126,122 L154,156 V194Z" fill="#24394f" /></g>
  <g transform="translate(1210,118)"><rect width={122} height={122} rx={6} fill="#2f2440" /><rect x={12} y={12} width={98} height={98} fill="#eac7a1" /><path d="M61,96 C22,66 28,34 48,34 C57,34 61,44 61,48 C61,44 65,34 74,34 C94,34 100,66 61,96Z" fill="#c9566a" /></g>
  {/* shelf */}
  <g transform="translate(1400,300)"><rect x={0} y={0} width={440} height={18} rx={4} fill="#5b382c" /><rect x={0} y={18} width={440} height={10} fill="#2b1822" opacity={0.35} />
    {[['#6c4fb0', 34, 130], ['#d98b4a', 26, 112], ['#3f7a80', 40, 142], ['#c9566a', 28, 120], ['#e7cfa8', 34, 134]].reduce<{x: number; e: React.ReactNode[]}>((a, [c, w, h], i) => { a.e.push(<g key={i}><rect x={a.x} y={-(h as number)} width={w as number} height={h as number} rx={3} fill={c as string} /><rect x={a.x + 5} y={-(h as number) + 18} width={(w as number) - 10} height={5} fill="#fff" opacity={0.4} /></g>); a.x += (w as number) + 3; return a; }, {x: 26, e: []}).e}
    <g transform="translate(318,0)"><path d="M-34,-52 H34 L26,0 H-26Z" fill="#e8dccf" /><g fill="none" stroke="#4f8a5b" strokeWidth={9} strokeLinecap="round">{[-60, -34, -8, 18, 44, 66].map((a, i) => <path key={i} d={`M0,-50 Q${a * 0.4},-110 ${a + Math.sin(f / 50 + i) * 2},${-120 + Math.abs(a) * 0.7}`} />)}</g><path d="M30,-46 q40,30 30,110 m-6,-40 q16,2 18,14" stroke="#5f9c69" strokeWidth={6} fill="none" strokeLinecap="round" /></g>
  </g>
  <circle cx={1490} cy={560} r={620} fill="url(#lampWall)" />
</Svg>;
const Chair = () => <Svg><g transform={`translate(${CX},0)`}><path d="M-235,960 V610 C-235,500 -160,470 0,470 C160,470 235,500 235,610 V960Z" fill="#2d2440" /><path d="M-205,960 V622 C-205,528 -140,500 0,500 C140,500 205,528 205,622 V960Z" fill="#41345c" /></g></Svg>;
const Desk = () => <Svg><defs><linearGradient id="desk" x1="0" y1="0" x2="1" y2="0.25"><stop offset="0" stopColor="#5a3527" /><stop offset="0.6" stopColor="#8d5638" /><stop offset="1" stopColor="#c07c4a" /></linearGradient><filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="9" /></filter><filter id="shadow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="14" /></filter></defs>
  <rect x={-700} y={812} width={3400} height={900} fill="url(#desk)" /><rect x={-700} y={812} width={3400} height={7} fill="#e2a873" opacity={0.6} />
  <g stroke="#3d2018" strokeOpacity={0.22} strokeWidth={3} fill="none">{[850, 893, 950, 1012, 1068].map((y, i) => <path key={y} d={`M-700,${y} C200,${y + 14 - i * 5} 1200,${y - 12 + i * 4} 2700,${y + 6}`} />)}</g>
  <ellipse cx={CX} cy={905} rx={300} ry={34} fill="#1d0f14" opacity={0.5} filter="url(#shadow)" />
</Svg>;
const Laptop: React.FC<{hate: number}> = ({hate}) => <g transform={`translate(${CX},0)`}>
  <defs><linearGradient id="lid" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#8f93a8" /><stop offset="0.5" stopColor="#c3c6d4" /><stop offset="1" stopColor="#8b8398" /></linearGradient></defs>
  <path d="M-196,896 H196 L212,914 H-212Z" fill="#6d6f82" /><path d="M-212,914 H212 V920 Q212,924 204,924 H-204 Q-212,924 -212,920Z" fill="#46475a" />
  <path d="M-172,682 Q-171,668 -157,668 H157 Q171,668 172,682 L188,898 H-188Z" fill="url(#lid)" />
  <path d="M-172,682 Q-171,668 -157,668 H157 Q171,668 172,682" fill="none" stroke={hate > 0.4 ? '#ff9c94' : '#fff6e4'} strokeWidth={5} opacity={0.95} />
  <circle cx={0} cy={782} r={19} fill="#7a7c92" /><circle cx={0} cy={782} r={9} fill="#c3c6d4" />
  <g transform="translate(98,850) rotate(-8)"><rect x={-28} y={-18} width={56} height={36} rx={8} fill="#f3b562" /><path d="M0,10 C-14,0 -11,-10 -5,-10 C-1,-10 0,-6 0,-5 C0,-6 1,-10 5,-10 C11,-10 14,0 0,10Z" fill="#fff" /></g>
</g>;
const Props: React.FC<{f: number; lamp: number}> = ({f, lamp}) => <g>
  <g transform="translate(1440,0)"><ellipse cx={0} cy={908} rx={92} ry={18} fill="#1d0f14" opacity={0.45} /><ellipse cx={0} cy={896} rx={78} ry={17} fill="#3a2a4a" /><path d="M0,892 L52,716 L-18,560" stroke="#3a2a4a" strokeWidth={13} fill="none" strokeLinejoin="round" strokeLinecap="round" /><circle cx={52} cy={716} r={12} fill="#594468" />
    <path d="M-42,530 L16,548 L4,650 L-128,610Z" fill="#6d4fa3" /><path d="M-128,610 L4,650 L-2,664 L-138,622Z" fill="#fff0c4" opacity={0.25 + 0.75 * lamp} /></g>
  <g transform="translate(1210,0)"><ellipse cx={6} cy={932} rx={60} ry={12} fill="#1d0f14" opacity={0.4} /><path d="M-44,836 H44 L38,922 Q36,932 24,932 H-24 Q-36,932 -38,922Z" fill="#efe3d6" /><path d="M42,856 q36,0 30,32 q-6,24 -34,20" fill="none" stroke="#efe3d6" strokeWidth={11} /><ellipse cx={0} cy={837} rx={44} ry={9} fill="#5a3222" /><path d="M-44,872 H44" stroke="#8b5cf6" strokeWidth={9} opacity={0.75} />
    {[0, 1].map((i) => <path key={i} d={`M${-10 + i * 20},822 q${10 * Math.sin(f / 22 + i)},-22 0,-42 t0,-40`} stroke="#fff" strokeWidth={5} opacity={0.13} fill="none" strokeLinecap="round" />)}</g>
  <g transform="translate(330,0)"><ellipse cx={0} cy={964} rx={150} ry={16} fill="#1d0f14" opacity={0.35} /><path d="M-130,932 L104,922 L136,954 L-116,966Z" fill="#c9566a" /><path d="M-126,926 L104,914 L134,944 L-114,956Z" fill="#f4e6d6" /><path d="M-60,934 L70,926" stroke="#6c4fb0" strokeWidth={9} strokeLinecap="round" /></g>
</g>;
export const Room: React.FC<{f: number; cam: Cam; p: Pose; behind?: React.ReactNode; front?: React.ReactNode; dim?: number}> = ({f, cam, p, behind, front, dim = 0}) => {
  const h = p.hate, mood = `saturate(${lerp(1.08, 0.28, h)}) brightness(${lerp(1.04, 0.5, h)}) contrast(${lerp(1, 1.08, h)})`;
  const cp = `saturate(${lerp(1.05, 0.5, h)}) brightness(${lerp(1.02, 0.78, h)})`;
  const mouseX = 582 + p.mouse * 34, mouseY = 930 - p.mouse * 14;
  return <AbsoluteFill style={{background: '#0b0812', overflow: 'hidden'}}>
    <AbsoluteFill style={{filter: mood}}><Plane cam={{...cam, z: cam.z + h * 0.1}} d={0}><Wall f={f} /></Plane></AbsoluteFill>
    <AbsoluteFill style={{background: `radial-gradient(circle at 78% 42%, rgba(255,176,96,${0.28 * (1 - h)}), transparent 55%)`}} />
    {behind}
    <AbsoluteFill style={{filter: cp}}>
      <Plane cam={cam} d={0.8}><Chair /></Plane>
      <Plane cam={cam} d={1}><Svg><g transform={`translate(${CX},0)`}><Body p={p} f={f} /></g></Svg><Desk />
        <Svg><g><ellipse cx={mouseX} cy={mouseY + 22} rx={46} ry={12} fill="#1d0f14" opacity={0.4} /><ellipse cx={mouseX} cy={mouseY} rx={32} ry={24} fill="#e9e4f2" /></g>
          <Props f={f} lamp={1 - h * 0.8} /><g transform={`translate(${CX},0)`}><Arms p={p} f={f} side={1} /></g>{p.hands < 0.5 && <g transform={`translate(${CX},0)`}><Arms p={p} f={f} side={-1} /></g>}<Laptop hate={h} />{p.hands >= 0.5 && <g transform={`translate(${CX},0)`}><Arms p={p} f={f} side={-1} /></g>}</Svg></Plane>
    </AbsoluteFill>
    {/* light: lamp, screen glow, red accents, closing vignette */}
    <Plane cam={cam} d={1}><div style={{position: 'absolute', left: 560, top: 260, width: 680, height: 680, background: `radial-gradient(circle closest-side, ${h > 0.5 ? 'rgba(255,90,90,.34)' : 'rgba(255,240,220,.2)'}, transparent 98%)`, opacity: h > 0.5 ? h : 1 - h, mixBlendMode: 'screen'}} />
      <div style={{position: 'absolute', left: 1010, top: 330, width: 760, height: 760, background: 'radial-gradient(circle closest-side, rgba(255,190,110,.42), transparent 98%)', opacity: 1 - h * 0.85, mixBlendMode: 'screen'}} /></Plane>
    <AbsoluteFill style={{background: `radial-gradient(ellipse ${lerp(95, 58, h)}% ${lerp(100, 72, h)}% at 47% 48%, transparent 45%, rgba(10,5,16,${lerp(0.5, 0.93, h)}) 100%)`}} />
    <AbsoluteFill style={{background: 'radial-gradient(ellipse at 0% 50%, rgba(229,72,77,.34), transparent 42%), radial-gradient(ellipse at 100% 50%, rgba(229,72,77,.3), transparent 42%)', opacity: h * 0.85}} />
    {front}
    <AbsoluteFill style={{background: '#0b0716', opacity: dim}} />
  </AbsoluteFill>;
};
