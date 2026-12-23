# Cobblemon Extremo 2.0.0 — Repositorio del Actualizador

Este repositorio mantiene sincronizado automáticamente el modpack de todos los jugadores con **Actualizador Mod**.

**¡No necesitas saber usar Git ni abrir consola!** Cada vez que añadas, edites o borres un archivo aquí, GitHub actualiza `manifest.json` automáticamente en ~10 segundos.

---

## Guía rápida para Admins (desde el navegador)

### 1. Añadir un mod, config, resourcepack, shader o video/foto
1. Entra en la carpeta correspondiente dentro de `files/`:
   - `files/mods/` → mods `.jar` (hasta 95 MB cada uno)
   - `files/config/` → configuraciones del servidor
   - `files/resourcepacks/` → paquetes de recursos
   - `files/shaderpacks/` → shaders `.zip`
   - `files/datapacks/` → datapacks
   - `files/multimedia/` → carpeta auxiliar para videos, fotos u otros archivos enlazados (o crea cualquier carpeta nueva dentro de `files/`)
2. Arriba a la derecha pulsa **Add file → Upload files**.
3. Arrastra los archivos desde tu PC.
4. Escribe una nota corta en *Commit changes* (ejemplo: `"Añadido mod X"`) — **esa nota la verán los jugadores en Minecraft como "Novedades"**.
5. Pulsa el botón verde **Commit changes**.

### 2. Quitar un mod o archivo
1. Entra a `files/mods/` (o la carpeta que corresponda) y haz clic en el archivo que quieres quitar.
2. Arriba a la derecha pulsa los tres puntos **`...` → Delete file**.
3. Pulsa **Commit changes**.
4. La próxima vez que los jugadores actualicen, el mod se eliminará automáticamente de su carpeta `mods/`.

### 3. Editar un archivo de `config/`
1. Abre el archivo dentro de `files/config/`.
2. Pulsa el icono del **lápiz (Edit this file)** arriba a la derecha.
3. Haz tus cambios y pulsa **Commit changes**.

### 4. ¿Cómo subir muchos archivos a la vez? (Opcional)
Instala **GitHub Desktop** (gratis y 100% visual), abre este repositorio, copia/borra archivos en la carpeta `files/` como en cualquier carpeta normal de Windows, y pulsa **Commit to main → Push origin**.

---

## Notas importantes

- **Archivos mayores a 95 MB:** GitHub no permite subir archivos individuales de más de 100 MB dentro de `files/`. Los archivos grandes del modpack (como Cobblemon, ReactiveMusic, etc.) ya están configurados en `reglas.json` dentro de `"external_files"` apuntando directamente a Modrinth. Si quieres añadir otro archivo >100 MB (como un video muy largo), súbelo a **Releases** en GitHub y agrega su enlace + SHA-256 en `reglas.json`.
- **Configuraciones gráficas y de teclado protegidas:** `reglas.json` ignora automáticamente `options.txt`, `sodium-options.json`, `iris.properties`, ajustes de micrófono/teclas de `voicechat`, etc., para no sobrescribir los gráficos ni controles de los jugadores.
- **Tiempo de reflejo:** Tras pulsar *Commit changes*, espera unos **1–2 minutos** (10 s para que GitHub regenere `manifest.json` + caché de GitHub Raw) antes de pulsar *Buscar actualización* en Minecraft.
