"""Herramienta sencilla de esteganografía basada en bits menos significativos.

Permite ocultar texto en imágenes PNG, extraerlo posteriormente y comprobar
si la imagen contiene o no información oculta siguiendo este esquema.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Optional, Tuple

from PIL import Image

END_MARKER = "1111111111111110"


def text_to_bits(text: str) -> str:
    """Convierte una cadena a su representación binaria (8 bits por carácter)."""

    return "".join(f"{ord(c):08b}" for c in text)


def bits_to_text(bits: str) -> str:
    """Convierte una secuencia de bits (múltiplo de 8) a texto ASCII/UTF-8."""

    chars = [bits[i : i + 8] for i in range(0, len(bits), 8)]
    return "".join(chr(int(c, 2)) for c in chars)


def hide_text_in_image(image_path: str, text: str, output_path: str) -> str:
    """Oculta ``text`` en ``image_path`` y guarda el resultado en ``output_path``."""

    if not text:
        raise ValueError("El texto a ocultar no puede estar vacío.")

    img = Image.open(image_path).convert("RGB")
    pixels = img.load()
    width, height = img.size

    binary_text = text_to_bits(text) + END_MARKER
    capacity = width * height * 3
    if len(binary_text) > capacity:
        raise ValueError(
            "El mensaje es demasiado largo para la imagen seleccionada. "
            f"Se necesitan {len(binary_text)} bits y solo hay {capacity}."
        )

    idx = 0
    total_bits = len(binary_text)
    for y in range(height):
        for x in range(width):
            if idx >= total_bits:
                break

            channels = list(pixels[x, y])
            for channel_idx in range(3):
                if idx >= total_bits:
                    break
                channels[channel_idx] = (channels[channel_idx] & ~1) | int(
                    binary_text[idx]
                )
                idx += 1
            pixels[x, y] = tuple(channels)

        if idx >= total_bits:
            break

    img.save(output_path)
    return output_path


def extract_text_from_image(image_path: str) -> Optional[str]:
    """Extrae el texto oculto, o ``None`` si la imagen no contiene el marcador."""

    img = Image.open(image_path).convert("RGB")
    pixels = img.load()
    width, height = img.size

    bits: list[str] = []
    marker_length = len(END_MARKER)

    for y in range(height):
        for x in range(width):
            for channel in pixels[x, y]:
                bits.append(str(channel & 1))
                if len(bits) >= marker_length and "".join(bits[-marker_length:]) == END_MARKER:
                    payload_bits = "".join(bits[:-marker_length])
                    if not payload_bits:
                        return ""
                    # Descartamos bits sueltos si el largo no es múltiplo de 8.
                    overhang = len(payload_bits) % 8
                    if overhang:
                        payload_bits = payload_bits[: -overhang]
                    return bits_to_text(payload_bits)

    return None


def detect_hidden_text(image_path: str) -> Tuple[bool, Optional[str]]:
    """Indica si hay texto oculto y, de existir, lo devuelve."""

    extracted = extract_text_from_image(image_path)
    return extracted is not None, extracted


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Oculta, extrae y verifica texto oculto en imágenes PNG."
    )
    group = parser.add_mutually_exclusive_group(required=True)

    group.add_argument(
        "-o",
        "--ocultar",
        nargs=2,
        metavar=("IMAGEN", "TEXTO"),
        help="Oculta TEXTO dentro de IMAGEN.",
    )
    parser.add_argument(
        "-d",
        "--destino",
        default="imagen_oculta.png",
        help="Archivo de salida al ocultar texto (solo con -o / --ocultar).",
    )

    group.add_argument(
        "-e",
        "--extraer",
        metavar="IMAGEN",
        help="Extrae texto oculto de IMAGEN.",
    )
    parser.add_argument(
        "-g",
        "--guardar",
        help="Guarda en un archivo el texto extraído (solo con -e / --extraer).",
    )

    group.add_argument(
        "-v",
        "--verificar",
        metavar="IMAGEN",
        help="Comprueba si IMAGEN contiene texto oculto compatible.",
    )

    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.ocultar:
        if args.guardar:
            parser.error("--guardar solo puede usarse al extraer texto.")
        imagen, texto = args.ocultar
        try:
            destino = hide_text_in_image(imagen, texto, args.destino)
        except ValueError as exc:
            parser.error(str(exc))
        print(f"Listo. Imagen generada en {destino}")
        return 0

    if args.extraer:
        if args.destino and args.destino != "imagen_oculta.png":
            parser.error("--destino solo aplica a la opción --ocultar.")
        texto = extract_text_from_image(args.extraer)
        if texto is None:
            print("No se detectó texto oculto con este método.")
            return 1
        print("Texto encontrado:\n" + texto)
        if args.guardar:
            Path(args.guardar).write_text(texto, encoding="utf-8")
            print(f"Texto guardado en {args.guardar}")
        return 0

    if args.verificar:
        if args.destino and args.destino != "imagen_oculta.png":
            parser.error("--destino solo aplica a la opción --ocultar.")
        if args.guardar:
            parser.error("--guardar solo puede usarse al extraer texto.")
        contiene, _ = detect_hidden_text(args.verificar)
        if contiene:
            print("La imagen contiene texto oculto compatible con este script.")
            return 0
        print("La imagen no contiene el marcador de texto oculto.")
        return 1

    parser.error("Debe seleccionarse una acción.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
