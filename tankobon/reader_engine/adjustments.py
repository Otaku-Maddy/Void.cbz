from PIL import ImageEnhance


def adjust_image(image, brightness=100, rotation=0):
    """Return adjusted pixels without modifying the source image."""
    if not 50 <= brightness <= 150 or rotation not in (0, 90, 180, 270):
        raise ValueError('Invalid image adjustment')
    result = image.convert('RGBA')
    if brightness != 100:
        result = ImageEnhance.Brightness(result).enhance(brightness / 100)
    if rotation:
        result = result.rotate(-rotation, expand=True)
    return result
