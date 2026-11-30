// MOCK DATA ONLY. Medicine text below is placeholder, not clinical guidance.
// Real records come from the pharmacy-verified database once the backend routes exist.

const PLACEHOLDER = ['Placeholder text. Pharmacy will supply the verified content.']

export const medicines = [
  {
    id: 'm1',
    name: 'Losartan',
    generic: 'losartan',
    strength: '50 mg',
    form: 'Tablet',
    status: 'verified',
    codes: ['4800123456701', '4800123456702'],
    verifiedOn: '12 Nov 2026',
    verifiedBy: 'Pharmacy',
    lookAlikeIds: [],
    info: { uses: PLACEHOLDER, precautions: PLACEHOLDER, sideEffects: PLACEHOLDER, storage: PLACEHOLDER },
  },
  {
    id: 'm2',
    name: 'predniSONE',
    generic: 'prednisone',
    strength: '5 mg',
    form: 'Tablet',
    status: 'verified',
    codes: ['4800123456718'],
    verifiedOn: '12 Nov 2026',
    verifiedBy: 'Pharmacy',
    lookAlikeIds: ['m3'],
    info: {
      uses: PLACEHOLDER,
      // From the medicine-detail mockup (design/10)
      precautions: ['Give with food.', 'Do not stop suddenly after long-term use.', 'May raise blood sugar.'],
      sideEffects: PLACEHOLDER,
      storage: PLACEHOLDER,
    },
  },
  {
    id: 'm3',
    name: 'prednisoLONE',
    generic: 'prednisolone',
    strength: '5 mg',
    form: 'Tablet',
    status: 'verified',
    codes: ['4800123456725'],
    verifiedOn: '12 Nov 2026',
    verifiedBy: 'Pharmacy',
    lookAlikeIds: ['m2'],
    info: { uses: PLACEHOLDER, precautions: PLACEHOLDER, sideEffects: PLACEHOLDER, storage: PLACEHOLDER },
  },
  {
    id: 'm4',
    name: 'hydrOXYzine',
    generic: 'hydroxyzine',
    strength: '25 mg',
    form: 'Tablet',
    status: 'verified',
    codes: ['4800123456732'],
    verifiedOn: '20 Nov 2026',
    verifiedBy: 'Pharmacy',
    lookAlikeIds: ['m5'],
    info: { uses: PLACEHOLDER, precautions: PLACEHOLDER, sideEffects: PLACEHOLDER, storage: PLACEHOLDER },
  },
  {
    id: 'm5',
    name: 'hydrALAzine',
    generic: 'hydralazine',
    strength: '25 mg',
    form: 'Tablet',
    status: 'verified',
    codes: ['4800123456749'],
    verifiedOn: '20 Nov 2026',
    verifiedBy: 'Pharmacy',
    lookAlikeIds: ['m4'],
    info: { uses: PLACEHOLDER, precautions: PLACEHOLDER, sideEffects: PLACEHOLDER, storage: PLACEHOLDER },
  },
  {
    // Draft: visible in admin only, never on the kiosk until Pharmacy verifies it.
    id: 'm6',
    name: 'metFORMIN',
    generic: 'metformin',
    strength: '500 mg',
    form: 'Tablet',
    status: 'draft',
    codes: [],
    verifiedOn: null,
    verifiedBy: null,
    lookAlikeIds: [],
    info: { uses: PLACEHOLDER, precautions: PLACEHOLDER, sideEffects: PLACEHOLDER, storage: PLACEHOLDER },
  },
]

// One scan session: three packages in view, as in design/10 (screen 4).
export const scanSession = [
  { slot: 1, code: '4800123456701', medicineId: 'm1', box: { x: 8, y: 14, w: 30, h: 30 } },
  { slot: 2, code: '4800123456718', medicineId: 'm2', box: { x: 34, y: 44, w: 30, h: 32 } },
  { slot: 3, code: '890 1234 567890', medicineId: null, box: { x: 66, y: 10, w: 26, h: 30 } },
]

export const voiceResult = {
  heard: 'What is hydroxyzine used for?',
  medicineId: 'm4',
  soundsLikeId: 'm5',
}

export const adminUser = { initials: 'JR', name: 'J. Reyes, RPh', role: 'Pharmacy admin' }
