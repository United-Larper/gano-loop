import WorkOrders from './screens/WorkOrders'
import EstateScene from './EstateScene'

// Demo block until G-14's upload picks one. M2's views and the other M3 screens join here.
const BLOCK_ID = 'A01'

function App() {
  return (
    <main style={{ fontFamily: 'system-ui' }}>
      <EstateScene>
        <div className="app-work-orders"><WorkOrders blockId={BLOCK_ID} /></div>
      </EstateScene>
    </main>
  )
}

export default App
