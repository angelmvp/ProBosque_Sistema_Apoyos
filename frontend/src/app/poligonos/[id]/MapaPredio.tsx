"use client";

// Mapa interactivo del predio (HU-10, corrección del profesor): el técnico marca los vértices con clics
// sobre el mapa, puede arrastrarlos y borrarlos con clic derecho. Se carga solo en el navegador (Leaflet usa window).
import * as L from "leaflet";
import "leaflet/dist/leaflet.css";
import { useEffect, useRef } from "react";

export type Vertice = { lat: string; lon: string };
// Zonas de la solicitud, desde GET /api/poligonos/solicitudes/{id}/zona: el municipio (sombreado) y una
// zona cercana más chica (localidad o código postal del predio) donde empezar a buscar el predio.
export type Zona = { tipo: string; nombre: string; detalle?: string; centro: [number, number]; geometria: GeoJSON.Polygon | GeoJSON.MultiPolygon | null };
export type Zonas = { municipio: Zona | null; cercana: Zona | null };
type Props = {
  vertices: Vertice[];
  zonas: Zonas | null;
  mostrarMunicipio: boolean;
  mostrarCercana: boolean;
  ajustar: number; // cambia cuando los vértices vienen de la base o de un archivo: el mapa se encuadra en ellos
  onAgregar?: (v: Vertice) => void;
  onMover?: (indice: number, v: Vertice) => void;
  onQuitar?: (indice: number) => void;
  soloLectura?: boolean; // dictamen técnico (HU-11): solo muestra el polígono capturado, sin editarlo
};

const CENTRO_EDOMEX: L.LatLngTuple = [19.35, -99.63];
const aTexto = (n: number) => n.toFixed(7);

function validos(vertices: Vertice[]) {
  return vertices.map((v, i) => ({ i, lat: Number(v.lat), lon: Number(v.lon), vacio: !v.lat.trim() || !v.lon.trim() }))
    .filter((v) => !v.vacio && Number.isFinite(v.lat) && Number.isFinite(v.lon));
}

export default function MapaPredio({ vertices, zonas, mostrarMunicipio, mostrarCercana, ajustar, onAgregar, onMover, onQuitar, soloLectura = false }: Props) {
  const contenedor = useRef<HTMLDivElement>(null);
  const mapa = useRef<L.Map | null>(null);
  const capa = useRef<L.LayerGroup | null>(null);
  const capaZona = useRef<L.LayerGroup | null>(null);
  const llamadas = useRef({ onAgregar, onMover, onQuitar });
  llamadas.current = { onAgregar, onMover, onQuitar };

  useEffect(() => {
    if (!contenedor.current || mapa.current) return;
    const m = L.map(contenedor.current, { center: CENTRO_EDOMEX, zoom: 9 });
    const satelite = L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
      { maxZoom: 19, attribution: "Imágenes © Esri" }).addTo(m);
    const calles = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png",
      { maxZoom: 19, attribution: "© OpenStreetMap" });
    L.control.layers({ "Satélite": satelite, "Calles": calles }).addTo(m);
    // Internet inestable (2026-12-13): Leaflet va empacado con la app; si no llegan las imágenes del satélite se
    // prueba con calles y, si tampoco, se avisa. Los vértices se siguen marcando sobre el fondo liso.
    satelite.once("tileerror", () => { if (m.hasLayer(satelite) && !m.hasLayer(calles)) { m.removeLayer(satelite); calles.addTo(m); } });
    calles.once("tileerror", () => m.attributionControl.setPrefix("Sin imágenes de mapa (sin internet): los vértices se siguen marcando"));
    if (!soloLectura) m.on("click", (e: L.LeafletMouseEvent) => llamadas.current.onAgregar?.({ lat: aTexto(e.latlng.lat), lon: aTexto(e.latlng.lng) }));
    capaZona.current = L.layerGroup().addTo(m);
    capa.current = L.layerGroup().addTo(m);
    mapa.current = m;
    return () => { m.remove(); mapa.current = null; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Encuadre: en el polígono si ya hay vértices; si no, en la zona cercana y, sin ella, en el municipio.
  useEffect(() => {
    const m = mapa.current;
    if (!m) return;
    const puntos = validos(vertices);
    if (puntos.length) { m.fitBounds(L.latLngBounds(puntos.map((p) => [p.lat, p.lon] as L.LatLngTuple)), { padding: [40, 40], maxZoom: 17 }); return; }
    const zona = zonas?.cercana ?? zonas?.municipio;
    if (zona?.geometria) m.fitBounds(L.geoJSON(zona.geometria).getBounds(), { padding: [20, 20] });
    else if (zona) m.setView(zona.centro, 15);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ajustar, zonas]);

  // Zonas sombreadas: el municipio (azul) y la zona cercana (naranja). No capturan clics, para marcar vértices encima.
  useEffect(() => {
    const grupo = capaZona.current;
    if (!grupo) return;
    grupo.clearLayers();
    if (mostrarMunicipio && zonas?.municipio?.geometria) {
      L.geoJSON(zonas.municipio.geometria, { interactive: false,
        style: { color: "#2F80ED", weight: 2, dashArray: "6 4", fillColor: "#2F80ED", fillOpacity: 0.12 } }).addTo(grupo);
    }
    if (mostrarCercana && zonas?.cercana?.geometria) {
      L.geoJSON(zonas.cercana.geometria, { interactive: false,
        style: { color: "#F2994A", weight: 2.5, fillColor: "#F2994A", fillOpacity: 0.15 } }).addTo(grupo);
    }
  }, [zonas, mostrarMunicipio, mostrarCercana]);

  // Dibujo del polígono y de los vértices numerados (arrastrables).
  useEffect(() => {
    const grupo = capa.current;
    if (!grupo) return;
    grupo.clearLayers();
    const puntos = validos(vertices);
    const latlngs = puntos.map((p) => [p.lat, p.lon] as L.LatLngTuple);
    const estilo = { color: "#F2C94C", weight: 3, fillColor: "#F2C94C", fillOpacity: 0.25 };
    if (latlngs.length >= 3) L.polygon(latlngs, estilo).addTo(grupo);
    else if (latlngs.length === 2) L.polyline(latlngs, estilo).addTo(grupo);
    puntos.forEach((p) => {
      const icono = L.divIcon({ className: "s2-mapa-marca", html: `<span>${p.i + 1}</span>`, iconSize: [26, 26], iconAnchor: [13, 13] });
      const marca = L.marker([p.lat, p.lon], { icon: icono, draggable: !soloLectura,
        title: soloLectura ? `Vértice ${p.i + 1}` : `Vértice ${p.i + 1} (clic derecho para borrarlo)` }).addTo(grupo);
      if (soloLectura) return;
      marca.on("dragend", () => { const ll = marca.getLatLng(); llamadas.current.onMover?.(p.i, { lat: aTexto(ll.lat), lon: aTexto(ll.lng) }); });
      marca.on("contextmenu", () => llamadas.current.onQuitar?.(p.i));
    });
  }, [vertices, soloLectura]);

  return <div ref={contenedor} className="s2-mapa-predio" role="application"
    aria-label={soloLectura ? "Mapa del predio con el polígono capturado" : "Mapa del predio: haz clic para marcar un vértice"} />;
}
