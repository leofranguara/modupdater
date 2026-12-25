# Cobblemon Extremo 2.0.0 — Repositorio del Actualizador

Este repositorio mantiene sincronizado automáticamente el modpack de todos los jugadores con **Actualizador Mod**.

**¡No necesitas saber usar Git ni abrir consola!** Cada vez que añadas, edites o borres un archivo aquí, GitHub actualiza `manifest.json` automáticamente en ~15 segundos.

---

## 1. Archivos normales (menos de 25 MB) — Carpeta `files/`

1. Entra en la carpeta correspondiente dentro de `files/`:
   - `files/mods/` → mods `.jar` (< 25 MB)
   - `files/config/` → configuraciones del servidor
   - `files/resourcepacks/` → paquetes de recursos (< 25 MB)
   - `files/shaderpacks/` → shaders `.zip`
   - `files/datapacks/` → datapacks
   - `files/multimedia/` → videos, fotos u otros archivos (< 25 MB)
2. Arriba a la derecha pulsa **`Add file` → `Upload files`** y arrastra los archivos.
3. Escribe una nota corta (ejemplo: `Añadido mod X`) y pulsa el botón verde **`Commit changes`**.
4. Para **quitar** un archivo: ábrelo, pulsa **`...` → `Delete file`** y **`Commit changes`**.
5. Para **editar** un archivo de `config/`: ábrelo, pulsa el **lápiz (`Edit this file`)** y **`Commit changes`**.

---

## 2. Archivos grandes (de 25 MB hasta 2 GB) — Sección `Releases`

Si un mod, resourcepack o video pesa **más de 25 MB** y la web de GitHub no te deja subirlo a `files/`, súbelo en **Releases** (en la barra derecha de este repositorio):

- **`mods-grandes`** → se instala en `mods/`
- **`resourcepacks-grandes`** → se instala en `resourcepacks/`
- **`multimedia-grande`** → se instala en `multimedia/`

**Pasos desde el navegador (sin instalar nada):**
1. En la página principal del repo, haz clic en **`Releases`** (barra derecha).
2. Entra en **`mods-grandes`** (o `resourcepacks-grandes` / `multimedia-grande`).
3. Pulsa el icono del **lápiz (`Edit`)** arriba a la derecha.
4. **Para añadir:** arrastra el archivo (hasta **2 GB** por archivo) en el cuadro de adjuntos abajo.
5. **Para quitar:** haz clic en la **`X`** al lado del archivo viejo.
6. Pulsa el botón verde **`Update release`**.

GitHub Actions detectará el cambio automáticamente, calculará su SHA-256 y actualizará `manifest.json` solo en ~15 segundos.

*(Si alguna vez necesitas forzar la regeneración manual, entra a la pestaña **Actions → Actualizar manifest.json automáticamente → Run workflow**).*

---

## Notas importantes

- **Configuraciones gráficas y de teclado protegidas:** `reglas.json` ignora automáticamente `options.txt`, `sodium-*`, `iris.*`, `cwb.json`, micrófono/teclas de `voicechat`, etc., para no tocar los ajustes personales de los jugadores.
- **Tiempo de reflejo:** Tras pulsar *Commit changes* o *Update release*, espera **1–2 minutos** antes de pulsar *Buscar actualización* en Minecraft.
