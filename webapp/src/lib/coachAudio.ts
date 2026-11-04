// Bitta umumiy AudioContext: foydalanuvchi tugmani bosgan zahoti yaratiladi (iPhone shunisiz ovoz chiqarmaydi)
let coachAudio: AudioContext | null = null;

export function unlockCoachAudio() {
  try {
    coachAudio ??= new AudioContext();
    coachAudio.resume().catch(() => {});
  } catch {}
}

export const getCoachAudio = () => coachAudio;
