import Button from '../atoms/Button.jsx'
import './AudioPlayer.css'

const formatTime = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`

/**
 * Read-aloud control. Ready: one big button + description. Playing: pause, progress, stop.
 * `labels`: { read, description, playing, pause, stop }
 */
export default function AudioPlayer({ playing, elapsed = 0, duration = 0, labels, onPlay, onPause, onStop }) {
  if (!playing) {
    return (
      <div className="audio audio--ready">
        <Button variant="primary" size="l" icon="volume" onClick={onPlay}>
          {labels.read}
        </Button>
        {labels.description && <p className="audio__description">{labels.description}</p>}
      </div>
    )
  }

  const progress = duration ? Math.min(elapsed / duration, 1) : 0
  return (
    <div className="audio audio--playing">
      <Button variant="primary" size="l" icon="pause" iconOnly label={labels.pause} onClick={onPause} className="audio__pause" />
      <div className="audio__track">
        <div className="audio__meta">
          <span className="audio__title" aria-live="polite">{labels.playing}</span>
          <span className="audio__time">
            {formatTime(elapsed)} / {formatTime(duration)}
          </span>
        </div>
        <div
          className="audio__bar"
          role="progressbar"
          aria-valuemin={0}
          aria-valuemax={duration}
          aria-valuenow={elapsed}
          style={{ '--progress': progress }}
        />
      </div>
      <Button variant="ghost" size="m" icon="stop" onClick={onStop}>
        {labels.stop}
      </Button>
    </div>
  )
}
