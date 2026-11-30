// MOCK DATA ONLY: what's left before the voice-input phase and sign-in exist.
// Medicine records now come from the backend database (see backend/app/seed.py).

// Fake transcript for "Ask by voice". `searchFor` is looked up in the real database.
export const voiceResult = {
  heard: 'What is hydroxyzine used for?',
  searchFor: 'hydroxyzine',
}

export const adminUser = { initials: 'JR', name: 'J. Reyes, RPh', role: 'Pharmacy admin' }
