'use client';

import React, { useEffect, useState } from 'react';
import { 
  Camera, Mic, Refrigerator, ShoppingCart, Coffee, 
  Sparkles, Plus, Check, Flame, AlertCircle, Image as ImageIcon,
} from 'lucide-react';
import { triggerHaptic, triggerNotificationFeedback } from '@/lib/telegram';
import { api, apiPost } from '@/lib/api';
import { shrinkImage } from '@/lib/image';
import { useI18n } from '@/lib/i18n';
import { MealItem } from '@/components/MealItem';
import { BarcodeScanner } from '@/components/BarcodeScanner';
import { ProLink } from '@/components/ProLink';

// Joy turlari va tez tanlash uchun mashhur taomlar (andoza)
const VENUES = [
  { id: 'fast_food', icon: '🍔', label: 'Fast-food', dishes: ['Burger', 'Lavash', 'Hot-dog', 'Kartoshka fri', 'Nagetslar', 'Kola'] },
  { id: 'national', icon: '🍲', label: 'Milliy taomlar', dishes: ['Osh', 'Shashlik', "Lag'mon", 'Somsa', 'Manti', "Sho'rva"] },
  { id: 'restaurant', icon: '🍽', label: 'Restoran', dishes: ['Steyk', 'Baliq', 'Salat', 'Pasta', "Sho'rva", 'Garnir'] },
  { id: 'cafe', icon: '☕', label: 'Kofexona', dishes: ['Latte', 'Kapuchino', 'Kruassan', 'Sendvich', 'Chizkeyk', 'Omlet'] },
  { id: 'pizza', icon: '🍕', label: 'Pitsa', dishes: ['Pepperoni', 'Margarita', 'Tovuqli pitsa', 'Sezar salat'] },
  { id: 'asian', icon: '🍣', label: 'Osiyo', dishes: ['Sushi', 'Wok', 'Ramen', 'Guruchli tovuq'] },
];

export default function NutritionPage() {
  const { t } = useI18n();
  const [activeTab, setActiveTab] = useState<'tracker' | 'fridge' | 'street' | 'shopping'>('tracker');
  const [fridgeIngredients, setFridgeIngredients] = useState('');
  const [fridgeRecipe, setFridgeRecipe] = useState<string | null>(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [limit, setLimit] = useState(false);
  const [lastFood, setLastFood] = useState<{ name: string; kcal: number; tip: string; items: { name: string; grams: number; kcal: number }[] } | null>(null);

  const [meals, setMeals] = useState<{ id: number; name: string; kcal: number; p: number; c: number; f: number; time: string }[]>([]);
  const [targetKcal, setTargetKcal] = useState(0);
  const [eatenKcal, setEatenKcal] = useState(0);
  const [region, setRegion] = useState('UZ');
  const [strategy, setStrategy] = useState<{ tip: string | null; carb_cycle: 'high' | 'low' | null } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const isLocal = region === 'UZ' || region === 'CIS';
  const fileRef = React.useRef<HTMLInputElement>(null);
  const galleryRef = React.useRef<HTMLInputElement>(null);
  const [mealText, setMealText] = useState('');
  const [shop, setShop] = useState<any>(null);
  const [shopError, setShopError] = useState<string | null>(null);
  const [venue, setVenue] = useState<string | null>(null);
  const [want, setWant] = useState('');
  const [menuPhoto, setMenuPhoto] = useState<File | null>(null);
  const [eatOut, setEatOut] = useState<any>(null);
  const [eatBusy, setEatBusy] = useState(false);
  const menuRef = React.useRef<HTMLInputElement>(null);
  const bought: string[] = shop ? shop.items.filter((i: any) => i.bought).map((i: any) => t(i.name)) : [];

  // Xarid ro'yxati Xarid va Retsept bo'limlarida kerak — bir marta yuklanadi
  useEffect(() => {
    if ((activeTab === 'shopping' || activeTab === 'fridge') && !shop && !shopError) {
      api('/nutrition/shopping-list').then(setShop).catch((e) => setShopError(e?.message ?? 'Xatolik'));
    }
  }, [activeTab, shop, shopError]);

  // Retsept ochilganda: xariddan olinganlar masalliqlar maydoniga avtomatik yoziladi (foydalanuvchi o'zi yozmagan bo'lsa)
  const boughtKey = bought.join(', ');
  useEffect(() => {
    if (activeTab === 'fridge' && boughtKey && !fridgeIngredients.trim()) setFridgeIngredients(boughtKey.slice(0, 300));
  }, [activeTab, boughtKey]); // eslint-disable-line react-hooks/exhaustive-deps

  const toggleItem = async (id: string, value: boolean) => {
    triggerHaptic('light');
    setShop((s: any) => ({ ...s, items: s.items.map((i: any) => (i.id === id ? { ...i, bought: value } : i)) }));
    try {
      await apiPost(`/nutrition/shopping-list/toggle?item_id=${id}&bought=${value}`);
    } catch {
      setShop((s: any) => ({ ...s, items: s.items.map((i: any) => (i.id === id ? { ...i, bought: !value } : i)) }));
      triggerNotificationFeedback('error');
    }
  };

  const askEatOut = async () => {
    if (!venue || eatBusy) return;
    triggerHaptic('medium');
    setEatBusy(true);
    setError(null);
    try {
      const fd = new FormData();
      fd.append('venue', venue);
      if (want.trim()) fd.append('want', want.trim());
      if (menuPhoto) fd.append('file', await shrinkImage(menuPhoto, 1600, 0.88).catch(() => menuPhoto), 'menu.jpg');
      setEatOut(await api('/nutrition/eat-out', { method: 'POST', body: fd }));
    } catch (e: any) {
      setError(t(e?.message ?? 'Xatolik'));
    } finally {
      setEatBusy(false);
    }
  };

  const handleText = async () => {
    triggerHaptic('medium');
    setIsAnalyzing(true);
    setError(null);
    try {
      const res = await apiPost(`/nutrition/analyze-food?notes=${encodeURIComponent(mealText.trim())}`);
      const n = res.nutrition;
      setLastFood({ name: n.dish_name, kcal: n.calories, tip: n.coach_nutrition_tip, items: n.items ?? [] });
      setMeals((prev) => [
        { id: res.meal_id, name: n.dish_name, kcal: n.calories, p: n.protein_g, c: n.carbs_g, f: n.fats_g,
          time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) },
        ...prev,
      ]);
      setEatenKcal((k) => k + n.calories);
      setMealText('');
      triggerNotificationFeedback('success');
    } catch (e: any) {
      setError(t(e.message ?? 'Tahlil amalga oshmadi'));
      triggerNotificationFeedback('error');
    } finally {
      setIsAnalyzing(false);
    }
  };

  const toMeal = (m: any) => ({
    id: m.id, name: m.dish_name, kcal: m.kcal, p: m.protein_g, c: m.carbs_g ?? 0, f: m.fats_g ?? 0,
    time: new Date(m.logged_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
  });

  useEffect(() => {
    api('/nutrition/today')
      .then((d) => {
        setMeals(d.meals.map(toMeal).reverse());
        setTargetKcal(d.targets.kcal);
        setStrategy(d.strategy);
        setRegion(d.region);
        setEatenKcal(d.totals.kcal);
      })
      .catch((e) => console.error('nutrition load failed', e));
  }, []);

  // Ovqat rasmi: RAM'da tahlil qilinadi, serverda saqlanmaydi
  // fromGallery: rasm oldin olingan bo'lishi mumkin — u olingan vaqt yuboriladi (server faqat oxirgi 48 soatni qabul qiladi)
  const handleVision = async (file: File, fromGallery = false) => {
    triggerHaptic('heavy');
    setIsAnalyzing(true);
    setError(null);
    try {
      const form = new FormData();
      // Telefon rasmi 5 MB dan oshishi mumkin: brauzerda kichraytirib, burilishini to'g'rilab yuboramiz
      form.append('file', await shrinkImage(file, 1600, 0.88).catch(() => file), 'meal.jpg');
      const res = await api(`/nutrition/analyze-food${fromGallery && file.lastModified ? `?eaten_at=${file.lastModified}` : ''}`, { method: 'POST', body: form });
      const n = res.nutrition;
      setLastFood({ name: n.dish_name, kcal: n.calories, tip: n.coach_nutrition_tip, items: n.items ?? [] });
      const when = new Date(res.logged_at ?? Date.now());
      if (when.toDateString() !== new Date().toDateString()) {
        // boshqa kunga yozildi — bugungi ro'yxat va kaloriyaga qo'shilmaydi
        setError(t('Rasm olingan kunga yozildi: {d}', { d: when.toLocaleDateString([], { day: 'numeric', month: 'long' }) }));
        triggerNotificationFeedback('success');
        return;
      }
      setMeals((prev) => [
        { id: res.meal_id, name: n.dish_name, kcal: n.calories, p: n.protein_g, c: n.carbs_g, f: n.fats_g,
          time: when.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) },
        ...prev,
      ]);
      setEatenKcal((k) => k + n.calories);
      triggerNotificationFeedback('success');
    } catch (e: any) {
      setError(t(e.message ?? 'Tahlil amalga oshmadi'));
      setLimit(e?.status === 402);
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
      setError(t(e.message ?? 'Retsept olinmadi'));
    } finally {
      setIsAnalyzing(false);
    }
  };

  return (
    <div className="space-y-4">
      {/* 1. Header */}
      <div className="flex justify-between items-center">
        <div>
          <span className="text-xs text-slate-400">
            {t("Taom rasmini yoki nomini yuboring")}
          </span>
          <h1 className="text-xl font-extrabold text-white">{t("Ovqat va kaloriya")}</h1>
        </div>

        <div className="flex items-center gap-1 text-xs bg-white/[0.04] border border-white/5 px-3 py-1.5 rounded-xl">
          <Flame className="w-4 h-4 text-amber-400" />
          <span className="font-bold text-white">{eatenKcal.toLocaleString()} / {targetKcal.toLocaleString()}</span>
          <span className="text-slate-400 text-[10px]">{t("kkal")}</span>
        </div>
      </div>

      {strategy?.tip && (
        <div className="bg-slate-900 border border-lime-500/30 rounded-2xl p-3 text-xs space-y-1">
          <span className="text-xs font-bold text-lime-300 block">{t("Sizning ovqat strategiyangiz")}</span>
          <p className="text-slate-300">{t(strategy.tip)}</p>
          {strategy.carb_cycle && (
            <p className="text-amber-300 font-semibold">
              {strategy.carb_cycle === 'high' ? t('Bugun: yuqori uglevod kuni (mashq qildingiz)') : t('Bugun: past uglevod kuni (dam)')}
            </p>
          )}
        </div>
      )}

      {/* 2. Kichik Tabs */}
      <div className="grid grid-cols-4 gap-1.5 bg-slate-900/90 p-1 rounded-xl border border-slate-800 text-[11px] font-bold text-center">
        <button
          onClick={() => { triggerHaptic('light'); setActiveTab('tracker'); }}
          className={`min-h-[44px] rounded-xl transition ${activeTab === 'tracker' ? 'bg-lime-500 text-slate-950 font-extrabold' : 'text-slate-400'}`}
        >
          {t("Bugun")}
        </button>
        <button
          onClick={() => { triggerHaptic('light'); setActiveTab('fridge'); }}
          className={`min-h-[44px] rounded-xl transition ${activeTab === 'fridge' ? 'bg-lime-500 text-slate-950 font-extrabold' : 'text-slate-400'}`}
        >
          {t("Retsept")}
        </button>
        <button
          onClick={() => { triggerHaptic('light'); setActiveTab('street'); }}
          className={`min-h-[44px] rounded-xl transition ${activeTab === 'street' ? 'bg-lime-500 text-slate-950 font-extrabold' : 'text-slate-400'}`}
        >
          {t("Kafe")}
        </button>
        <button
          onClick={() => { triggerHaptic('light'); setActiveTab('shopping'); }}
          className={`min-h-[44px] rounded-xl transition ${activeTab === 'shopping' ? 'bg-lime-500 text-slate-950 font-extrabold' : 'text-slate-400'}`}
        >
          {t("Xarid")}
        </button>
      </div>

      {/* 3. Kundalik Rejimi */}
      {activeTab === 'tracker' && (
        <div className="space-y-3">
          {/* Oshni rasmga olish tugmasi */}
          <div className="bg-gradient-to-r from-lime-950/40 to-slate-900 border border-lime-500/30 rounded-2xl p-4 flex items-center justify-between shadow-lg">
            <div>
              <h3 className="font-bold text-sm text-white flex items-center gap-1.5">
                <Sparkles className="w-4 h-4 text-lime-400" />
                {t("Taomni rasmga oling")}
              </h3>
              <p className="text-[11px] text-slate-400 mt-0.5">
                {t("Hozir rasmga oling yoki galereyadan tanlang — oldin olingan rasm o‘sha vaqtga yoziladi.")}
              </p>
            </div>
            <div className="flex flex-col gap-1.5 shrink-0">
              <button
                onClick={() => fileRef.current?.click()}
                disabled={isAnalyzing}
                className="bg-lime-500 hover:bg-lime-400 text-slate-950 px-3 min-h-[40px] rounded-xl font-bold shadow-lg shadow-lime-500/25 active:scale-95 transition flex items-center gap-1 text-xs"
              >
                <Camera className="w-4 h-4" aria-hidden />
                <span>{isAnalyzing ? '...' : t('Kamera')}</span>
              </button>
              <button
                onClick={() => galleryRef.current?.click()}
                disabled={isAnalyzing}
                className="bg-white/10 border border-white/15 text-white px-3 min-h-[40px] rounded-xl font-bold active:scale-95 transition flex items-center gap-1 text-xs"
              >
                <ImageIcon className="w-4 h-4" aria-hidden />
                <span>{t('Galereya')}</span>
              </button>
            </div>
            {/* capture yo'q — galereyadan oldin olingan rasmni tanlash mumkin */}
            <input
              ref={galleryRef}
              type="file"
              accept="image/*"
              className="hidden"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) handleVision(f, true);
                e.target.value = '';
              }}
            />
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
          {limit && <ProLink />}
          {lastFood && (
            <div className="rounded-xl bg-lime-400/10 border border-lime-400/25 p-3 space-y-1.5">
              <div className="flex justify-between gap-2 text-sm font-bold text-white"><span>{lastFood.name}</span><span className="shrink-0">{lastFood.kcal} {t('kkal')}</span></div>
              {lastFood.items.map((i, k) => (
                <div key={k} className="flex justify-between gap-2 text-xs text-slate-300"><span>• {i.name} ~{i.grams} g</span><span className="shrink-0">{i.kcal} {t('kkal')}</span></div>
              ))}
              {lastFood.tip && <p className="text-[11px] text-slate-400 italic">💡 {lastFood.tip}</p>}
              <p className="text-[10px] text-slate-500">{t('Noto‘g‘ri bo‘lsa, pastdagi ro‘yxatda taomni tahrirlang.')}</p>
            </div>
          )}

          {/* Matn bilan kiritish */}
          <div className="bg-white/[0.04] border border-white/5 rounded-xl p-3 space-y-2">
            <span className="text-[11px] text-slate-400">{t("Yoki yozing: nima va qancha yedingiz")}</span>
            <div className="flex gap-2">
              <input
                value={mealText}
                onChange={(e) => setMealText(e.target.value)}
                placeholder={t("200g tovuq to'shi va yasmiq sho'rva")}
                className="flex-1 bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-xs text-white outline-none focus:border-lime-500"
              />
              <button
                onClick={handleText}
                disabled={isAnalyzing || mealText.trim().length < 3}
                className="px-3 py-2 bg-lime-500 text-slate-950 rounded-lg font-bold text-xs disabled:opacity-40"
              >
                {t("Qo'shish")}
              </button>
            </div>
            <p className="text-[10px] text-slate-500 flex items-center gap-1">
              <Mic className="w-3 h-3" /> {t("Ovozli xabarni botning o'ziga yuboring — avtomat matnga aylanadi.")}
            </p>
          </div>

          <BarcodeScanner
            onAdded={(m) => {
              setMeals((list) => [toMeal(m), ...list]);
              setEatenKcal((k) => k + m.kcal);
            }}
          />

          {/* Oxirgi ovqatlar ro'yxati */}
          <div className="space-y-2 pt-2">
            <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block">
              {t("Bugun yeyilgan taomlar")}
            </span>

            {meals.map((m) => (
              <MealItem
                key={m.id}
                meal={m}
                onChange={(next) => {
                  setMeals((list) => (next ? list.map((x) => (x.id === m.id ? next : x)) : list.filter((x) => x.id !== m.id)));
                  setEatenKcal((k) => k - m.kcal + (next?.kcal ?? 0));
                }}
              />
            ))}
          </div>
        </div>
      )}

      {/* 4. Retsept: bor masalliqlardan (xariddan olinganlar avtomatik qo'shiladi) */}
      {activeTab === 'fridge' && (
        <div className="bg-white/[0.04] border border-white/5 rounded-3xl p-4 space-y-3">
          <div>
            <h3 className="font-black text-white flex items-center gap-1.5">
              <Refrigerator className="w-4 h-4 text-sky-400" /> {t('Uydagi mahsulotlardan retsept')}
            </h3>
            <p className="text-xs text-slate-400 mt-1">{t('Bor masalliqlarni yozing — AI 10 daqiqalik, oqsilga boy retsept beradi.')}</p>
          </div>
          {bought.length > 0 && (
            <div className="space-y-1.5">
              <span className="text-xs font-bold text-lime-300">{t('Xariddan olinganlar avtomatik qo‘shildi. Yana qo‘shish:')}</span>
              <div className="flex flex-wrap gap-1.5">
                {bought.map((name) => (
                  <button
                    key={name}
                    onClick={() => setFridgeIngredients((v) => (v.includes(name) ? v : v ? `${v}, ${name}` : name))}
                    className="text-xs px-2.5 py-1.5 rounded-xl bg-lime-400/10 border border-lime-400/30 text-lime-200 active:scale-95"
                  >
                    + {name}
                  </button>
                ))}
              </div>
            </div>
          )}
          <textarea
            value={fridgeIngredients}
            onChange={(e) => setFridgeIngredients(e.target.value.slice(0, 300))}
            placeholder={t('Masalan: 4 ta tuxum, tvorog, kartoshka')}
            className="w-full bg-slate-950 border border-white/10 rounded-xl p-3 text-sm text-white placeholder:text-slate-600 focus:outline-none focus:border-lime-500"
            rows={3}
          />
          <button
            onClick={handleFridgeSubmit}
            disabled={isAnalyzing || fridgeIngredients.trim().length < 2}
            className="w-full min-h-[48px] bg-lime-400 text-slate-950 font-black rounded-2xl text-sm active:scale-[0.98] transition disabled:opacity-40"
          >
            {isAnalyzing ? t('Tayyorlanmoqda…') : t('Retsept olish')}
          </button>
          {fridgeRecipe && (
            <div className="bg-slate-950 border border-lime-500/30 rounded-2xl p-3 text-sm text-slate-200 whitespace-pre-line leading-relaxed">{fridgeRecipe}</div>
          )}
        </div>
      )}

      {/* 5. Kafe: qayerdasiz + menyuda nima bor -> nimani, qanday yeyish */}
      {activeTab === 'street' && (
        <div className="bg-white/[0.04] border border-white/5 rounded-3xl p-4 space-y-3">
          <div>
            <h3 className="font-black text-white flex items-center gap-1.5">
              <Coffee className="w-4 h-4 text-amber-400" /> {t('Kafe yoki restoranda nima yeyay?')}
            </h3>
            <p className="text-xs text-slate-400 mt-1">{t('Qayerdaligingizni tanlang va menyuda nima borligini yozing (yoki menyuni rasmga oling). Bugungi qolgan kaloriyangizga mos tavsiya beraman.')}</p>
          </div>
          <div className="grid grid-cols-3 gap-1.5">
            {VENUES.map((v) => (
              <button
                key={v.id}
                onClick={() => { setVenue(v.id); setEatOut(null); }}
                className={`min-h-[52px] rounded-2xl border text-xs font-bold px-1 transition active:scale-95 ${venue === v.id ? 'bg-lime-400 text-slate-950 border-lime-300' : 'bg-white/[0.03] border-white/10 text-slate-200'}`}
              >
                <span className="block text-base">{v.icon}</span>
                {t(v.label)}
              </button>
            ))}
          </div>
          {venue && (
            <>
              <div className="flex flex-wrap gap-1.5">
                {(VENUES.find((v) => v.id === venue)?.dishes ?? []).map((d) => (
                  <button
                    key={d}
                    onClick={() => setWant((w) => (w.includes(t(d)) ? w : w ? `${w}, ${t(d)}` : t(d)))}
                    className="text-xs px-2.5 py-1.5 rounded-xl bg-white/[0.06] border border-white/10 text-slate-200 active:scale-95"
                  >
                    + {t(d)}
                  </button>
                ))}
              </div>
              <textarea
                value={want}
                onChange={(e) => setWant(e.target.value.slice(0, 500))}
                rows={2}
                placeholder={t('Menyuda nima bor yoki nima yemoqchisiz?')}
                className="w-full bg-slate-950 border border-white/10 rounded-xl p-3 text-sm text-white placeholder:text-slate-600 focus:outline-none focus:border-lime-500"
              />
              <div className="flex gap-2">
                <input ref={menuRef} type="file" accept="image/*" hidden onChange={(e) => setMenuPhoto(e.target.files?.[0] ?? null)} />
                <button onClick={() => menuRef.current?.click()} className="min-h-[48px] px-3 rounded-2xl border border-white/10 text-xs text-slate-200 flex items-center gap-1.5">
                  <Camera className="w-4 h-4" /> {menuPhoto ? t('Menyu rasmi ✓') : t('Menyu rasmi')}
                </button>
                <button
                  onClick={askEatOut}
                  disabled={eatBusy}
                  className="flex-1 min-h-[48px] rounded-2xl bg-lime-400 text-slate-950 text-sm font-black disabled:opacity-40 active:scale-[0.98]"
                >
                  {eatBusy ? t('O‘ylayapman…') : t('Tavsiya olish')}
                </button>
              </div>
            </>
          )}
          {eatOut && (
            <div className="space-y-2">
              <p className="text-xs text-slate-400">
                {t('Bugun qoldi:')} <strong className="text-white">{eatOut.remaining.kcal} {t('kkal')}</strong>, <strong className="text-white">{eatOut.remaining.protein_g} g</strong> {t('oqsil')}
              </p>
              {eatOut.advice ? (
                <>
                  {eatOut.advice.picks.map((p: any, i: number) => (
                    <div key={i} className={`rounded-2xl p-3 border ${i === 0 ? 'bg-lime-400/10 border-lime-400/40' : 'bg-white/[0.03] border-white/10'}`}>
                      <div className="flex justify-between gap-2">
                        <span className="font-bold text-white text-sm">{i === 0 ? '⭐ ' : ''}{p.dish}</span>
                        <span className="text-xs text-slate-400 shrink-0">~{p.kcal} {t('kkal')} · {p.protein_g} g</span>
                      </div>
                      <p className="text-xs text-slate-300 mt-1">{p.how}</p>
                    </div>
                  ))}
                  {eatOut.advice.avoid.length > 0 && <p className="text-xs text-rose-300">✕ {t('Qoching:')} {eatOut.advice.avoid.join('; ')}</p>}
                  <p className="text-xs text-sky-300">🥤 {eatOut.advice.drink}</p>
                  <p className="text-xs text-slate-400">{eatOut.advice.summary}</p>
                </>
              ) : (
                eatOut.tips.map((tip: string) => <p key={tip} className="text-sm text-slate-200 bg-white/[0.03] border border-white/10 rounded-2xl p-3">{t(tip)}</p>)
              )}
            </div>
          )}
        </div>
      )}

      {/* 6. Xarid: shaxsiy haftalik ro'yxat, olinganlarini belgilash */}
      {activeTab === 'shopping' && (
        <div className="bg-white/[0.04] border border-white/5 rounded-3xl p-4 space-y-3">
          <div>
            <h3 className="font-black text-white flex items-center gap-1.5">
              <ShoppingCart className="w-4 h-4 text-lime-400" /> {t('Sizning 1 haftalik xaridingiz')}
            </h3>
            {shop && (
              <p className="text-xs text-slate-400 mt-1">
                {t('Kunlik me’yoringiz ({kcal} kkal, {p} g oqsil) × 7 kun bo‘yicha hisoblandi. Olganingizni belgilang — ular «Retsept»ga avtomatik qo‘shiladi.', { kcal: Math.round(shop.week_targets.kcal / 7), p: Math.round(shop.week_targets.protein_g / 7) })}
              </p>
            )}
          </div>
          {shopError && <p className="text-sm text-amber-300">{t(shopError)}</p>}
          {!shop && !shopError && <p className="text-sm text-slate-500">{t('Yuklanmoqda…')}</p>}
          {shop && (
            <>
              <div className="flex items-center gap-2 text-xs">
                <div className="flex-1 h-2 rounded-full bg-white/10 overflow-hidden">
                  <div className="h-full bg-lime-400 transition-all" style={{ width: `${(shop.items.filter((i: any) => i.bought).length / shop.items.length) * 100}%` }} />
                </div>
                <span className="text-slate-300 font-bold">
                  {shop.items.filter((i: any) => i.bought).length}/{shop.items.length} {t('olindi')}
                </span>
              </div>
              <ul className="space-y-1.5">
                {shop.items.map((it: any) => (
                  <li key={it.id}>
                    <button
                      onClick={() => toggleItem(it.id, !it.bought)}
                      className={`w-full flex items-center gap-3 p-3 rounded-2xl border text-left transition active:scale-[0.99] ${it.bought ? 'bg-lime-400/10 border-lime-400/30' : 'bg-white/[0.03] border-white/10'}`}
                    >
                      <span className={`w-6 h-6 shrink-0 rounded-lg border-2 flex items-center justify-center ${it.bought ? 'bg-lime-400 border-lime-400' : 'border-white/25'}`}>
                        {it.bought && <Check className="w-4 h-4 text-slate-950" strokeWidth={3} />}
                      </span>
                      <span className="flex-1 min-w-0">
                        <span className={`block text-sm font-bold ${it.bought ? 'text-slate-400 line-through' : 'text-white'}`}>{t(it.name)}</span>
                        <span className="block text-[11px] text-slate-500">
                          {t('kuniga ~')}{it.per_day} {it.unit === 'dona' ? t('dona') : 'g'}
                          {it.protein_g >= 20 ? ` · ${it.protein_g} g ${t('oqsil')}` : ''}
                        </span>
                      </span>
                      <span className="text-sm font-black text-lime-300 shrink-0">
                        {it.qty} {it.unit === 'dona' ? t('dona') : t('kg')}
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
              <p className="text-[11px] text-slate-500">
                {t('Bu ro‘yxat haftalik oqsilning ~{p} g ini yopadi (kerak: {need} g). Har dushanba yangilanadi.', { p: shop.covered.protein_g, need: shop.week_targets.protein_g })}
              </p>
            </>
          )}
        </div>
      )}
    </div>
  );
}
