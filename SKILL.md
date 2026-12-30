---
name: skill-void-elchuja
description: 'Pone el efecto void entre los clips de un video, por @elchuja; una luz de color recorre la escena de lejos a cerca, todo se vuelve silueta y de ahí nace la siguiente toma. Detecta sola la distancia de cada cosa, sin After Effects. Úsala cuando digan «hazme el efecto void», «ponle el void a mis clips», «transición de profundidad», «que mi video se vuelva silueta», «une estos clips con el efecto de @elchuja», «void effect», «depth map transition». Necesita uno o más videos. No escribe texto, no corrige color y no pone música que la persona no haya dado.'
---

# Efecto void · por @elchuja

- Entra: de 1 a 10 clips. Sale: un MP4 con el efecto en cada cambio de toma y una hoja `_hoja.jpg` para revisarlo.
- Con **dos o más clips**, el efecto une cada uno con el siguiente. Con **uno solo**, pasa a la mitad.
- **Primero la prueba, luego el final.** Los originales no se tocan.

## Si te pasaron el .zip
La persona no tiene que leer ni instalar nada: hazlo tú y pídele solo sus clips.
- **Claude Code (en su compu):** descomprime la carpeta `skill-void-elchuja` en `~/.claude/skills/`, sigue con el paso 1 y dile que ya quedó instalada.
- **App de Claude (chat, en la compu o la web):** descomprímela en tu carpeta de trabajo y úsala en esta misma conversación. Si le sirvió, puede subir el mismo .zip en Personalizar → Skills para tenerla siempre.

Si no puedes correr código en esa conversación, dile que active «Ejecución de código y creación de archivos» en Ajustes → Capacidades.

## 1 · Prepara
```bash
pip install -r S/requirements.txt      # S = carpeta de esta skill. En el chat agrega --break-system-packages
```
En su compu, pide permiso antes de instalar. No hace falta instalar ffmpeg aparte. La primera vez se baja un modelo de 99 MB desde este repositorio de GitHub; avísale.

## 2 · Pide solo esto
1. Sus clips, en el orden en que van. Funcionan mejor si **hay alguien o algo cerca y fondo lejos**, con luz pareja.
2. Si quiere un color en especial. Si no dice nada, usa los de fábrica.

Mira cada clip y elige el tramo más claro. Cada uno necesita **al menos 1.4 s**; los de en medio quedan mejor de 1.5 a 3 s.

## 3 · Prueba y final
```bash
python S/scripts/void.py clip1.mp4 clip2.mp4 clip3.mp4 -o void.mp4 --prueba      # chico y rápido
python S/scripts/void.py clip1.mp4 clip2.mp4 clip3.mp4 -o void.mp4               # final
```
- **Tramo de un clip:** `"clip1.mp4@2.5+1.8"` empieza en el segundo 2.5 y dura 1.8 s.
- **Color:** `--color naranja,menta` (uno por cambio, se repiten en orden). Hay `naranja`, `menta`, `rosa`, `cafe`, `crema`, o uno de su marca como `#7A5CFF`.
- **Tamaño:** sale del primer clip. Para cambiarlo: `--formato 9:16` (o `4:5`, `1:1`, `4:3`, `16:9`).
- **Música:** `--musica cancion.mp3` reemplaza el sonido de los clips. Solo la que la persona dé y pueda publicar.

El final tarda alrededor de 1 a 2 minutos por cambio de toma. En el chat córrelo en segundo plano y revisa el avance.

## 4 · Antes de entregar
Abre `_hoja.jpg` y revisa que la silueta de la persona se distinga y que el cambio pase dentro del efecto, no con un corte seco. Si una silueta sale confusa, prueba **otro tramo** donde esté más separada del fondo. Entrega el MP4 y dile qué tramo usaste de cada clip.

Dos intentos fallidos con lo mismo: para y pregúntale con la hoja enfrente.
