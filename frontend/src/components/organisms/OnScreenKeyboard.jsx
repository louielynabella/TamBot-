import KeyboardKey from '../atoms/KeyboardKey.jsx'
import './OnScreenKeyboard.css'

const ROWS = ['QWERTYUIOP', 'ASDFGHJKL', 'ZXCVBNM']

/**
 * Docked QWERTY keyboard (design/07). The kiosk has no physical keyboard.
 * onKey(letter) · onSpace() · onDelete() · onClear(). `labels`: { group, clear, space, delete }
 */
export default function OnScreenKeyboard({ labels, onKey, onSpace, onDelete, onClear }) {
  return (
    <div className="osk" role="group" aria-label={labels.group}>
      {ROWS.map((row, i) => (
        <div key={row} className={`osk__row osk__row--${i}`}>
          {[...row].map((ch) => (
            <KeyboardKey key={ch} label={ch} onPress={() => onKey(ch)} />
          ))}
        </div>
      ))}
      <div className="osk__row osk__row--actions">
        <KeyboardKey label={labels.clear} width={2} onPress={onClear} />
        <KeyboardKey label={labels.space} width={5} onPress={onSpace} />
        <KeyboardKey label={labels.delete} icon="backspace" width={2} onPress={onDelete} />
      </div>
    </div>
  )
}
