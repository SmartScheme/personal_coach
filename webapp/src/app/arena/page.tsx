'use client';

import React, { useState } from 'react';
import { 
  Swords, ShieldAlert, Trophy, Share2, Flame, 
  Users, UserPlus, CheckCircle, Crown, Sparkles
} from 'lucide-react';
import { triggerHaptic } from '@/lib/telegram';

export default function ArenaPage() {
  const [showStoryModal, setShowStoryModal] = useState(false);

  return (
    <div className="space-y-4">
      {/* 1. Header & RPG Status */}
      <div className="flex justify-between items-center bg-gradient-to-r from-amber-950/40 via-slate-900 to-slate-900 border border-amber-500/30 p-4 rounded-2xl">
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 rounded-xl bg-amber-500/20 border border-amber-500/40 flex items-center justify-center font-black text-amber-400">
            <Crown className="w-6 h-6" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="font-extrabold text-white text-base">TITAN RANK B</h2>
              <span className="text-[10px] px-2 py-0.5 rounded-full bg-amber-500/20 text-amber-300 font-bold border border-amber-500/30">
                1,450 XP
              </span>
            </div>
            <p className="text-xs text-slate-400">Wilks Kuchi: 342.5 • Top 5%</p>
          </div>
        </div>
      </div>

      {/* 2. 1v1 Gym Bro Duel Kartochkasi */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4 space-y-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Swords className="w-5 h-5 text-emerald-400" />
            <h3 className="font-bold text-sm text-white">1v1 Gym Bro Duel</h3>
          </div>
          <span className="text-[10px] text-amber-400 font-bold bg-amber-500/10 px-2 py-0.5 rounded-full border border-amber-500/20">
            18 kun qoldi
          </span>
        </div>

        {/* Duel Hisobi */}
        <div className="bg-slate-950 border border-slate-800 rounded-xl p-3 flex items-center justify-between">
          <div className="text-center flex-1">
            <span className="text-xs font-bold text-white block">Siz (Titan)</span>
            <span className="text-2xl font-black text-emerald-400">24</span>
            <span className="text-[10px] text-slate-500 block">ball</span>
          </div>

          <div className="font-extrabold text-sm text-slate-500 px-3">VS</div>

          <div className="text-center flex-1">
            <span className="text-xs font-bold text-slate-300 block">@sherzod_fit</span>
            <span className="text-2xl font-black text-rose-400">21</span>
            <span className="text-[10px] text-slate-500 block">ball</span>
          </div>
        </div>

        <p className="text-[11px] text-slate-400 leading-relaxed">
          🏆 <strong>Qoida:</strong> Har bir to'liq bajarilgan zal kuni va yopilgan oqsil normasi uchun +1 ball. Mashqni qoldirgan ball yo'qotadi!
        </p>

        <button
          onClick={() => {
            triggerHaptic('medium');
            alert("Do'stingizga yuborish uchun havola nusxalandi: https://t.me/peak_coach_bot?start=duel_999999");
          }}
          className="w-full py-2.5 bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 rounded-xl text-xs font-bold flex items-center justify-center gap-2 active:scale-95 transition"
        >
          <UserPlus className="w-4 h-4 text-emerald-400" />
          <span>Yangi Do'stni Duelga Chaqirish</span>
        </button>
      </div>

      {/* 3. Oylik Boss Fight Sinovi */}
      <div className="bg-gradient-to-br from-purple-950/40 to-slate-900 border border-purple-500/30 rounded-2xl p-4 space-y-3">
        <div className="flex items-center gap-2 text-purple-400">
          <ShieldAlert className="w-5 h-5" />
          <h3 className="font-bold text-sm text-white">Oylik Boss Fight (PR Sinovi)</h3>
        </div>

        <div className="space-y-1">
          <span className="text-xs font-bold text-purple-300">
            🔥 Toji Rank A'ga o'tish sinovi:
          </span>
          <p className="text-xs text-slate-300">
            Turnikda <strong>+20 kg tosh osib 5 marta</strong> toza tortinish yoki <strong>Jim lejada 100 kg x 8 marta</strong> qilish!
          </p>
        </div>

        <div className="flex items-center justify-between text-xs pt-1">
          <span className="text-slate-400">Mukofot: <strong className="text-amber-400">+500 XP & Profil Ramkasi</strong></span>
          <button
            onClick={() => {
              triggerHaptic('heavy');
              alert("Boss Fight rejimi faollashdi! Natijani belgilash uchun videoga olib yuborishingiz mumkin.");
            }}
            className="px-3 py-1.5 bg-purple-600 hover:bg-purple-500 text-white font-bold rounded-lg text-xs"
          >
            Qabul Qilish ⚡️
          </button>
        </div>
      </div>

      {/* 4. Instagram / Telegram Story PR Generator */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4 space-y-3">
        <div className="flex justify-between items-center">
          <div>
            <h3 className="font-bold text-sm text-white flex items-center gap-1.5">
              <Sparkles className="w-4 h-4 text-amber-400" />
              Story Uchun PR Kartochkasi
            </h3>
            <p className="text-xs text-slate-400">
              Yangi shaxsiy rekordingizni do'stlaringizga ko'rsating.
            </p>
          </div>
          <button
            onClick={() => {
              triggerHaptic('medium');
              setShowStoryModal(true);
            }}
            className="px-3 py-2 bg-gradient-to-r from-amber-500 to-yellow-500 text-slate-950 font-extrabold rounded-xl text-xs active:scale-95 transition"
          >
            Yaratish ✨
          </button>
        </div>
      </div>

      {/* Story Preview Modal */}
      {showStoryModal && (
        <div className="fixed inset-0 bg-black/80 backdrop-blur-md flex items-center justify-center p-4 z-50">
          <div className="bg-gradient-to-b from-slate-900 to-black border border-amber-500/50 p-6 rounded-3xl max-w-sm w-full text-center space-y-4 shadow-2xl">
            <span className="text-[10px] uppercase font-bold tracking-widest text-amber-400">
              NEW PERSONAL RECORD (PR)
            </span>

            <div className="py-2">
              <h2 className="text-2xl font-black text-white">JIM LEJA</h2>
              <div className="text-4xl font-extrabold text-transparent bg-clip-text bg-gradient-to-r from-amber-400 to-yellow-200 my-1">
                100 KG
              </div>
              <span className="text-xs text-emerald-400 font-semibold">Toji Fushiguro Protocolda erishildi</span>
            </div>

            <div className="flex justify-between text-xs border-t border-slate-800 pt-3 text-slate-400">
              <span>Titan Standarti</span>
              <span>🔥 18 Kunlik Olov</span>
            </div>

            <div className="flex gap-2">
              <button
                onClick={() => {
                  triggerHaptic('light');
                  setShowStoryModal(false);
                }}
                className="flex-1 py-2.5 rounded-xl bg-slate-800 text-slate-300 font-semibold text-xs"
              >
                Yopish
              </button>
              <button
                onClick={() => {
                  triggerHaptic('heavy');
                  alert("Story uchun rasm saqlandi! Telegram yoki Instagram Story'ga ulashing.");
                  setShowStoryModal(false);
                }}
                className="flex-1 py-2.5 rounded-xl bg-gradient-to-r from-emerald-500 to-teal-400 text-slate-950 font-bold text-xs flex items-center justify-center gap-1.5"
              >
                <Share2 className="w-4 h-4" />
                <span>Ulashish</span>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
