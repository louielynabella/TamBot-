// Temporary stand-in until Phase 2 builds each screen from the component library.
export default function PlaceholderPage({ title, mockup }) {
  return (
    <section className="placeholder">
      <h1>{title}</h1>
      <p>Placeholder · {mockup}</p>
    </section>
  )
}
