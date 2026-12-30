# skill-void-elchuja · skill para Claude

Pone el **efecto void** entre tus clips: una luz de color recorre la escena, todo se vuelve silueta y de ahí nace la siguiente toma. Sin After Effects.

Hecha por [@elchuja](https://instagram.com/elchuja).

## Úsala sin leer nada más
1. [Descarga la skill](https://github.com/Chujachi-AI/skill-void-elchuja/releases/latest/download/skill-void-elchuja.zip).
2. Pásasela a Claude junto con tus clips, en la app de Claude o en Claude Code, y dile: **«hazme el efecto void con estos clips»**.

Claude la lee, prepara lo que falta y te enseña una prueba.

## Qué necesitas
- De 1 a 10 clips tuyos, de 1.4 segundos o más. Quedan mejor si hay alguien cerca y fondo lejos.
- La app de Claude con la ejecución de código activada, o [Claude Code](https://claude.com/claude-code) con Python 3.9 o más nuevo.

## Instalar en Claude Code desde GitHub
> Instálame la skill de https://github.com/Chujachi-AI/skill-void-elchuja en ~/.claude/skills/skill-void-elchuja y revisa que tenga lo necesario.

## Cómo pedirlo
- «Une estos tres clips con el efecto void.»
- «Hazlo vertical y con el morado de mi marca, #7A5CFF.»
- «Del segundo clip usa solo del segundo 4 al 6.»

## Qué no incluye
Música, texto ni corrección de color. La primera vez baja un modelo que mide la distancia de cada cosa (99 MB). Si usas Claude Code, tus videos se procesan en tu compu.

## Licencia
El código es MIT. El modelo es [Depth Anything V2 Small](https://github.com/DepthAnything/Depth-Anything-V2), con licencia Apache 2.0, y vive en la rama `modelo`.
