'use client';

import React from 'react';
import { CheckCircle2 } from 'lucide-react';
import { PhysiqueArt } from '@/components/PhysiqueArt';

export interface PhysiqueOption {
  id: string;
  name: string;
  title: string;
}

// Maqsad tana turini rasmli kartochkalardan tanlash (ayol va erkaklar uchun)
export function PhysiquePicker({
  items,
  selected,
  onSelect,
  badge,
}: {
  items: PhysiqueOption[];
  selected: string | null;
  onSelect: (id: string) => void;
  badge?: (id: string) => string | null;
}) {
  return (
    <div className="grid grid-cols-2 gap-2.5">
      {items.map((p) => {
        const isSelected = selected === p.id;
        const extra = badge?.(p.id);
        return (
          <button
            key={p.id}
            onClick={() => onSelect(p.id)}
            className={`relative text-left rounded-2xl border p-2 transition active:scale-[0.98] ${
              isSelected ? 'border-emerald-500 bg-emerald-950/30 shadow-[0_0_14px_rgba(16,185,129,0.25)]' : 'border-slate-800 bg-slate-900 hover:border-slate-700'
            }`}
          >
            <PhysiqueArt id={p.id} className="w-full h-36 mb-2" />
            {isSelected && <CheckCircle2 className="absolute top-3.5 right-3.5 w-5 h-5 text-emerald-400 fill-slate-950" />}
            <h4 className="font-bold text-xs text-white leading-tight">{p.name}</h4>
            <p className="text-[10px] text-slate-400 mt-0.5 leading-snug line-clamp-3">{p.title}</p>
            {extra && <span className="inline-block mt-1 text-[10px] font-black text-emerald-400">{extra}</span>}
          </button>
        );
      })}
    </div>
  );
}
