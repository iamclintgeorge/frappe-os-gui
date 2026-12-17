// Window geometry: a drag always ends, even when its release is never heard.
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { useOS } from '../src/desktop/index'
import { desktopRef } from '../src/desktop/geometry'
import { initRegistry } from '../src/registry'
import { bootWith as osBoot } from './fixtures/os-boot'

const os = useOS()

function pointer(type, x, y, buttons) {
  const event = new MouseEvent(type, { clientX: x, clientY: y, buttons, button: 0, cancelable: true })
  return Object.assign(event, { pointerId: 1 })
}

beforeEach(() => {
  initRegistry(osBoot())
  os.state.windows = []
  os.state.geo = {}
  os.state.activeId = null
  os.state.split = null
  desktopRef.w = 1280
  desktopRef.h = 800
})

afterEach(() => os.onPointerUp())

describe('dragging a window', () => {
  it('follows the pointer while the button is held', () => {
    os.openApp('frappe')
    const start = { ...os.geoMap.value['app:frappe'] }
    os.startDrag('app:frappe', pointer('pointerdown', 100, 100, 1))
    os.onPointerMove(pointer('pointermove', 140, 130, 1))
    expect(os.geoMap.value['app:frappe'].x).toBe(start.x + 40)
    expect(os.geoMap.value['app:frappe'].y).toBe(start.y + 30)
  })

  it('stops when a move arrives with no button held (the release was missed)', () => {
    os.openApp('frappe')
    os.startDrag('app:frappe', pointer('pointerdown', 100, 100, 1))
    os.onPointerMove(pointer('pointermove', 140, 130, 1))
    const dropped = { ...os.geoMap.value['app:frappe'] }
    os.onPointerMove(pointer('pointermove', 400, 400, 0))
    os.onPointerMove(pointer('pointermove', 500, 500, 0))
    expect(os.geoMap.value['app:frappe'].x).toBe(dropped.x)
    expect(os.geoMap.value['app:frappe'].y).toBe(dropped.y)
  })

  it('captures the pointer so a release over an iframe still ends the drag', () => {
    os.openApp('frappe')
    const captured = []
    const event = pointer('pointerdown', 100, 100, 1)
    Object.defineProperty(event, 'currentTarget', { value: { setPointerCapture: (id) => captured.push(id) } })
    os.startDrag('app:frappe', event)
    expect(captured).toEqual([1])
  })
})
