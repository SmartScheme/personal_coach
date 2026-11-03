'use client';

import React, { useEffect, useState } from 'react';
import { 
  Camera, Mic, Refrigerator, ShoppingCart, Coffee, 
  Sparkles, Plus, Check, Flame, AlertCircle
} from 'lucide-react';
import { triggerHaptic, triggerNotificationFeedback } from '@/lib/telegram';
import { api, apiPost } from '@/lib/api';

export default function NutritionPage() {
  const [activeTab, setActiveTab] = useState<'tracker' | 'fridge' | 'street' | 'shopping'>('tracker');
  const [fridgeIngredients, setFridgeIngredients] = useState('4 ta tuxum, tvorog, kartoshka');
  const [fridgeRecipe, setFridgeRecipe] = useState<string | null>(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);

  const [meals, setMeals] = useState<{ id: number; name: string; kcal: number; p: number; c: number; f: number; time: string }[]>([]);
  const [targetKcal, setTargetKcal] = useState(0);
  const [eatenKcal, setEatenKcal] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const fileRef = React.useRef<HTMLInputElement>(null);

  const toMeal = (m: any) => ({
    id: m.id, name: m.dish_name, kcal: m.kcal, p: m.protein_g, c: m.carbs_g ?? 0, f: m.fats_g ?? 0,
    time: new Date(m.logged_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
  });

  useEffect(() => {
    api('/nutrition/today')
      .then((d) => {
        setMeals(d.meals.map(toMeal).reverse());
        setTargetKcal(d.targets.kcal);
        setEatenKcal(d.totals.kcal);
      })
      .catch((e) => console.error('nutrition load failed', e));
  }, []);

  // Ovqat rasmi: RAM'da tahlil qilinadi, serverda saqlanmaydi
  const handleVision = async (file: File) => {
    triggerHaptic('heavy');
    setIsAnalyzing(true);
    setError(null);
    try {
      const form = new FormData();
      form.append('file', file);
      const res = await api('/nutrition/analyze-food', { method: 'POST', body: form });
      const n = res.nutrition;
      setMeals((prev) => [
        { id: Date.now(), name: n.dish_name, kcal: n.calories, p: n.protein_g, c: n.carbs_g, f: n.fats_g,
          time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) },
        ...prev,
      ]);
      setEatenKcal((k) => k + n.calories);
      triggerNotificationFeedback('success');
    } catch (e: any) {
      setError(e.message ?? 'Tahlil amalga oshmadi');
      triggerNotificationFeedback('error');
    } finally {
      setIsAnalyzing(false);
    }
  };

  const handleFridgeSubmit = async () => {
    triggerHaptic('medium');
    setIsAnalyzing(true);
    setError(null);
    try {
      const res = await api(`/nutrition/fridge-recipe?ingredients=${encodeURIComponent(fridgeIngredients)}`);
      setFridgeRecipe(res.recipe);
    } catch (e: any) {
      setError(e.message ?? 'Retsept olinmadi');
    } finally {
      setIsAnalyzing(false);
    }
  };

  return (
    <div className="space-y-4">
      {/* 1. Header */}
      <div className="flex justify-between items-center">
        <div>
          <span className="text-xs uppercase tracking-wider font-bold text-emerald-400">
            AI Diyetolog • Oshxona
          </span>
          <h1 className="text-xl font-extrabold text-white">KBJU & Ratsion</h1>
        </div>

        <div className="flex items-center gap-1 text-xs bg-slate-900 border border-slate-800 px-3 py-1.5 rounded-xl">
          <Flame className="w-4 h-4 text-amber-400" />
          <span className="font-bold text-white">{eatenKcal.toLocaleString()} / {targetKcal.toLocaleString()}</span>
          <span className="text-slate-400 text-[10px]">kkal</span>
        </div>
      </div>

      {/* 2. Kichik Tabs */}
      <div className="grid grid-cols-4 gap-1.5 bg-slate-900/90 p-1 rounded-xl border border-slate-800 text-[11px] font-bold text-center">
        <button
          onClick={() => { triggerHaptic('light'); setActiveTab('tracker'); }}
          className={`py-2 rounded-lg transition ${activeTab === 'tracker' ? 'bg-emerald-500 text-slate-950 font-extrabold' : 'text-slate-400'}`}
        >
          Kundalik
        </button>
        <button
          onClick={() => { triggerHaptic('light'); setActiveTab('fridge'); }}
          className={`py-2 rounded-lg transition ${activeTab === 'fridge' ? 'bg-emerald-500 text-slate-950 font-extrabold' : 'text-slate-400'}`}
        >
          Xolodilnik
        </button>
        <button
          onClick={() => { triggerHaptic('light'); setActiveTab('street'); }}
          className={`py-2 rounded-lg transition ${activeTab === 'street' ? 'bg-emerald-500 text-slate-950 font-extrabold' : 'text-slate-400'}`}
        >
          Choyxona
        </button>
        <button
          onClick={() => { triggerHaptic('light'); setActiveTab('shopping'); }}
          className={`py-2 rounded-lg transition ${activeTab === 'shopping' ? 'bg-emerald-500 text-slate-950 font-extrabold' : 'text-slate-400'}`}
        >
          Bozorlik
        </button>
      </div>

      {/* 3. Kundalik Rejimi */}
      {activeTab === 'tracker' && (
        <div className="space-y-3">
          {/* Oshni rasmga olish tugmasi */}
          <div className="bg-gradient-to-r from-emerald-950/40 to-slate-900 border border-emerald-500/30 rounded-2xl p-4 flex items-center justify-between shadow-lg">
            <div>
              <h3 className="font-bold text-sm text-white flex items-center gap-1.5">
                <Sparkles className="w-4 h-4 text-emerald-400" />
                "Oshingni Rasmga Ol"
              </h3>
              <p className="text-[11px] text-slate-400 mt-0.5">
                Palov, somsa yoki ovqatingizni rasmga oling — AI KBJU hisoblaydi.
              </p>
            </div>
            <button
              onClick={() => fileRef.current?.click()}
              disabled={isAnalyzing}
              className="bg-emerald-500 hover:bg-emerald-400 text-slate-950 p-3 rounded-xl font-bold shadow-lg shadow-emerald-500/25 active:scale-95 transition flex items-center gap-1 text-xs"
            >
              <Camera className="w-5 h-5" />
              <span>{isAnalyzing ? '...' : 'Foto'}</span>
            </button>
            <input
              ref={fileRef}
              type="file"
              accept="image/*"
              capture="environment"
              className="hidden"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) handleVision(f);
                e.target.value = '';
              }}
            />
          </div>
          {error && <p className="text-xs text-red-400">{error}</p>}

          {/* Ovozli kiritish */}
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-3 flex items-center justify-between text-xs text-slate-300">
            <span className="flex items-center gap-2">
              <Mic className="w-4 h-4 text-emerald-400" />
              <span>"200g tovuq to'shi va yasmiq sho'rva yedim"</span>
            </span>
            <button
              onClick={() => {
                triggerHaptic('medium');
                alert("Groq Whisper: Ovozli xabarni botga ham bemalol tashlashingiz mumkin!");
              }}
              className="px-2.5 py-1 bg-slate-800 hover:bg-slate-700 rounded-lg text-emerald-400 font-bold text-[10px]"
            >
              Yozish
            </button>
          </div>

          {/* Oxirgi ovqatlar ro'yxati */}
          <div className="space-y-2 pt-2">
            <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block">
              Bugun yeyilgan taomlar
            </span>

            {meals.map((m) => (
              <div key={m.id} className="bg-slate-900 border border-slate-800 rounded-xl p-3 flex justify-between items-center">
                <div>
                  <h4 className="font-bold text-xs text-white">{m.name}</h4>
                  <div className="flex gap-2 text-[10px] text-slate-400 mt-1">
                    <span>🥩 {m.p}g Oqsil</span>
                    <span>🍞 {m.c}g Uglevod</span>
                    <span>🥑 {m.f}g Yog'</span>
                  </div>
                </div>
                <div className="text-right">
                  <span className="font-extrabold text-xs text-emerald-400">{m.kcal} kkal</span>
                  <span className="text-[10px] text-slate-500 block">{m.time}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 4. Xolodilnik Rejimi */}
      {activeTab === 'fridge' && (
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4 space-y-3">
          <div>
            <h3 className="font-bold text-sm text-white flex items-center gap-1.5">
              <Refrigerator className="w-4 h-4 text-sky-400" />
              "Xolodilnikda Nima Bor?" Retsepti
            </h3>
            <p className="text-xs text-slate-400 mt-1">
              Muzlatgichingizdagi bor masalliqlarni yozing — AI sizga 40g+ oqsilli tezkor retsept beradi.
            </p>
          </div>

          <textarea
            value={fridgeIngredients}
            onChange={(e) => setFridgeIngredients(e.target.value)}
            className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-xs text-white focus:outline-none focus:border-emerald-500"
            rows={2}
          />

          <button
            onClick={handleFridgeSubmit}
            className="w-full py-2.5 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold rounded-xl text-xs active:scale-95 transition"
          >
            Retsept Generatsiya Qilish ⚡️
          </button>

          {fridgeRecipe && (
            <div className="bg-slate-950 border border-emerald-500/30 rounded-xl p-3 text-xs text-slate-200 whitespace-pre-line leading-relaxed">
              {fridgeRecipe}
            </div>
          )}
        </div>
      )}

      {/* 5. Choyxona & Kafe Survival Filtri */}
      {activeTab === 'street' && (
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4 space-y-3">
          <div className="flex items-center gap-2 text-amber-400">
            <Coffee className="w-5 h-5" />
            <h3 className="font-bold text-sm text-white">Choyxona & Kafe Survival</h3>
          </div>
          <p className="text-xs text-slate-400">
            Do'stlar bilan to'yda yoki oshdami? AI sizga eng toza va xavfsiz strategiyani beradi:
          </p>

          <div className="space-y-2 text-xs">
            <div className="bg-slate-800/60 p-2.5 rounded-xl border border-slate-700/60">
              <span className="font-bold text-emerald-400 block mb-0.5">🥣 To'y Oshi:</span>
              <p className="text-slate-300 text-[11px]">
                1 porsiya osh yeyavering, faqat dumi va yog'li qismidan kamroq oling. Yoniga achichuk oling va gazli kola o'rniga ko'k choy iching.
              </p>
            </div>
            <div className="bg-slate-800/60 p-2.5 rounded-xl border border-slate-700/60">
              <span className="font-bold text-emerald-400 block mb-0.5">🌯 Shawarma / Lavash:</span>
              <p className="text-slate-300 text-[11px]">
                "Maysiz, go'shti ko'p" qilib buyurtma qiling. Shunda oqsili ~32g, yog'i esa 2 barobar kamayadi.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* 6. Bozorlik Ro'yxati */}
      {activeTab === 'shopping' && (
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4 space-y-3">
          <div className="flex items-center gap-2 text-emerald-400">
            <ShoppingCart className="w-5 h-5" />
            <h3 className="font-bold text-sm text-white">1 Haftalik Bozorlik Savati</h3>
          </div>
          <p className="text-xs text-slate-400">
            Toji / Baki ratsioniga mos eng arzon va eng yuqori oqsilli xaridlar:
          </p>

          <div className="space-y-1.5 text-xs text-slate-300">
            <div className="flex items-center gap-2 p-2 bg-slate-800/40 rounded-lg">
              <Check className="w-4 h-4 text-emerald-400" />
              <span>30 dona Tuxum (Kuniga 4-5 dona)</span>
            </div>
            <div className="flex items-center gap-2 p-2 bg-slate-800/40 rounded-lg">
              <Check className="w-4 h-4 text-emerald-400" />
              <span>2 kg Tovuq filesi (Ko'krak qismi)</span>
            </div>
            <div className="flex items-center gap-2 p-2 bg-slate-800/40 rounded-lg">
              <Check className="w-4 h-4 text-emerald-400" />
              <span>1 kg Qizil Yasmiq (Sho'rva va uglevod)</span>
            </div>
            <div className="flex items-center gap-2 p-2 bg-slate-800/40 rounded-lg">
              <Check className="w-4 h-4 text-emerald-400" />
              <span>1 kg Tvorog (Kechki kazein oqsili)</span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
