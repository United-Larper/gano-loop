import { STATUS_COLOURS } from './status'

// Placeholder shell: M2's views and M3's screens replace this.
function App() {
  return (
    <main style={{ fontFamily: 'system-ui', padding: 24 }}>
      <h1>GanoLoop</h1>
      <ul>
        {Object.entries(STATUS_COLOURS).map(([status, colour]) => (
          <li key={status} style={{ color: colour }}>{status}</li>
        ))}
      </ul>
    </main>
  )
}

export default App
