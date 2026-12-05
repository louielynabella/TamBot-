import { toggleTheme, useTheme } from '../../theme/theme.js'
import Button from './Button.jsx'

/**
 * Sun / moon button that switches light and dark mode.
 * Shows the mode it switches TO; labels: { light, dark } (e.g. "Light mode", "Dark mode").
 */
export default function ThemeToggle({ labels, variant = 'ghost', size = 'm', className }) {
  const dark = useTheme() === 'dark'
  return (
    <Button
      variant={variant}
      size={size}
      icon={dark ? 'sun' : 'moon'}
      iconOnly
      label={dark ? labels.light : labels.dark}
      onClick={toggleTheme}
      className={className}
    />
  )
}
