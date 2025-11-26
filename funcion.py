def incrustar_texto_en_web(ruta_imagen: str) -> str:
    """Oculta un mensaje fijo dentro de la imagen .web/.webp indicada."""

    from esteganografia import hide_text_in_image

    texto_oculto = "txt"
    return hide_text_in_image(ruta_imagen, texto_oculto, ruta_imagen)
