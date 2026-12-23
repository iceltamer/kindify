import React from 'react';
import {AbsoluteFill} from 'remotion';
import {poseAt} from './Character';
import {Logo, Wordmark} from './Film';
import {Room} from './Room';
import {C, FONT} from './lib';
export const Thumbnail: React.FC = () => <AbsoluteFill><Room f={1646} cam={{x: 1190, y: 500, z: 1.22}} p={{...poseAt(1646), lid: 0, smile: 0.9}} />
  <AbsoluteFill style={{background: 'linear-gradient(90deg, transparent 40%, rgba(12,7,26,.93) 68%)'}} />
  <div style={{position: 'absolute', right: 90, top: 150, width: 720, display: 'flex', flexDirection: 'column', alignItems: 'center', fontFamily: FONT, textAlign: 'center'}}><Logo size={350} glow={0.6} /><Wordmark size={90} /><div style={{fontSize: 56, fontWeight: 800, color: '#fff', lineHeight: 1.35, marginTop: 14}}>{C.brand.slogan.map((s) => <div key={s}>{s}</div>)}</div></div></AbsoluteFill>;
