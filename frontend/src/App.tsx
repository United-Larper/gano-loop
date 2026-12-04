import WorkOrders from './screens/WorkOrders'

// Demo block until G-14's upload picks one. M2's views and the other M3 screens join here.
const BLOCK_ID = 'A01'

function App() {
  return (
    <main style={{ fontFamily: 'system-ui', padding: 24 }}>
      <h1>GanoLoop</h1>
      <WorkOrders blockId={BLOCK_ID} />
    </main>
  )
}

export default App
