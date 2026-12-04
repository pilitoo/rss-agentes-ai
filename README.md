# Resumen RSS de blogs de IA

Este script de Python consulta los feeds de [LangChain](https://www.langchain.com/blog/rss.xml), [Vercel](https://vercel.com/atom) y [OpenAI](https://openai.com/news/rss.xml) con `feedparser`. El resumen reúne las publicaciones nuevas de los últimos siete días y muestra su título, fecha y enlace de la más reciente a la más antigua.

## Cómo ejecutarlo

Usá Python 3.9 o posterior en macOS o Linux. Desde una terminal, cloná el repositorio, instalá la dependencia y ejecutá el script.

```bash
git clone https://github.com/pilitoo/rss-agentes-ai.git
cd rss-agentes-ai
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python resumen.py
```

Para generar el resumen de nuevo, ejecutá `.venv/bin/python resumen.py`.

## Qué guarda

- `resumen.md` se actualiza en cada ejecución que consulta correctamente los tres feeds. Si no hay publicaciones nuevas, el archivo lo indica.
- `vistas.json` conserva los enlaces que ya aparecieron en un resumen para evitar duplicados entre feeds y ejecuciones. Si borrás este archivo, la próxima ejecución volverá a incluir las publicaciones disponibles de los últimos siete días.

Los archivos se generan junto a `resumen.py` y quedan excluidos de Git. El filtro abarca las últimas 168 horas y el resumen muestra las fechas en la zona horaria de tu equipo. El script toma la fecha de publicación del feed y usa la de actualización cuando falta la primera. Si falla la descarga de algún feed, el script informa el error y conserva el resumen y el historial anteriores.
