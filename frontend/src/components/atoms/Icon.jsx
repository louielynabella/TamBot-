import { ICONS } from './iconMap.js'

/** Decorative by default; pass `label` when the icon is the only content. */
export default function Icon({ name, size = 24, label, className }) {
  const Glyph = ICONS[name]
  if (!Glyph) return null
  return (
    <Glyph
      size={size}
      strokeWidth={2}
      className={className}
      aria-hidden={label ? undefined : true}
      aria-label={label}
      role={label ? 'img' : undefined}
      focusable="false"
    />
  )
}
