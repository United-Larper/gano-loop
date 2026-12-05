import ActionPlan from './screens/ActionPlan'
import FieldCheck from './screens/FieldCheck'
import Retrain from './screens/Retrain'
import EstateScene from './EstateScene'

// Demo block until G-14's upload picks one. M2's views and the other M3 screens join here.
const BLOCK_ID = 'A01'

// The only client-side route: the gang's page (AD-9). Everything else is the manager's app.
const fieldOrder = window.location.pathname.match(/^\/field\/([^/]+)\/?$/)?.[1]

function App() {
  if (fieldOrder) {
    return (
      <main style={{ fontFamily: 'system-ui', padding: 16 }}>
        <FieldCheck workOrderId={fieldOrder} />
      </main>
    )
  }
  return (
    <main style={{ fontFamily: 'system-ui' }}>
      <EstateScene>
        <div className="app-work-orders">
          <ActionPlan blockId={BLOCK_ID} />
          <Retrain />
        </div>
      </EstateScene>
    </main>
  )
}

export default App
