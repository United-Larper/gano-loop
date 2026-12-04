import type { Status } from './types'

// The only place status colours live (spine AD-6). M2 may retune the hex values here.
export const STATUS_COLOURS: Record<Status, string> = {
  healthy: '#3a7d44',
  at_risk: '#e0a100',
  suspected: '#d9480f',
  confirmed: '#a61e1e',
  cleared: '#6c8ebf',
}
