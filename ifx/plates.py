"""Local visual references. Decode in memory only from an explicit desktop selection."""
from pathlib import Path
from PIL import Image, ImageOps


def prepare(paths):
    frames=[]
    for path in paths:
        if Path(path).suffix.lower() not in {'.jpg','.jpeg','.png','.webp'}:
            raise ValueError('Use JPG, PNG or WebP')
        with Image.open(path) as src:
            if src.width*src.height>32000000:
                raise ValueError('Image exceeds 32 MP')
            im=ImageOps.exif_transpose(src).convert('RGB')
            im.thumbnail((1800,1600),Image.Resampling.LANCZOS)
            frames.append(im)
    return frames


def compose(layer,im,t,index):
    # Keep the entire product visible even at the end of a push.
    u=t*t*(3-2*t)
    if index%2:
        u=1-u
    factor=min(860/im.width,755/im.height)*(.91+.09*u)
    plate=im.resize((max(1,round(im.width*factor)),max(1,round(im.height*factor))),Image.Resampling.LANCZOS)
    layer.paste(plate,(round(510-plate.width/2),round(964-plate.height/2+20*(1-u))))
