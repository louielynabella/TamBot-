import Button from '../atoms/Button.jsx'
import Icon from '../atoms/Icon.jsx'
import LanguageChip from '../atoms/LanguageChip.jsx'
import PowerIndicator from '../atoms/PowerIndicator.jsx'
import ThemeToggle from '../atoms/ThemeToggle.jsx'
import './KioskTopBar.css'

/**
 * Kiosk top bar (design/07). Home screen: brand + language + power.
 * Inner screens add the screen title and a Home button.
 * `voice` ({ label, onClick }) adds a mic button for voice commands on every screen
 * (not in the mockup; agreed with the project owner).
 * `theme` ({ light, dark } labels) adds the light / dark mode toggle.
 */
export default function KioskTopBar({ brand, screenTitle, home, voice, theme, language, power }) {
  return (
    <header className="kiosk-bar">
      <div className="kiosk-bar__brand">
        <span className="kiosk-bar__logo">
          <Icon name="pill" size={28} />
        </span>
        <span className="kiosk-bar__name">{brand}</span>
        {screenTitle && <span className="kiosk-bar__screen">{screenTitle}</span>}
      </div>
      <div className="kiosk-bar__tools">
        {voice && (
          <Button variant="ghost" size="m" icon="mic" onClick={voice.onClick}>
            {voice.label}
          </Button>
        )}
        {home && (
          <Button variant="ghost" size="m" icon="home" onClick={home.onClick}>
            {home.label}
          </Button>
        )}
        {theme && <ThemeToggle labels={theme} />}
        <LanguageChip {...language} />
        <PowerIndicator {...power} />
      </div>
    </header>
  )
}
