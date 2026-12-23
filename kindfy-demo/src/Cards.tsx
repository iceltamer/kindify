import React from 'react';
import {C, FONT, rnd} from './lib';
const NAMES = ['قهوة سادة', 'نجم الليل', 'ورقة وقلم', 'شخص مجهول', 'موجة هادية', 'رقم سبعة', 'ظل القمر', 'مسافر زمان', 'كوكب تاني', 'صوت المطر', 'علبة ألوان', 'شارع جانبي'];
const BG = [['#f4a261', '#e76f51'], ['#84a9d1', '#3f5f8f'], ['#a7c4a0', '#4f7a5a'], ['#cdb4db', '#7d5ba6'], ['#f2cc8f', '#c98a3b'], ['#9ad1d4', '#3a7d84']], SKIN = ['#8d5a3c', '#c98d68', '#e8b893', '#6b4028', '#d9a47c'], HAIR = ['#20151a', '#4a2c20', '#7a4a2a', '#2f2f3a', '#b98a55'];
/** Original illustrated avatars; no real people. */
export const Avatar: React.FC<{n: number; size: number}> = ({n, size}) => {
  const b = BG[n % 6], s = SKIN[(n * 3 + 1) % 5], h = HAIR[(n * 2) % 5], k = n % 5, cl = ['#4b3f72', '#d0605e', '#2f6f73', '#e0a030', '#39495f'][(n * 7) % 5], id = `av${n}-${size}`;
  return <svg width={size} height={size} viewBox="0 0 100 100" style={{borderRadius: '50%', flexShrink: 0}}><defs><linearGradient id={id} x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor={b[0]} /><stop offset="1" stopColor={b[1]} /></linearGradient></defs><rect width={100} height={100} fill={`url(#${id})`} />
    {k === 1 && <path d="M24,96 C14,30 34,14 50,14 C66,14 86,30 76,96Z" fill={h} />}{k === 3 && <path d="M18,100 C14,30 32,12 50,12 C68,12 86,30 82,100Z" fill={cl} />}
    <path d="M12,104 C14,78 34,72 50,72 C66,72 86,78 88,104Z" fill={cl} /><rect x={41} y={56} width={18} height={22} rx={8} fill={s} style={{filter: 'brightness(.85)'}} /><ellipse cx={50} cy={44} rx={20} ry={24} fill={s} />
    {k === 0 && <path d="M28,44 C24,16 40,12 52,14 C70,12 76,28 71,44 C68,30 60,28 48,29 C38,29 32,32 28,44Z" fill={h} />}{k === 1 && <path d="M29,46 C27,22 40,18 50,18 C62,18 73,22 71,46 C66,32 56,30 44,28 C38,34 32,36 29,46Z" fill={h} />}
    {k === 2 && <><circle cx={34} cy={27} r={12} fill={h} /><circle cx={50} cy={20} r={14} fill={h} /><circle cx={66} cy={27} r={12} fill={h} /></>}{k === 3 && <path d="M27,50 C24,20 38,16 50,16 C62,16 76,20 73,50 C70,30 60,26 50,26 C40,26 30,30 27,50Z M30,60 C38,76 62,76 70,60 L74,82 H26Z" fill={cl} />}{k === 4 && <path d="M27,34 C27,14 73,14 73,34 L86,37 C86,42 60,40 27,40Z" fill={cl} />}
    <circle cx={42} cy={44} r={2.6} fill="#1c1216" /><circle cx={58} cy={44} r={2.6} fill="#1c1216" />{n % 4 === 1 && <g fill="none" stroke="#1c1216" strokeWidth={2}><circle cx={42} cy={44} r={7} /><circle cx={58} cy={44} r={7} /><path d="M49,44 h2" /></g>}<path d="M44,56 q6,4 12,0" stroke="#7a3b30" strokeWidth={2.4} fill="none" strokeLinecap="round" /></svg>;
};
const Icon: React.FC<{k: 'like' | 'reply'; c: string}> = ({k, c}) => <svg width={22} height={22} viewBox="0 0 24 24" fill="none" stroke={c} strokeWidth={2.2} strokeLinejoin="round" strokeLinecap="round">{k === 'like' ? <path d="M12,20 C3,14 3,6 8,5 C10.5,4.6 12,7 12,8 C12,7 13.5,4.6 16,5 C21,6 21,14 12,20Z" /> : <path d="M9,7 L4,12 L9,17 M4,12 H14 C18,12 20,14 20,18" />}</svg>;
export const Card: React.FC<{t: string; n: number; w?: number; tone?: 'hate' | 'safe' | 'plain'; size?: number; children?: React.ReactNode; flat?: boolean}> = ({t, n, w = 440, tone = 'plain', size = 31, children, flat}) => {
  const ac = tone === 'hate' ? C.colors.hate : tone === 'safe' ? C.colors.purple : '#d8d2e4';
  return <div dir="rtl" lang="ar" style={{width: w, boxSizing: 'border-box', padding: '18px 22px 14px', borderRadius: 22, background: tone === 'hate' ? 'linear-gradient(160deg,#fbf3f4,#ecdfe4)' : 'linear-gradient(160deg,#ffffff,#f3eefb)', borderRight: `7px solid ${ac}`, boxShadow: flat ? '0 3px 14px #0002' : '0 18px 44px #0008', fontFamily: FONT, color: '#1d1629'}}>
    <div style={{display: 'flex', alignItems: 'center', gap: 13}}><Avatar n={n} size={50} /><div style={{fontWeight: 700, fontSize: 20, color: '#54496a'}}>{NAMES[n % NAMES.length]}</div><div style={{fontSize: 17, color: '#91889f', marginRight: 'auto'}}>{`منذ ${1 + (n * 5) % 9} د`}</div></div>
    <div style={{fontSize: size, fontWeight: 700, lineHeight: 1.55, margin: '7px 0 6px', whiteSpace: 'pre-wrap'}}>{t}</div>
    <div style={{display: 'flex', alignItems: 'center', gap: 8, fontSize: 17, color: '#857b95'}}><Icon k="like" c="#857b95" /><span style={{minWidth: 26}}>{3 + Math.floor(rnd(n + 3) * 60)}</span><Icon k="reply" c="#857b95" /><span>رد</span>{children}</div></div>;
};
