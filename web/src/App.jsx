import React, { useEffect, useRef } from 'react'
import maplibregl from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'

// Blank base map of Delhi. TODO: add district layer, hex CAI layer (deck.gl), sliders, optimizer panel.
// Base tiles: replace STYLE with a free-tier provider key (MapTiler/Stadia) or self-hosted tiles.
const STYLE = { version: 8, sources: { osm: { type: 'raster', tiles: ['https://tile.openstreetmap.org/{z}/{x}/{y}.png'], tileSize: 256, attribution: '© OpenStreetMap contributors' } }, layers: [{ id: 'osm', type: 'raster', source: 'osm' }] }

export default function App() {
  const ref = useRef(null)
  useEffect(() => {
    const map = new maplibregl.Map({ container: ref.current, style: STYLE, center: [77.209, 28.614], zoom: 10 })
    return () => map.remove()
  }, [])
  return <div ref={ref} style={{ width: '100vw', height: '100vh' }} />
}
