import fcntl
import html
import json
import re
import sys
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import quote, urldefrag, urlsplit
from urllib.request import Request, urlopen

import feedparser


FEEDS = {
    "LangChain": "https://www.langchain.com/blog/rss.xml",
    "Vercel": "https://vercel.com/atom",
    "OpenAI": "https://openai.com/news/rss.xml",
}


@dataclass(frozen=True)
class Publicacion:
    titulo: str
    fecha: datetime
    enlace: str


def leer_feed(nombre: str, url: str) -> list:
    request = Request(url, headers={"User-Agent": "rss-agentes-ai/1.0"})
    try:
        with urlopen(request, timeout=20) as response:
            feed = feedparser.parse(
                response.read(),
                response_headers={
                    "content-type": response.headers.get("Content-Type", ""),
                    "content-location": response.url,
                },
            )
    except OSError as error:
        raise OSError(f"No se pudo descargar el feed de {nombre}: {error}") from error

    if not feed.version or (feed.bozo and not feed.entries):
        raise ValueError(f"El feed de {nombre} no devolvió un RSS o Atom válido.")
    return feed.entries


def publicaciones_recientes(ahora: datetime) -> list[Publicacion]:
    desde = ahora - timedelta(days=7)
    recientes = []
    for nombre, url in FEEDS.items():
        for entrada in leer_feed(nombre, url):
            fecha_feed = entrada.get("published_parsed") or entrada.get("updated_parsed")
            titulo = " ".join(html.unescape(entrada.get("title", "")).split())
            enlace = entrada.get("link", "").strip()
            if not fecha_feed or not titulo or not enlace:
                continue

            fecha = datetime(*fecha_feed[:6], tzinfo=timezone.utc)
            if not desde <= fecha <= ahora:
                continue

            try:
                enlace, _ = urldefrag(enlace)
                partes = urlsplit(enlace)
            except ValueError:
                continue
            if partes.scheme not in {"http", "https"} or not partes.hostname:
                continue

            recientes.append(Publicacion(titulo, fecha, enlace))

    return sorted(recientes, key=lambda publicacion: publicacion.fecha, reverse=True)


def leer_vistas(ruta: Path) -> set[str]:
    try:
        with ruta.open(encoding="utf-8") as archivo:
            enlaces = json.load(archivo)
    except FileNotFoundError:
        return set()
    except json.JSONDecodeError as error:
        raise ValueError(f"{ruta.name} contiene JSON inválido.") from error

    if not isinstance(enlaces, list) or not all(isinstance(e, str) for e in enlaces):
        raise ValueError(f"{ruta.name} debe contener una lista de enlaces.")
    return set(enlaces)


def guardar(ruta: Path, contenido: str) -> None:
    archivo = NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=ruta.parent, delete=False
    )
    temporal = Path(archivo.name)
    try:
        with archivo:
            archivo.write(contenido)
        temporal.replace(ruta)
    finally:
        temporal.unlink(missing_ok=True)


def crear_markdown(publicaciones: list[Publicacion], ahora: datetime) -> str:
    lineas = [f"# Resumen de publicaciones del {ahora.astimezone():%Y-%m-%d}", ""]
    if not publicaciones:
        lineas.append("No hay publicaciones nuevas de los últimos 7 días.")

    for publicacion in publicaciones:
        titulo = html.escape(publicacion.titulo, quote=False)
        titulo = re.sub(r"([\\`*_\[\]~])", r"\\\1", titulo)
        enlace = quote(publicacion.enlace, safe=":/?#[]@!$&'()*+,;=%")
        fecha = publicacion.fecha.astimezone().isoformat(sep=" ", timespec="minutes")
        lineas.append(f"- {fecha} · [{titulo}](<{enlace}>)")

    return "\n".join(lineas) + "\n"


def main() -> int:
    directorio = Path(__file__).resolve().parent
    resumen = directorio / "resumen.md"
    historial = directorio / "vistas.json"
    ahora = datetime.now(timezone.utc)

    try:
        recientes = publicaciones_recientes(ahora)
        with (directorio / ".resumen.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            vistas = leer_vistas(historial)
            nuevas = []
            for publicacion in recientes:
                if publicacion.enlace in vistas:
                    continue
                vistas.add(publicacion.enlace)
                nuevas.append(publicacion)

            guardar(resumen, crear_markdown(nuevas, ahora))
            guardar(
                historial, json.dumps(sorted(vistas), ensure_ascii=False, indent=2) + "\n"
            )
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(f"{resumen.name} generado con {len(nuevas)} publicaciones nuevas.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
