// Backend mushak kalitlari => foydalanuvchiga tushunarli nom
export const MUSCLE_UZ: Record<string, string> = {
  chest: "Ko'krak",
  upper_chest: "Yuqori ko'krak",
  lats: 'Orqa qanotlar (lats)',
  traps: 'Trapetsiya',
  lower_back: 'Bel',
  front_delts: 'Old yelka',
  side_delts: "O'rta yelka",
  rear_delts: 'Orqa yelka',
  biceps: 'Biseps',
  triceps: 'Triseps',
  forearms: 'Bilak',
  quads: 'Son (quads)',
  hamstrings: 'Orqa son',
  calves: 'Boldir',
  abs: 'Press',
};

export const muscleLabel = (key: string, t: (s: string) => string = (s) => s) => t(MUSCLE_UZ[key] ?? key);
