'use client';

import React from 'react';
import Body, { type ExtendedBodyPart, type Slug } from 'react-muscle-highlighter';

// Bizning mushak kalitlarimiz (backend) -> anatomik model qismlari (react-muscle-highlighter, MIT)
export const MUSCLE_TO_SLUG: Record<string, Slug> = {
  chest: 'chest',
  upper_chest: 'chest',
  lats: 'upper-back',
  traps: 'trapezius',
  lower_back: 'lower-back',
  front_delts: 'deltoids',
  side_delts: 'deltoids',
  rear_delts: 'deltoids',
  biceps: 'biceps',
  triceps: 'triceps',
  forearms: 'forearm',
  quads: 'quadriceps',
  hamstrings: 'hamstring',
  calves: 'calves',
  abs: 'abs',
};

// Modeldagi qism bosilganda qaysi mushakimizni ko'rsatish (old/orqa ko'rinishga qarab)
export function slugToMuscle(slug: Slug | undefined, side: 'front' | 'back'): string | null {
  if (slug === 'deltoids') return side === 'front' ? 'front_delts' : 'rear_delts';
  if (slug === 'chest') return 'chest';
  const hit = Object.entries(MUSCLE_TO_SLUG).find(([, s]) => s === slug);
  return hit ? hit[0] : null;
}

interface Props {
  colors: Partial<Record<Slug, string>>;
  side: 'front' | 'back';
  gender?: 'male' | 'female';
  className?: string;
  onPress?: (slug: Slug | undefined) => void;
}

// Kutubxona SVG'ni qat'iy 200x400 o'lchamda chizadi — konteynerga moslab cho'zamiz
export function BodyModel({ colors, side, gender = 'male', className = '', onPress }: Props) {
  const data: ExtendedBodyPart[] = Object.entries(colors).map(([slug, color]) => ({ slug: slug as Slug, color }));
  return (
    <div className={`[&_svg]:w-full [&_svg]:h-full ${className}`}>
      <Body
        data={data}
        side={side}
        gender={gender}
        defaultFill="#3a4558"
        border="#5b6678"
        onBodyPartPress={onPress ? (p) => onPress(p.slug) : undefined}
      />
    </div>
  );
}
