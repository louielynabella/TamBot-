# Component map

Which mockup screen uses which component. Source: `design/04` – `design/10`.
Kiosk parts use size **L/XL** (≥ 64 px targets); admin parts use **M/S** (≥ 40 px). Never mix on one screen.

## Inventory

| Level | Component | Variants / sizes | Sheet |
|---|---|---|---|
| Atom | `Button` | primary · secondary · ghost · text · danger × xl/l/m/s, icon-only | 05 |
| Atom | `Icon` | 46 names, 24 px grid, 2 px stroke | 05 |
| Atom | `StatusChip` | verified · lookalike · notfound · info · scanning × l/m/s | 05 |
| Atom | `DoseChip` | — | 05 |
| Atom | `LanguageChip` | — | 05 |
| Atom | `PowerIndicator` | mains · battery · low · critical (from %) | 05 |
| Atom | `Input` | l (kiosk) · m (admin); focus/error/disabled; `as` input · textarea · select | 05 |
| Atom | `KeyboardKey` | letter · wide | 05 |
| Atom | `Tabs` | l (kiosk) · s (admin segmented) | 05 |
| Atom | `Toggle`, `Checkbox` | — | 05 |
| Atom | `IndexBadge` | numbered circle on result cards / viewfinder | 06, 07 |
| Atom | `Mascot` | 11 poses (image slot until art is exported) | 09 |
| Molecule | `ActionCard` | primary · secondary × l/s | 06 |
| Molecule | `ResultCard` | verified · lookalike · notfound | 06 |
| Molecule | `SearchResultRow` | with/without status chip | 06 |
| Molecule | `InlineAlert` | warning · error · info · success | 06 |
| Molecule | `AudioPlayer` | ready · playing | 06 |
| Molecule | `StatCard` | — (admin) | 06 |
| Molecule | `FormField` | label + Input + hint/error (admin) | 06 |
| Molecule | `SidebarItem` | active · default (admin) | 06 |
| Molecule | `ChoiceRow` | selected · default (language list) | 08 |
| Molecule | `CompareCard` | scanned · confuse-with (look-alike modal) | 08 |
| Molecule | `ScanProgress` | count + dots (scan screen) | 10 |
| Organism | `KioskTopBar` | home · inner · low battery; Voice (mic) button on every screen | 07 |
| Organism | `Modal` | base; 9 variants in `organisms/modals/` | 08 |
| Organism | `OnScreenKeyboard` | docked, full width | 07 |
| Organism | `CameraViewfinder` | up to 5 detected slots; optional `aspect` fits preview + boxes to the camera frame | 07 |
| Organism | `AdminSidebar`, `AdminHeader`, `DataTable` | — | 07 |

## Screens

### Kiosk (personnel) — `design/10-kiosk-screens.png`

| # | Screen (route) | Components |
|---|---|---|
| 1 | Sleep (`/personnel/sleep`) | Mascot(sleeping), Button(primary L), PowerIndicator |
| 2 | Welcome (`/personnel/welcome`) | Mascot(hello), ActionCard(s) × 3 |
| 3 | Home (`/personnel/home`) | KioskTopBar, Mascot(ask), ActionCard(primary L + secondary L × 2) |
| 4 | Scan (`/personnel/scan`) | KioskTopBar, CameraViewfinder, ScanProgress, InlineAlert(error), Button(primary L, ghost L × 2) |
| 4a | Scan + read label (OCR)\*\*\* | Modal/LabelMatch → SearchResultRow × ≤3, StatusChip; then Modal/LookAlike for look-alikes |
| 5 | Scan results (`/personnel/results`) | KioskTopBar, StatusChip(s), ResultCard × n, Button(secondary L, primary L) |
| 6 | Results + look-alike | Modal/LookAlike → CompareCard × 2, Icon, Button(ghost, primary) |
| 7 | Medicine detail (`/personnel/medicine/:id`) | KioskTopBar, StatusChip(s), DoseChip, InlineAlert(warning), Tabs(l), AudioPlayer, Button(ghost L) |
| 8 | Medicine detail, reading aloud | AudioPlayer(playing) |
| 9 | Results + not registered | Modal/NotRegistered → Button(secondary, primary) |
| 10 | Search (`/personnel/search`) | KioskTopBar, Input(l), SearchResultRow × n, StatusChip(s), OnScreenKeyboard → KeyboardKey |
| 11 | Home + voice listening | Modal/VoiceListening → Button(ghost) |
| 12 | Home + voice confirm | Modal/VoiceConfirm → DoseChip, StatusChip, Button(ghost, primary) |
| 12a | Voice: not understood / error\*\*\*\* | Modal/VoiceConfirm without a medicine → Button(ghost, primary) |
| 12b | Voice: help\*\*\*\* | Modal/VoiceHelp → list of commands, Button(primary) |
| 13 | Home + language | Modal/Language → ChoiceRow × 3, Button(primary) |
| 14 | Medicine + still there? | Modal/StillThere → Button(ghost, primary) |
| 15 | Home + battery critical | Modal/BatteryCritical → Mascot(lowBattery), Button(primary) |

### Admin — `design/07-organisms.png` (shell) and `design/08-modal.png`

| Screen (route) | Components |
|---|---|
| Medicine records (`/admin/medicines`) | AdminSidebar → SidebarItem, AdminHeader, Button(ghost S, primary S), DataTable, StatusChip(s), Button(text S, icon-only) for row actions* |
| Delete record | Modal/DeleteRecord → Checkbox, Button(ghost S, danger S) |
| Link code | Modal/LinkCode → FormField, Button(ghost S, primary S) |
| Add / edit medicine (`/admin/medicines/new`, `/admin/medicines/:id`)\*\* | AdminHeader, InlineAlert(s), FormField (input, textarea), Toggle, Tabs(s), Input(select), Button(ghost S, primary S, secondary S, text S icon-only), Modal/LinkCode |
| Look-alike pairs · Kiosk status · Activity log · Sign in | **No mockup yet**: shell + placeholder only |

\* The mockup's table has no actions column. Edit / link / delete icon buttons sit at the end of
each row (agreed with the project owner).

\*\* No mockup: a full page built only from existing parts. Sections: details, kiosk visibility,
EN/FIL/CEB text, look-alikes, barcodes.

\*\*\* No mockup: "Read label instead" sits on the scan screen (agreed with the project owner); the
suggestions modal reuses Modal + SearchResultRow, with the match % in the detail line.

\*\*\*\* No mockup. Voice runs from the top-bar **Voice** button on every kiosk screen and from the
Home card (agreed with the project owner); listening, confirm and help modals live in PersonnelLayout.

`StatCard` appears on the sheets but on no admin screen yet; it is built and shown in the
component gallery (`/dev/components`) until a screen needs it.
