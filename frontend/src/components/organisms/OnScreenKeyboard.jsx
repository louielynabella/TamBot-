import { useState } from 'react'
import KeyboardKey from '../atoms/KeyboardKey.jsx'
import './OnScreenKeyboard.css'

// Both layers have 10 / 9 / 7 keys, so switching never changes the keyboard's size.
const LETTERS = ['QWERTYUIOP', 'ASDFGHJKL', 'ZXCVBNM']
const SYMBOLS = ['1234567890', '-/()%+&@#', `.,?!'":`]

/**
 * Docked QWERTY keyboard (design/07). The kiosk has no physical keyboard.
 * The ?123 / ABC key switches between letters and numbers + special characters.
 * onKey(character) · onSpace() · onDelete() · onClear().
 * `labels`: { group, clear, space, delete, symbols, letters }
 */
export default function OnScreenKeyboard({ labels, onKey, onSpace, onDelete, onClear }) {
  const [symbols, setSymbols] = useState(false)
  const rows = symbols ? SYMBOLS : LETTERS

  return (
    <div className="osk" role="group" aria-label={labels.group}>
      {rows.map((row, i) => (
        <div key={row} className={`osk__row osk__row--${i}`}>
          {[...row].map((ch) => (
            <KeyboardKey key={ch} label={ch} onPress={() => onKey(ch)} />
          ))}
        </div>
      ))}
      <div className="osk__row osk__row--actions">
        <KeyboardKey
          label={symbols ? 'ABC' : '?123'}
          ariaLabel={symbols ? labels.letters : labels.symbols}
          width={2}
          onPress={() => setSymbols((s) => !s)}
        />
        <KeyboardKey label={labels.clear} width={2} onPress={onClear} />
        <KeyboardKey label={labels.space} width={4} onPress={onSpace} />
        <KeyboardKey label={labels.delete} icon="backspace" width={2} onPress={onDelete} />
      </div>
    </div>
  )
}
