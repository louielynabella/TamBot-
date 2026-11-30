import './Mascot.css'

// Vite picks up whatever art exists; missing poses fall back to a placeholder.
const ART = import.meta.glob('../../assets/mascot/*.{svg,png}', { eager: true, import: 'default' })

function findArt(pose) {
  const key = Object.keys(ART).find((path) => path.match(new RegExp(`/${pose}\\.(svg|png)$`)))
  return key ? ART[key] : null
}

/** Decorative: always used beside text, never instead of it, so it is hidden from screen readers. */
export default function Mascot({ pose, size = 160 }) {
  const src = findArt(pose)
  return (
    <span className="mascot" style={{ '--mascot-size': `${size}px` }} aria-hidden="true">
      {src ? <img src={src} alt="" /> : <span className="mascot__placeholder">{pose}</span>}
    </span>
  )
}
