// Jonli texnika tahlili (telefonda, MediaPipe Pose 33 nuqtasi): burchaklar, takror sanash va xato qoidalari.
// Kamera yon tomondan (profil) qo'yilgan deb hisoblanadi — 2D burchaklar shu holatda eng ishonchli.

export interface Pt {
  x: number;
  y: number;
  visibility?: number;
}

export type Category = 'squat' | 'hinge' | 'push' | 'pull' | 'overhead' | 'curl' | 'extension' | 'raise' | 'generic';
export type Cue =
  | 'not_visible'
  | 'go_deeper'
  | 'lockout_hips'
  | 'go_lower'
  | 'full_extend'
  | 'pull_higher'
  | 'squeeze_top'
  | 'raise_higher'
  | 'raise_too_high'
  | 'chest_up'
  | 'hips_sag'
  | 'back_arch'
  | 'elbow_swing'
  | 'too_fast';

// Ekranda ko'rsatiladigan qisqa ko'rsatmalar (o'zbekcha kalit — t() tarjima qiladi)
export const CUE_TEXT: Record<Cue, string> = {
  not_visible: 'Butun tanangiz kadrga tushsin — telefonni yon tomonga, 2–3 metr uzoqqa qo‘ying',
  go_deeper: 'Chuqurroq o‘tiring: son tizza darajasigacha tushsin',
  lockout_hips: 'Tepada belni to‘liq rostlang, dumbani qising',
  go_lower: 'Pastroq tushing: tirsak 90° gacha bukilsin',
  full_extend: 'Qo‘lni oxirigacha to‘liq rostlang',
  pull_higher: 'Yuqoriroq torting: tirsakni tanaga olib keling',
  squeeze_top: 'Tepada to‘liq qisib, 1 soniya ushlang',
  raise_higher: 'Yelka balandligigacha ko‘taring',
  raise_too_high: 'Yelkadan baland ko‘tarmang — trapetsiya ishlab ketadi',
  chest_up: 'Ko‘krakni ko‘taring, gavda oldinga yiqilmasin',
  hips_sag: 'Belni tushirmang: boshdan tovongacha tekis chiziq',
  back_arch: 'Belni bukmang: pressni tarang ushlang',
  elbow_swing: 'Tirsakni tanaga yopishtiring, silkitmang',
  too_fast: 'Sekinroq: 2 soniya pastga, 1 soniya yuqoriga',
};

const I = { lSh: 11, rSh: 12, lEl: 13, rEl: 14, lWr: 15, rWr: 16, lHip: 23, rHip: 24, lKn: 25, rKn: 26, lAn: 27, rAn: 28 };

export function angle(a: Pt, b: Pt, c: Pt): number {
  const ab = Math.atan2(a.y - b.y, a.x - b.x);
  const cb = Math.atan2(c.y - b.y, c.x - b.x);
  let deg = Math.abs(((ab - cb) * 180) / Math.PI);
  if (deg > 180) deg = 360 - deg;
  return deg;
}

// Vektor (from -> to) va vertikal o'q orasidagi burchak (0 = tik)
export function fromVertical(from: Pt, to: Pt): number {
  return (Math.atan2(Math.abs(to.x - from.x), Math.abs(to.y - from.y)) * 180) / Math.PI;
}

export function categoryFor(exerciseId: string): Category {
  const id = exerciseId.toLowerCase();
  if (/overhead_press|shoulder_press|arnold/.test(id)) return 'overhead';
  if (/pushdown|skull|tricep_extension|overhead_tricep/.test(id)) return 'extension';
  if (/leg_curl|wrist_curl/.test(id)) return 'generic';
  if (/curl|hammer/.test(id)) return 'curl';
  if (/lateral|front_raise|rear_delt|upright_row/.test(id)) return 'raise';
  if (/squat|leg_press|lunge|split|hack/.test(id)) return 'squat';
  if (/deadlift|romanian|good_morning|hip_thrust|rack_pull|back_extension|glute_ham/.test(id)) return 'hinge';
  if (/pull_up|pulldown|row|chin|face_pull/.test(id)) return 'pull';
  if (/bench|press|push_up|dips/.test(id)) return 'push';
  return 'generic';
}

type Joint = 'knee' | 'hip' | 'elbow' | 'shoulder';
interface Cfg {
  joint: Joint;
  mode: 'flex' | 'extend'; // flex: takrorda burchak kichrayadi; extend: kattalashadi
  low: number; // sanash chegaralari (gisterezis: shovqindan ikki marta sanalmasin)
  high: number;
  needMin?: [number, Cue]; // takrordagi eng kichik burchak shundan kichik bo'lsin (chuqurlik)
  needMax?: [number, Cue]; // eng katta burchak shundan katta bo'lsin (to'liq rostlash)
  peakRange?: [number, number]; // ko'tarishlar: cho'qqi shu oraliqda
}

const CFG: Record<Exclude<Category, 'generic'>, Cfg> = {
  squat: { joint: 'knee', mode: 'flex', low: 125, high: 155, needMin: [100, 'go_deeper'] },
  hinge: { joint: 'hip', mode: 'flex', low: 140, high: 160, needMax: [165, 'lockout_hips'] },
  push: { joint: 'elbow', mode: 'flex', low: 110, high: 145, needMin: [95, 'go_lower'], needMax: [155, 'full_extend'] },
  pull: { joint: 'elbow', mode: 'flex', low: 105, high: 140, needMin: [75, 'pull_higher'], needMax: [150, 'full_extend'] },
  curl: { joint: 'elbow', mode: 'flex', low: 95, high: 135, needMin: [60, 'squeeze_top'], needMax: [145, 'full_extend'] },
  extension: { joint: 'elbow', mode: 'extend', low: 105, high: 140, needMax: [158, 'full_extend'] },
  overhead: { joint: 'elbow', mode: 'extend', low: 110, high: 140, needMax: [158, 'full_extend'] },
  raise: { joint: 'shoulder', mode: 'extend', low: 35, high: 62, peakRange: [72, 115] },
};

interface Side {
  sh: Pt;
  el: Pt;
  wr: Pt;
  hip: Pt;
  kn: Pt;
  an: Pt;
}

// Kameraga yaqin (yaxshiroq ko'ringan) tomonni olamiz
function pickSide(lm: Pt[]): { side: Side; vis: number } {
  const v = (i: number) => lm[i]?.visibility ?? 1;
  const left = [I.lSh, I.lEl, I.lWr, I.lHip, I.lKn, I.lAn].reduce((s, i) => s + v(i), 0);
  const right = [I.rSh, I.rEl, I.rWr, I.rHip, I.rKn, I.rAn].reduce((s, i) => s + v(i), 0);
  const L = left >= right;
  const g = (l: number, r: number) => lm[L ? l : r];
  return {
    side: { sh: g(I.lSh, I.rSh), el: g(I.lEl, I.rEl), wr: g(I.lWr, I.rWr), hip: g(I.lHip, I.rHip), kn: g(I.lKn, I.rKn), an: g(I.lAn, I.rAn) },
    vis: Math.max(left, right) / 6,
  };
}

function jointAngle(s: Side, j: Joint): number {
  if (j === 'knee') return angle(s.hip, s.kn, s.an);
  if (j === 'hip') return angle(s.sh, s.hip, s.kn);
  if (j === 'elbow') return angle(s.sh, s.el, s.wr);
  return angle(s.hip, s.sh, s.el);
}

const NEEDS: Record<Joint, (keyof Side)[]> = { knee: ['hip', 'kn', 'an'], hip: ['sh', 'hip', 'kn'], elbow: ['sh', 'el', 'wr'], shoulder: ['hip', 'sh', 'el'] };
const POSTURE_CUES: Cue[] = ['chest_up', 'hips_sag', 'back_arch', 'elbow_swing'];

export interface FrameResult {
  visible: boolean;
  reps: number;
  goodReps: number;
  angle: number | null;
  progress: number; // 0..1 — takror qanchalik chuqur (ekrandagi indikator)
  cue: Cue | null; // hozir ko'rsatiladigan eng muhim ko'rsatma
  lastRep: { good: boolean; issues: Cue[] } | null; // shu kadrda takror tugagan bo'lsa
}

export class RepTracker {
  readonly category: Category;
  private cfg: Cfg;
  private smooth: number | null = null;
  private lastT: number | null = null;
  private phase: 'rest' | 'active' = 'rest';
  private repMin = 999;
  private repMax = 0;
  private restMax = 0; // takrorlar orasidagi eng katta burchak (flex mashqlarda — to'liq rostlangan holat)
  private repStart = 0;
  private repIssues = new Set<Cue>();
  private postureSince: Partial<Record<Cue, number>> = {};
  private lastCue: { cue: Cue; at: number } | null = null;
  reps = 0;
  goodReps = 0;
  issueCounts: Partial<Record<Cue, number>> = {};

  constructor(exerciseId: string) {
    this.category = categoryFor(exerciseId);
    if (this.category !== 'generic') this.cfg = CFG[this.category];
    else this.cfg = /calf|leg|lunge/.test(exerciseId) ? { joint: 'knee', mode: 'flex', low: 125, high: 155 } : { joint: 'elbow', mode: 'flex', low: 110, high: 150 };
  }

  // Doimiy holat qoidalari: 0.4 soniyadan ko'p davom etsagina xato (bir kadrlik shovqin emas)
  private posture(s: Side, t: number): Cue[] {
    const bad = new Set<Cue>();
    const torso = fromVertical(s.hip, s.sh);
    if (this.category === 'squat' && this.phase === 'active' && torso > 55) bad.add('chest_up');
    if (this.category === 'push' && torso > 60 && angle(s.sh, s.hip, s.an) < 155) bad.add('hips_sag'); // gavda gorizontal: otjimaniya
    if (this.category === 'overhead' && torso > 22) bad.add('back_arch');
    if (this.category === 'curl' && angle(s.el, s.sh, s.hip) > 35) bad.add('elbow_swing');
    const out: Cue[] = [];
    for (const c of POSTURE_CUES) {
      if (!bad.has(c)) {
        delete this.postureSince[c];
        continue;
      }
      this.postureSince[c] ??= t;
      if (t - (this.postureSince[c] as number) > 400) out.push(c);
    }
    return out;
  }

  update(landmarks: Pt[] | undefined, t: number): FrameResult {
    const hidden: FrameResult = { visible: false, reps: this.reps, goodReps: this.goodReps, angle: null, progress: 0, cue: 'not_visible', lastRep: null };
    if (!landmarks || landmarks.length < 29) return hidden;
    const { side, vis } = pickSide(landmarks);
    if (vis < 0.45 || !NEEDS[this.cfg.joint].every((k) => (side[k].visibility ?? 1) > 0.5)) return hidden;

    const raw = jointAngle(side, this.cfg.joint);
    // Vaqtga bog'liq tekislash (~70 ms): sekin telefonda (kam kadr) ham burchak kechikmaydi
    const alpha = this.lastT == null ? 1 : 1 - Math.exp(-Math.max(1, t - this.lastT) / 70);
    this.lastT = t;
    this.smooth = this.smooth == null ? raw : this.smooth + (raw - this.smooth) * alpha;
    const a = this.smooth;
    const c = this.cfg;
    const posture = this.posture(side, t);
    let lastRep: FrameResult['lastRep'] = null;

    if (this.phase === 'rest') {
      this.restMax = Math.max(this.restMax, a);
      if (c.mode === 'flex' ? a < c.low : a > c.high) {
        this.phase = 'active';
        this.repStart = t;
        this.repMin = a;
        this.repMax = a;
        this.repIssues = new Set(posture);
        // flex: takrordan oldin to'liq rostlanmagan bo'lsa (masalan, tirsak oxirigacha ochilmadi)
        if (c.mode === 'flex' && c.needMax && this.reps > 0 && this.restMax < c.needMax[0]) this.repIssues.add(c.needMax[1]);
      }
    } else {
      this.repMin = Math.min(this.repMin, a);
      this.repMax = Math.max(this.repMax, a);
      posture.forEach((p) => this.repIssues.add(p));
      if (c.mode === 'flex' ? a > c.high : a < c.low) {
        this.phase = 'rest';
        this.restMax = a;
        if (c.needMin && this.repMin > c.needMin[0]) this.repIssues.add(c.needMin[1]);
        if (c.mode === 'extend' && c.needMax && this.repMax < c.needMax[0]) this.repIssues.add(c.needMax[1]);
        if (c.peakRange && this.repMax < c.peakRange[0]) this.repIssues.add('raise_higher');
        if (c.peakRange && this.repMax > c.peakRange[1]) this.repIssues.add('raise_too_high');
        if (t - this.repStart < 900) this.repIssues.add('too_fast');
        const issues = Array.from(this.repIssues);
        this.reps += 1;
        if (!issues.length) this.goodReps += 1;
        issues.forEach((i) => (this.issueCounts[i] = (this.issueCounts[i] ?? 0) + 1));
        lastRep = { good: !issues.length, issues };
      }
    }

    // Holat xatosi darhol ko'rsatiladi; takror xatosi 2.5 soniya ekranda turadi
    const now = posture[0] ?? lastRep?.issues[0] ?? null;
    if (now) this.lastCue = { cue: now, at: t };
    const cue = now ?? (this.lastCue && t - this.lastCue.at < 2500 ? this.lastCue.cue : null);

    const deep = c.mode === 'flex' ? c.needMin?.[0] ?? c.low - 30 : c.needMax?.[0] ?? c.peakRange?.[0] ?? c.high + 20;
    const progress = c.mode === 'flex' ? (c.high - a) / Math.max(1, c.high - deep) : (a - c.low) / Math.max(1, deep - c.low);
    return { visible: true, reps: this.reps, goodReps: this.goodReps, angle: Math.round(a), progress: Math.max(0, Math.min(1, progress)), cue, lastRep };
  }
}
