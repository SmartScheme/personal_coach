'use client';

import React, { useEffect, useState } from 'react';
import { Dumbbell } from 'lucide-react';

// Mashqning boshlang'ich va yakuniy holati (free-exercise-db, Unlicense) navbat bilan almashadi
export function ExerciseMedia({ exerciseId, alt }: { exerciseId: string; alt: string }) {
  const [frame, setFrame] = useState(0);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    setFailed(false);
    const timer = setInterval(() => setFrame((f) => 1 - f), 1400); // takror tempi: ~1.4 s har bosqich
    return () => clearInterval(timer);
  }, [exerciseId]);

  if (failed) return <Dumbbell className="w-12 h-12 text-lime-500/40" />;

  return (
    <div className="absolute inset-0 bg-white/95">
      {[0, 1].map((i) => (
        // eslint-disable-next-line @next/next/no-img-element
        <img
          key={`${exerciseId}-${i}`}
          src={`/exercises/${exerciseId}/${i}.jpg`}
          alt={i === 0 ? alt : ''}
          onError={() => setFailed(true)}
          className={`absolute inset-0 w-full h-full object-contain transition-opacity duration-700 ${frame === i ? 'opacity-100' : 'opacity-0'}`}
        />
      ))}
      <span className="absolute top-2 left-2 flex gap-1" aria-hidden>
        {[0, 1].map((i) => <i key={i} className={`w-6 h-1.5 rounded-full ${frame === i ? 'bg-lime-500' : 'bg-slate-300'}`} />)}
      </span>
    </div>
  );
}
