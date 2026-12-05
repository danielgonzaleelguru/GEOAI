"""Genera un mapa interactivo a partir del GeoJSON local (sin paquetes extra)."""

import json
from pathlib import Path


def generar_mapa():
    carpeta = Path(__file__).resolve().parent
    datos = json.loads((carpeta / "sitios_magdalena.geojson").read_text(encoding="utf-8-sig"))
    ruta_iglesias = carpeta / "iglesias_patrimoniales_magdalena.geojson"
    pendientes = 0
    if ruta_iglesias.exists():
        iglesias = json.loads(ruta_iglesias.read_text(encoding="utf-8-sig"))
        for iglesia in iglesias["features"]:
            iglesia.setdefault("properties", {})["categoria"] = "Iglesias patrimoniales"
            pendientes += iglesia.get("geometry") is None
            datos["features"].append(iglesia)
    contenido = json.dumps(datos, ensure_ascii=False).replace("<", "\\u003c")
    plantilla = r"""<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Sitios del Magdalena</title>
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
  <style>
    body { margin:0; font-family:Arial,sans-serif; color:#173344; display:flex; flex-direction:column; height:100vh; }
    header { padding:16px 24px; background:#f4f8fa; }
    h1 { margin:0 0 6px; font-size:24px; }
    p { margin:4px 0; font-size:14px; }
    #mapa { flex:1; min-height:420px; }
    .leyenda { background:white; padding:12px; border-radius:6px; line-height:1.8; }
    .color { display:inline-block; width:12px; height:12px; border-radius:50%; margin-right:8px; }
  </style>
</head>
<body>
  <header>
    <h1>Sitios del Magdalena</h1>
    <p id="resumen"></p>
    <p>Haz clic en un punto para consultar sus datos. Activa o desactiva categorías en el control del mapa.</p>
    <p>Los centros aproximados representan ubicaciones de referencia, no la extensión de los territorios.</p>
    <p>Iglesias: declaratorias BIC nacionales de MinCulturas; ubicaciones de referencia, no levantamientos topográficos.</p>
  </header>
  <div id="mapa" aria-label="Mapa de sitios del Magdalena"></div>
  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
  <script>
    const datos = __GEOJSON__;
    const mapa = L.map('mapa').setView([10.5, -74.3], 8);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom:19, attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
    }).addTo(mapa);
    const colores = ['#b45309','#0369a1','#7e22ce','#15803d','#be123c'];
    const categorias = [...new Set(datos.features.map(f => f.properties?.categoria || 'Sin categoría'))].sort();
    const capas = Object.fromEntries(categorias.map(c => [c,L.featureGroup().addTo(mapa)]));
    const posiciones = [];
    const colorCategoria = c => c === 'Iglesias patrimoniales' ? '#be123c' : colores[categorias.indexOf(c)%colores.length];
    const escapar = valor => String(valor ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    for (const f of datos.features) {
      if (f.geometry?.type !== 'Point') continue;
      const [lon,lat] = f.geometry.coordinates;
      if (!Number.isFinite(lat) || !Number.isFinite(lon) || Math.abs(lat)>90 || Math.abs(lon)>180) continue;
      const p = f.properties || {};
      const categoria = p.categoria || 'Sin categoría';
      let detalle = `<strong>${escapar(p.nombre || 'Sin nombre')}</strong><br>`;
      for (const [clave,etiqueta] of [['categoria','Categoría'],['municipio_reportado','Municipio'],['pueblo_reportado','Pueblo reportado'],['precision','Precisión']]) {
        if (p[clave]) detalle += `${etiqueta}: ${escapar(p[clave])}<br>`;
      }
      for (const [clave,etiqueta] of [['municipio','Municipio'],['sector','Sector'],['codigo_bic','Código BIC'],['ambito','Ámbito'],['acto_declaratoria','Declaratoria'],['estado_ubicacion','Ubicación']]) {
        if (p[clave]) detalle += `${etiqueta}: ${escapar(p[clave])}<br>`;
      }
      for (const [clave,etiqueta] of [['fuente_declaratoria','Fuente oficial de la declaratoria'],['fuente_ubicacion','Fuente de ubicación']]) {
        if (p[clave] && /^https?:\/\//i.test(p[clave])) detalle += `<a href="${escapar(p[clave])}" target="_blank" rel="noopener noreferrer">${etiqueta}</a><br>`;
      }
      detalle += `Coordenadas: ${lat.toFixed(6)}, ${lon.toFixed(6)}`;
      if (p.fuente && /^https?:\/\//i.test(p.fuente)) detalle += `<br><a href="${escapar(p.fuente)}" target="_blank" rel="noopener noreferrer">Fuente OpenStreetMap</a>`;
      L.circleMarker([lat,lon], {radius:categoria === 'Iglesias patrimoniales' ? 9 : 7,color:'#fff',weight:2,fillColor:colorCategoria(categoria),fillOpacity:0.9})
        .bindTooltip(String(p.nombre || 'Sin nombre').replace(/[&<>"']/g, c => escapar(c)))
        .bindPopup(detalle).addTo(capas[categoria]);
      posiciones.push([lat,lon]);
    }
    if (posiciones.length) mapa.fitBounds(L.latLngBounds(posiciones),{padding:[30,30],maxZoom:14});
    L.control.layers(null,capas,{collapsed:false}).addTo(mapa);
    L.control.scale({imperial:false}).addTo(mapa);
    const leyenda = L.control({position:'bottomright'});
    leyenda.onAdd = () => {
      const div = L.DomUtil.create('div','leyenda');
      div.innerHTML = categorias.map(c => `<span class="color" style="background:${colorCategoria(c)}"></span>${escapar(c)} (${capas[c].getLayers().length})`).join('<br>');
      return div;
    };
    leyenda.addTo(mapa);
    document.getElementById('resumen').textContent = `${posiciones.length} puntos · ${capas['Iglesias patrimoniales']?.getLayers().length || 0} iglesias · WGS84` + (__PENDIENTES__ ? ` · ${__PENDIENTES__} iglesias sin ubicación` : '');
  </script>
</body>
</html>
"""
    salida = carpeta / "mapa_sitios_magdalena.html"
    salida.write_text(plantilla.replace("__GEOJSON__", contenido).replace("__PENDIENTES__", str(pendientes)), encoding="utf-8")
    return salida


if __name__ == "__main__":
    print(generar_mapa())
