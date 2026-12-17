import { describe, expect, it } from 'vitest'
import { screens } from '../App'

describe('proposal screen inventory', () => {
  it('exposes every proposed screen, including the policy confirmation screen', () => {
    expect(screens).toHaveLength(33)
    expect(screens.map(screen => screen.id)).toContain('SCR-30A')
    for (let i = 1; i <= 32; i += 1) {
      if (i === 30) continue
      expect(screens.map(screen => screen.id)).toContain(`SCR-${String(i).padStart(2, '0')}`)
    }
  })
})
