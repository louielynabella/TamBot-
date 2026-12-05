import { useState } from 'react'
import Button from '../../components/atoms/Button.jsx'
import Checkbox from '../../components/atoms/Checkbox.jsx'
import DoseChip from '../../components/atoms/DoseChip.jsx'
import Icon from '../../components/atoms/Icon.jsx'
import { ICON_NAMES } from '../../components/atoms/iconMap.js'
import Input from '../../components/atoms/Input.jsx'
import LanguageChip from '../../components/atoms/LanguageChip.jsx'
import Mascot from '../../components/atoms/Mascot.jsx'
import { MASCOT_POSES } from '../../components/atoms/mascotPoses.js'
import PowerIndicator from '../../components/atoms/PowerIndicator.jsx'
import StatusChip from '../../components/atoms/StatusChip.jsx'
import Tabs from '../../components/atoms/Tabs.jsx'
import Toggle from '../../components/atoms/Toggle.jsx'
import AudioPlayer from '../../components/molecules/AudioPlayer.jsx'
import InlineAlert from '../../components/molecules/InlineAlert.jsx'
import StatCard from '../../components/molecules/StatCard.jsx'
import './gallery.css'

// Dev-only page (/dev/components) to review every variant against design/05–06.
// Sample text here is demo content, not product copy.
const VARIANTS = ['primary', 'secondary', 'ghost', 'text', 'danger']
const SIZES = ['xl', 'l', 'm', 's']
const STATUSES = ['verified', 'lookalike', 'notfound', 'info', 'scanning']

function Section({ title, children }) {
  return (
    <section className="gallery__section">
      <h2 className="t-caps">{title}</h2>
      <div className="gallery__row">{children}</div>
    </section>
  )
}

export default function ComponentGallery() {
  const [tab, setTab] = useState('uses')
  const [shown, setShown] = useState(true)
  const [checked, setChecked] = useState(true)

  return (
    <div className="gallery">
      <h1 className="t-h1">Components</h1>

      <Section title="Button · variants (L)">
        {VARIANTS.map((v) => (
          <Button key={v} variant={v} icon={v === 'danger' ? 'trash' : undefined}>{v}</Button>
        ))}
      </Section>
      {VARIANTS.map((v) => (
        <Section key={v} title={`Button · ${v} · default / hover / pressed / disabled`}>
          <Button variant={v}>Continue</Button>
          <Button variant={v} state="hover">Continue</Button>
          <Button variant={v} state="pressed">Continue</Button>
          <Button variant={v} disabled>Continue</Button>
        </Section>
      ))}
      <Section title="Button · sizes">
        {SIZES.map((s) => (
          <Button key={s} size={s} icon="volume">Read aloud · {s}</Button>
        ))}
        <Button variant="secondary" size="l" icon="mic" iconOnly label="Mic" />
        <Button variant="secondary" size="m" icon="mic" iconOnly label="Mic" />
      </Section>
      <div className="surface-admin">
        <Section title="Button · admin primary (Teal 700)">
          <Button size="m">Save changes</Button>
          <Button size="m" disabled>Save changes</Button>
        </Section>
      </div>

      {['l', 'm', 's'].map((size) => (
        <Section key={size} title={`Status chip · ${size}`}>
          {STATUSES.map((s) => (
            <StatusChip key={s} status={s} size={size} label={s} />
          ))}
        </Section>
      ))}

      <Section title="Dose · language · power">
        <DoseChip strength="5 mg" form="Tablet" />
        <LanguageChip code="EN" label="Language" />
        <LanguageChip code="FIL" label="Language" />
        <PowerIndicator pluggedIn percent={100} pluggedInLabel="Plugged in" />
        <PowerIndicator percent={72} />
        <PowerIndicator percent={24} />
        <PowerIndicator percent={6} />
      </Section>

      <Section title="Input · kiosk L · default / hover / active (typing) / filled / error">
        <Input icon="search" placeholder="Type a medicine name" aria-label="Default" />
        <Input icon="search" placeholder="Type a medicine name" aria-label="Hover" state="hover" />
        <Input icon="search" defaultValue="HYDR" aria-label="Active" state="focus" />
        <Input icon="search" defaultValue="hydrOXYzine" aria-label="Filled" />
        <Input icon="search" defaultValue="HYDRX" aria-label="Error" invalid />
      </Section>
      <div className="surface-admin">
        <Section title="Input · admin M · default / hover / active (typing) / error / disabled">
          <div className="gallery__stack">
            <Input size="m" icon="search" placeholder="Search records" aria-label="Default" />
            <Input size="m" icon="search" placeholder="Search records" aria-label="Hover" state="hover" />
            <Input size="m" icon="search" defaultValue="Losartan" aria-label="Active" state="focus" />
            <Input size="m" icon="search" defaultValue="Losartn" aria-label="Error" invalid />
            <Input size="m" icon="search" placeholder="Search records" aria-label="Disabled" disabled />
          </div>
        </Section>
      </div>

      <Section title="Tabs · toggle · checkbox">
        <Tabs
          label="Demo"
          value={tab}
          onChange={setTab}
          tabs={[{ id: 'uses', label: 'Uses' }, { id: 'precautions', label: 'Precautions' }, { id: 'storage', label: 'Storage' }]}
        />
        <div className="surface-admin gallery__stack">
          <Tabs label="Filter" size="s" value="all" onChange={() => {}} tabs={[{ id: 'all', label: 'All' }, { id: 'verified', label: 'Verified' }, { id: 'draft', label: 'Draft' }]} />
          <Toggle checked={shown} onChange={setShown} label={shown ? 'Shown on kiosk' : 'Hidden'} />
          <Checkbox checked={checked} onChange={setChecked} label={checked ? 'Selected' : 'Not selected'} />
        </div>
      </Section>

      <Section title="Inline alert">
        <div className="gallery__stack gallery__wide">
          <InlineAlert tone="warning" title="Look-alike medicine">Do not confuse with prednisoLONE 5 mg.</InlineAlert>
          <InlineAlert tone="error" title="Not registered" />
          <InlineAlert tone="info" title="Speak clearly, close to the screen" />
          <InlineAlert tone="success" title="Record verified" />
        </div>
      </Section>

      <Section title="Audio player">
        <div className="gallery__stack gallery__wide">
          <AudioPlayer labels={{ read: 'Read aloud', description: 'Reads the medicine name, dose and warnings' }} />
          <AudioPlayer playing elapsed={12} duration={40} labels={{ playing: 'Reading aloud…', pause: 'Pause', stop: 'Stop' }} />
        </div>
      </Section>

      <div className="surface-admin">
        <Section title="Stat card (admin)">
          <StatCard icon="list" label="Medicine records" value="248" note="231 verified · 17 draft" />
          <StatCard icon="swap" label="Look-alike pairs" value="36" note="Reviewed 20 Nov 2026" />
        </Section>
      </div>

      <Section title={`Icons (${ICON_NAMES.length})`}>
        {ICON_NAMES.map((n) => (
          <span key={n} className="gallery__icon">
            <Icon name={n} />
            <small>{n}</small>
          </span>
        ))}
      </Section>

      <Section title="Mascot poses (placeholders until art is exported)">
        {MASCOT_POSES.map((p) => (
          <Mascot key={p} pose={p} size={96} />
        ))}
      </Section>
    </div>
  )
}
