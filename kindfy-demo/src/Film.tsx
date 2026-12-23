import React from 'react';
import {AbsoluteFill, Img, staticFile, useCurrentFrame} from 'remotion';
import {BackView, poseAt} from './Character';
import {Avatar, Card} from './Cards';
import {Cam, CX, Room} from './Room';
import {C, FONT, breath, kf, lerp, out, ramp, rnd} from './lib';
const col = C.colors;
export const Logo: React.FC<{size: number; glow?: number; style?: React.CSSProperties}> = ({size, glow = 0, style}) => <div style={{position: 'relative', width: size, height: size, ...style}}>
  <div style={{position: 'absolute', inset: -size * 0.7, background: 'radial-gradient(circle, rgba(139,92,246,.6), rgba(109,40,217,.18) 42%, transparent 66%)', opacity: glow}} /><Img src={staticFile(C.brand.logo)} style={{position: 'relative', width: size, height: size, objectFit: 'contain'}} /></div>;
export const Wordmark: React.FC<{size: number}> = ({size}) => <div dir="ltr" style={{fontFamily: FONT, fontWeight: 800, fontSize: size, color: col.lavender, lineHeight: 1.3, whiteSpace: 'nowrap'}}>{C.brand.name} | <bdi dir="rtl" style={{color: '#fff'}}>{C.brand.arabic}</bdi></div>;
const Captions: React.FC<{f: number}> = ({f}) => <>{C.captions.map((c) => { if (f < c.from || f > c.to) return null; const o = out(f, c.from, c.from + 14) * (1 - ramp(f, c.to - 12, c.to));
  return <AbsoluteFill key={c.text} style={{opacity: o, justifyContent: 'flex-end', alignItems: 'center', background: 'linear-gradient(transparent 76%, rgba(8,4,16,.78))'}}><div style={{fontFamily: FONT, fontWeight: 600, fontStyle: 'normal', fontSize: 50, color: '#fff', marginBottom: c.from > 1050 && c.from < 1290 ? 22 : 46, transform: `translateY(${(1 - out(f, c.from, c.from + 18)) * 14}px)`, textShadow: '0 3px 18px #000c'}}>{c.text}</div></AbsoluteFill>; })}</>;

type Fly = {t: string; n: number; born: number; x: number; y: number; s: number; r: number; blur: number; behind: boolean};
const POS: number[][] = [[400, 300, 1.08], [1440, 270, 1.05], [380, 560, 1], [1470, 540, 1.02], [330, 130, 0.86], [1560, 110, 0.86], [300, 790, 1.0], [1590, 780, 1.02], [620, 170, 0.74], [1235, 150, 0.76], [560, 690, 0.9], [1270, 700, 0.88], [900, 95, 0.8], [250, 430, 1.12], [1660, 420, 1.12]];
const flies: Fly[] = [
  ...C.hate.map((t, i) => ({t, n: i + 1, born: C.hateBirths[i], x: POS[i][0], y: POS[i][1], s: POS[i][2], r: (rnd(i + 70) - 0.5) * 9, blur: 0, behind: false})),
  ...C.extraBirths.map((b, i) => ({t: C.hate[(i * 4 + 2) % 15], n: i + 20, born: b, x: 90 + ((i * 397) % 1760), y: 90 + ((i * 211) % 620), s: 0.5 + rnd(i) * 0.16, r: (rnd(i + 5) - 0.5) * 12, blur: 1.6, behind: true})),
  ...C.floodBirths.map((b, i) => { const g = (i * 11) % 28; return {t: C.hate[(i * 7) % 15], n: i + 40, born: b, x: 170 + (g % 7) * 265 + (rnd(i) - 0.5) * 70, y: 130 + Math.floor(g / 7) * 265 + (rnd(i + 8) - 0.5) * 60, s: 1.02 + rnd(i + 2) * 0.3, r: (rnd(i + 6) - 0.5) * 13, blur: 0, behind: false, ...(i === 27 ? {x: 950, y: 520, s: 1.6, r: -3} : {})}; }),
];
const FlyCard: React.FC<{c: Fly; f: number}> = ({c, f}) => { if (f < c.born) return null; const e = out(f, c.born, c.born + 24), o = Math.min(1, (f - c.born) / 5), d = Math.max(0, f - c.born), push = 1 + d * 0.0005;
  const x = lerp(CX, c.x, e) + Math.sin(f / 38 + c.n * 2) * 9 * e + (c.x < CX ? 1 : -1) * Math.min(26, d * 0.1), y = lerp(690, c.y, e) - Math.sin(Math.PI * e) * 50 + Math.cos(f / 44 + c.n) * 8 * e;
  return <div style={{position: 'absolute', left: 0, top: 0, opacity: o * (c.behind ? 0.8 : 1), filter: c.blur ? `blur(${c.blur}px)` : undefined, transform: `translate(${x}px,${y}px) translate(-50%,-50%) perspective(1400px) rotateY(${(CX - c.x) / 70}deg) rotate(${c.r * e}deg) scale(${lerp(0.12, c.s, e) * push})`}}><Card t={c.t} n={c.n} tone="hate" /></div>; };

const OverShoulder: React.FC<{f: number}> = ({f}) => {
  const l = f - 180, z = 1 + l * 0.0005, rowH = 182, shown = C.first.filter((c) => f >= c.f), hate = kf(f, [[255, 0], [320, 0.4]]);
  const shift = Math.max(0, kf(f, [[C.first[3].f, 0], [C.first[3].f + 14, 1], [C.first[4].f, 1], [C.first[4].f + 14, 2]]));
  return <AbsoluteFill style={{background: '#1a1222', overflow: 'hidden'}}>
    <AbsoluteFill style={{filter: `blur(14px) saturate(${1 - hate})`, background: 'radial-gradient(circle at 88% 26%, #ffbe78 0, #a8674f 16%, #4b3550 42%, #1d1428 80%)'}}><div style={{position: 'absolute', left: -50, right: -50, bottom: -30, height: 210, background: '#5f3a2a'}} /></AbsoluteFill>
    <AbsoluteFill style={{transform: `scale(${z}) translate(${-l * 0.12}px,0)`}}>
      <div style={{position: 'absolute', left: 560, top: 62, width: 1240, height: 880, transform: 'perspective(2600px) rotateY(-9deg) rotateX(1.5deg)', background: '#17131f', borderRadius: 30, padding: 24, boxSizing: 'border-box', boxShadow: '0 40px 90px #000b, 0 0 120px rgba(255,240,225,.13)'}}>
        <div style={{position: 'relative', width: '100%', height: '100%', borderRadius: 12, overflow: 'hidden', background: '#f3f0f8', fontFamily: FONT}}>
          <div dir="rtl" style={{position: 'absolute', zIndex: 3, top: 0, left: 0, right: 0, height: 118, background: '#fff', display: 'flex', alignItems: 'center', gap: 20, padding: '0 34px', boxShadow: '0 4px 18px #0001'}}>
            <div style={{width: 128, height: 76, borderRadius: 12, background: 'linear-gradient(135deg,#f0a070,#8a5a8c)', display: 'grid', placeItems: 'center'}}><svg width={32} height={32} viewBox="0 0 24 24"><path d="M6,3 L21,12 L6,21Z" fill="#fff" /></svg></div>
            <div><div style={{fontWeight: 800, fontSize: 30, color: '#241c33'}}>الفيديو الجديد بتاعي</div><div style={{fontSize: 21, color: '#867c97'}}>التعليقات · {shown.length}</div></div></div>
          <div style={{position: 'absolute', top: 138, left: 0, right: 0, transform: `translateY(${-shift * 124}px)`}}>
            {C.first.map((c, i) => { const e = out(f, c.f, c.f + 15); return f < c.f ? null : <div key={i} style={{position: 'absolute', top: i * (rowH + 4), left: 34, right: 34, opacity: e, transform: `translateY(${(1 - e) * 46}px) scale(${lerp(0.96, 1, e)})`}}><Card flat t={c.t} n={c.ok ? i * 2 + 2 : i + 5} w={1124} size={36} tone={c.ok ? 'safe' : 'hate'} /></div>; })}</div>
        </div></div></AbsoluteFill>
    <svg width={1920} height={1080} style={{position: 'absolute', filter: 'brightness(.8)', overflow: 'visible'}}><g transform={`translate(${330 - l * 0.22},${560 + l * 0.05}) scale(1.62)`}><BackView b={breath(f)} droop={kf(f, [[262, 0], [322, 8]])} /></g></svg>
    <AbsoluteFill style={{background: 'radial-gradient(ellipse at 62% 45%, transparent 50%, rgba(8,4,14,.6))'}} /></AbsoluteFill>;
};
const BrandBg: React.FC<{f: number; o?: number}> = ({f, o = 1}) => <AbsoluteFill style={{background: '#08060f'}}><AbsoluteFill style={{opacity: o, background: `radial-gradient(circle at ${50 + Math.sin(f / 90) * 7}% 38%, #35206a 0, #1a1236 38%, ${col.bg} 75%)`}} /></AbsoluteFill>;
const WIN = {x: 110, y: 18, w: 1700, h: 930};
const AppWindow: React.FC<{f: number}> = ({f}) => {
  const l = f - 1050, i = Math.max(0, Math.min(257, Math.round(l))), z = kf(l, [[8, 1], [36, 1.42], [70, 1.42], [81, 1.12], [100, 1.18], [136, 1.12], [160, 1.18], [204, 1.12], [226, 1.18]]), k = WIN.w / 1920;
  const cy = kf(l, [[8, 540], [36, 480], [70, 520], [81, 640]]), ty = Math.min(0, Math.max(WIN.h - 1080 * k * z, WIN.h / 2 - cy * k * z));
  return <div style={{position: 'absolute', left: WIN.x, top: WIN.y, width: WIN.w, height: WIN.h, borderRadius: 24, overflow: 'hidden', border: `2px solid ${col.border}`, boxShadow: '0 40px 110px #000c, 0 0 90px rgba(139,92,246,.28)', background: col.bg}}>
    <Img src={staticFile(`rec/${String(i).padStart(4, '0')}.jpg`)} style={{position: 'absolute', width: 1920, height: 1080, maxWidth: 'none', transformOrigin: '0 0', transform: `translate(${WIN.w / 2 - 960 * k * z}px,${ty}px) scale(${k * z})`}} /></div>;
};
const Intro: React.FC<{f: number}> = ({f}) => { const a = ramp(f, 874, 918), t = ramp(f, 1008, 1046), s = lerp(lerp(0.9, 1, a), 0.232, t), k = WIN.w / 1920;
  return <AbsoluteFill><BrandBg f={f} o={ramp(f, 884, 960)} />
    <div style={{position: 'absolute', inset: 0, opacity: ramp(f, 1014, 1044), transform: `scale(${lerp(0.94, 1, t)})`}}><AppWindow f={1050} /></div>
    <div style={{position: 'absolute', left: lerp(960, WIN.x + 1167 * k, t), top: lerp(370, WIN.y + 134 * k, t), transform: `translate(-50%,-50%) scale(${s})`, opacity: a * (1 - ramp(f, 1042, 1049))}}><Logo size={400} glow={a * (0.75 + 0.2 * Math.sin(f / 16)) * (1 - t)} /></div>
    <div style={{position: 'absolute', left: 0, right: 0, top: 640, textAlign: 'center', fontFamily: FONT, opacity: 1 - ramp(f, 1004, 1020)}}><div style={{fontSize: 92, fontWeight: 800, color: '#fff', lineHeight: 1.35, opacity: out(f, 916, 938), transform: `translateY(${(1 - out(f, 916, 940)) * 22}px)`}}>Meet {C.brand.name}.</div>
      <div style={{fontSize: 44, fontWeight: 500, color: col.lavender, opacity: out(f, 940, 962), transform: `translateY(${(1 - out(f, 940, 964)) * 18}px)`}}>{C.brand.tagline}</div></div></AbsoluteFill>; };
const Dust: React.FC<{x: number; y: number; w: number; h: number; t: number; n: number; seed: number}> = ({x, y, w, h, t, n, seed}) => t <= 0 || t >= 1 ? null : <>{Array.from({length: n}).map((_, i) => { const a = rnd(seed * 31 + i), b = rnd(seed * 17 + i * 3), c = rnd(seed + i * 7), e = 1 - Math.pow(1 - t, 2);
  return <circle key={i} cx={x + (a - 0.5) * w + (a - 0.5) * 190 * e + Math.sin(t * 5 + i) * 12} cy={y + (b - 0.5) * h - (50 + c * 200) * e} r={(2 + c * 5.5) * (1 - t * 0.7)} fill={['#ff9d8f', '#ffd9a0', '#c4b5fd', '#ffffff'][i % 4]} opacity={Math.sin(Math.PI * Math.min(1, t * 1.05 + 0.04)) * 0.95} />; })}</>;
const Concept: React.FC<{f: number}> = ({f}) => { const a = ramp(f, C.conceptStart, C.conceptStart + 16); if (a === 0) return null; const rh = 93, tox = C.concept.map((c, i) => ({i, on: c.s >= 0.845})).filter((x) => x.on).map((x) => x.i);
  return <AbsoluteFill style={{opacity: a}}><BrandBg f={f} />
    <div style={{position: 'absolute', left: 330, top: 54, width: 1260, fontFamily: FONT, transform: `translateY(${(1 - a) * 24}px)`}}>
      <div style={{display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 20}}><div style={{fontSize: 40, fontWeight: 800, color: '#fff'}}>Your comments, filtered</div><div style={{fontSize: 30, fontWeight: 800, color: '#1b1230', background: '#ffd479', borderRadius: 999, padding: '4px 28px'}}>Filtering concept</div></div>
      <div style={{position: 'relative', height: 7 * rh + 40, borderRadius: 28, background: col.panel, border: `2px solid ${col.border}`}}>
        {C.concept.map((c, i) => { const k = tox.indexOf(i), isT = k >= 0, rm = isT ? C.conceptRemovals[k] : 1e9, g = ramp(f, rm, rm + 18); let y = 20 + i * rh; tox.forEach((ti, j) => { if (ti < i) y -= rh * ramp(f, C.conceptRemovals[j] + 10, C.conceptRemovals[j] + 30); }); const mark = out(f, C.conceptStart + 16 + i * 2, C.conceptStart + 28 + i * 2);
          return g >= 1 ? null : <div key={i} dir="rtl" style={{position: 'absolute', top: y, left: 22, right: 22, height: rh - 12, borderRadius: 18, boxSizing: 'border-box', padding: '0 24px', display: 'flex', alignItems: 'center', gap: 20, background: isT ? `rgba(229,72,77,${0.17 * mark})` : `rgba(139,92,246,${0.14 * mark})`, borderRight: `6px solid ${isT ? col.hate : col.purple}`, opacity: 1 - g, transform: `translateX(${-g * 170}px)`}}>
            <Avatar n={i + 3} size={54} /><div lang="ar" style={{fontSize: 35, fontWeight: 700, color: '#fff'}}>{c.t}</div><div dir="ltr" style={{marginRight: 'auto', opacity: mark, fontSize: 25, fontWeight: 700, color: isT ? '#ffa7a9' : '#cdbdff'}}>{isT ? 'Toxic' : 'Non-toxic'} · {c.s.toFixed(3)}</div></div>; })}
        <svg width={1260} height={700} style={{position: 'absolute', overflow: 'visible', left: 0, top: 0}}>{tox.map((ti, j) => <Dust key={j} seed={j + 2} n={34} x={560} y={20 + ti * rh + 40 - j * rh * 0.9} w={1000} h={60} t={(f - C.conceptRemovals[j] - 2) / 34} />)}</svg></div>
      <div style={{marginTop: 24, fontSize: 28, fontWeight: 500, color: '#cfc6e6', textAlign: 'center'}}>Scores are real Kindify outputs. The automatic feed is a concept.</div></div></AbsoluteFill>; };

const DET = [0, 2, 3, 4, 5, 7, 8, 9, 11, 13]; // comments the app itself labels Toxic
const RP: number[][] = [[330, 420, 0.92], [1450, 290, 0.95], [370, 670, 0.86], [1510, 560, 0.92], [390, 170, 0.86]];
export const roomCam = (f: number): Cam => {
  if (f < 180) return {x: kf(f, [[0, 960], [179, 915]]), y: kf(f, [[0, 545], [179, 610]]), z: kf(f, [[0, 1.06], [179, 1.3]])};
  if (f < 390) return {x: 905, y: kf(f, [[326, 440], [389, 432]]), z: kf(f, [[326, 1.75], [389, 1.9]])};
  if (f < 870) return {x: kf(f, [[390, 915], [620, 940]]), y: kf(f, [[390, 545], [620, 540]]), z: kf(f, [[390, 1.36], [640, 1.04], [744, 1.0], [786, 1.12]])};
  if (f < 1650) return {x: kf(f, [[1440, 960], [1649, 940]]), y: 545, z: kf(f, [[1440, 1.06], [1649, 1.16]])};
  return {x: 940, y: 545, z: kf(f, [[1650, 1.16], [1760, 1.03]])};
};
export const Film: React.FC = () => { const F = useCurrentFrame(), S = C.scenes; let body: React.ReactNode;
  if (F < S.s2[0]) { const n = F >= 58 && F < 128; body = <Room f={F} cam={roomCam(F)} p={poseAt(F)} front={n && <div style={{position: 'absolute', left: 1215, top: 380, opacity: out(F, 58, 68) * (1 - ramp(F, 114, 127)), transform: `translateY(${(1 - out(F, 58, 72)) * 30}px)`, background: '#fff', borderRadius: 22, padding: '12px 26px', display: 'flex', alignItems: 'center', gap: 16, fontFamily: FONT, direction: 'rtl', boxShadow: '0 14px 40px #0007'}}><div style={{width: 48, height: 48, borderRadius: 24, background: col.purple, display: 'grid', placeItems: 'center'}}><svg width={26} height={26} viewBox="0 0 24 24" fill="#fff"><path d="M4,4 H20 Q22,4 22,6 V15 Q22,17 20,17 H11 L6,21 V17 H4 Q2,17 2,15 V6 Q2,4 4,4Z" /></svg></div><div style={{fontSize: 29, fontWeight: 700, color: '#241c33'}}>تعليق جديد على الفيديو</div></div>} />; }
  else if (F < 326) body = <OverShoulder f={F} />;
  else if (F < S.s3[0]) body = <Room f={F} cam={roomCam(F)} p={poseAt(F)} />;
  else if (F < C.black) { const f = Math.min(F, C.freeze); body = <Room f={f} cam={roomCam(f)} p={poseAt(f)} behind={flies.filter((c) => c.behind).map((c, i) => <FlyCard key={i} c={c} f={f} />)} front={flies.filter((c) => !c.behind).map((c, i) => <FlyCard key={i} c={c} f={f} />)} />; }
  else if (F < S.s5[0]) body = <AbsoluteFill style={{background: '#000', display: 'grid', placeItems: 'center'}}><div style={{fontFamily: FONT, fontWeight: 600, fontSize: 70, color: '#fff', opacity: ramp(F, C.question.in, C.question.in + 16) * (1 - ramp(F, 858, 869))}}>{C.question.text}</div></AbsoluteFill>;
  else if (F < S.s6[0]) body = <Intro f={F} />;
  else if (F < S.s7[0]) body = <AbsoluteFill><BrandBg f={F} />{F < C.conceptStart + 16 && <AppWindow f={F} />}<Concept f={F} /></AbsoluteFill>;
  else { const o8 = ramp(F, 1654, 1684); body = <Room f={F} cam={roomCam(F)} p={poseAt(F)} dim={ramp(F, 1652, 1700) * 0.74} front={<>
      {DET.map((h, i) => { const s = C.dissolveStart + i * C.dissolveStep, t = (F - s) / 40, x = POS[h][0] + Math.sin(F / 38 + h) * 9, y = POS[h][1] + Math.cos(F / 44 + h) * 8; return <React.Fragment key={h}>{t < 0.5 && <div style={{position: 'absolute', opacity: 1 - ramp(F, s, s + 18), filter: t > 0 ? `blur(${t * 10}px)` : undefined, transform: `translate(${x}px,${y}px) translate(-50%,-50%) rotate(${(rnd(h + 70) - 0.5) * 9}deg) scale(${POS[h][2] * (1 + Math.max(0, t) * 0.12)})`}}><Card t={C.hate[h]} n={h + 1} tone="hate" /></div>}<svg width={1920} height={1080} style={{position: 'absolute', overflow: 'visible'}}><Dust seed={h + 1} n={46} x={x} y={y} w={420 * POS[h][2]} h={150} t={t} /></svg></React.Fragment>; })}
      {C.relief.map((t, i) => { const b = 1508 + i * 9, e = out(F, b, b + 24); return F < b || o8 >= 1 ? null : <div key={i} style={{position: 'absolute', opacity: e * (1 - o8), transform: `translate(${RP[i][0]}px,${RP[i][1] + (1 - e) * 36 + Math.sin(F / 40 + i) * 6}px) translate(-50%,-50%) scale(${RP[i][2]})`}}><Card t={t} n={i * 2 + 2} tone="safe" w={t.length > 24 ? 560 : 440} /></div>; })}</>} />; }
  const s8 = F >= S.s8[0];
  return <AbsoluteFill style={{background: '#000'}}>{body}
    {F >= S.s7[0] && F < S.s7[0] + 14 && <AbsoluteFill style={{background: '#08060f', opacity: 1 - ramp(F, S.s7[0], S.s7[0] + 14)}} />}{F >= 1428 && F < S.s7[0] && <AbsoluteFill style={{background: '#08060f', opacity: ramp(F, 1428, 1439)}} />}
    {s8 && <AbsoluteFill style={{alignItems: 'center', fontFamily: FONT}}><div style={{marginTop: 150, opacity: out(F, 1662, 1688), transform: `scale(${lerp(0.94, 1, out(F, 1662, 1694))})`}}><Logo size={360} glow={0.55} /></div>
      <div style={{opacity: out(F, 1668, 1692), marginTop: 6}}><Wordmark size={74} /></div>
      <div style={{textAlign: 'center', fontSize: 66, fontWeight: 800, color: '#fff', lineHeight: 1.32, marginTop: 12}}>{C.brand.slogan.map((s, i) => <div key={s} style={{opacity: out(F, 1674 + i * 8, 1692 + i * 8), transform: `translateY(${(1 - out(F, 1674 + i * 8, 1696 + i * 8)) * 16}px)`}}>{s}</div>)}</div></AbsoluteFill>}
    <Captions f={F} />{s8 && <AbsoluteFill style={{background: '#000', opacity: ramp(F, 1784, 1799)}} />}
    {F < 10 && <AbsoluteFill style={{background: '#000', opacity: 1 - ramp(F, 0, 10)}} />}</AbsoluteFill>; };
