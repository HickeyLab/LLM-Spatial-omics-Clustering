"""Apply publication typography to the Figure 4 workflow and map panels."""

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from collections import Counter

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT_DIR = Path('/System/Library/Fonts/Supplemental')


@lru_cache(None)
def arial(size, bold=False, italic=False):
    style = ' Bold Italic' if bold and italic else ' Bold' if bold else ' Italic' if italic else ''
    return ImageFont.truetype(str(FONT_DIR / f'Arial{style}.ttf'), size)


@dataclass
class Label:
    box: tuple
    text: str
    align: str = 'center'
    title: bool = False
    italic: bool = False
    angle: int = 0
    fixed: tuple | None = None
    foreground: str = '#000000'
    background: tuple | None = None
    padding: int = 1


def transform(original, labels, placed_width):
    source = np.asarray(original.convert('RGB'))
    cleaned = source.copy()
    changes_allowed = np.zeros(source.shape[:2], bool)
    point_to_px = source.shape[1] / placed_width
    specifications = []
    for item in labels:
        x0,y0,x1,y1 = item.box
        x0, y0, x1, y1 = max(0,x0-item.padding), max(0,y0-item.padding), min(source.shape[1], x1+item.padding), min(source.shape[0], y1+item.padding)
        patch = source[y0:y1,x0:x1]
        bg = item.background or Counter(map(tuple,patch[::2,::2].reshape(-1,3))).most_common(1)[0][0]
        same = np.max(np.abs(patch.astype(np.int16)-np.asarray(bg,dtype=np.int16)),axis=2) <= 2
        dark = np.max(patch,axis=2) < 160
        if not np.any(dark):
            raise ValueError(f'No old text detected for {item.text} in {item.box}')
        yy,xx=np.where(dark)
        old = (x0+xx.min(),y0+yy.min(),x0+xx.max()+1,y0+yy.max()+1)
        # Preserve rules and colored marks even if they touched a Vision bounding box.
        restore = (~same) & (np.ptp(patch.astype(np.int16),axis=2) <= np.ptp(bg) + 4) & (np.max(patch,axis=2) < max(bg) - 2)
        if item.background is not None:
            restore = (~same) & (np.max(patch,axis=2) < max(bg) - 2)
        cleaned[y0:y1,x0:x1][restore]=bg
        changes_allowed[y0:y1,x0:x1] |= restore
        specifications.append((item, old))
    output = Image.fromarray(cleaned)
    for item, old in specifications:
        if item.fixed is None:
            px = {'left':old[0], 'center': (old[0]+old[2])/2, 'right':old[2]}[item.align]
            py = (old[1]+old[3])/2
        else:
            px,py = item.fixed
        f = arial(round((8 if item.title else 5.5)*point_to_px*4),item.title,item.italic)
        x0,y0,x1,y1 = f.getbbox(item.text)
        tile = Image.new('RGBA',(x1-x0+12,y1-y0+12))
        ImageDraw.Draw(tile).text((6-x0,6-y0),item.text,font=f,fill=item.foreground)
        if item.angle:
            tile = tile.rotate(item.angle,resample=Image.Resampling.BICUBIC,expand=True)
        pix = tile.getchannel('A').getbbox()
        tile = tile.crop(pix)
        tile = tile.resize((max(1,round(tile.width/4)),max(1,round(tile.height/4))),Image.Resampling.LANCZOS)
        tx = round(px-{'left':0,'center':tile.width/2,'right':tile.width}[item.align])
        ty = round(py-tile.height/2)
        if tx<0 or ty<0 or tx+tile.width>output.width or ty+tile.height>output.height:
            raise ValueError(f'Clipped new text {item.text} at {(tx,ty)}')
        alpha = np.asarray(tile.getchannel('A'))
        occupied = np.min(np.asarray(output.crop((tx,ty,tx+tile.width,ty+tile.height))),axis=2)<100
        shared = ((alpha>40) & occupied).sum()
        if shared:
            print(f'Warning: {item.text} at {(tx,ty)} touches {shared} dark pixels')
        output.paste(tile,(tx,ty),tile)
        changes_allowed[ty:ty+tile.height,tx:tx+tile.width] |= alpha>0
    difference=np.any(np.asarray(output)!=source,axis=2)
    assert not np.any(difference & ~changes_allowed)
    return output, {'regular_placement_pt':5.5,'bold_placement_pt':8,'placed_width_pt':placed_width,'replaced_labels':len(labels),'changed_pixels':int(difference.sum()),'pixels_outside_edited_glyph_fields_identical':True}


def workflow_labels():
    x=[(282,83,321,122,'A'),(501,83,807,127,'CODEX images'),(1229,83,1573,122,'Cell-level features'),(2143,83,2470,132,'Leiden clustering'),(2658,83,2968,122,'Astra Annotation'),(3217,83,3505,132,'Cell-type maps'),(1141,261,1164,286,'x'),(1198,261,1222,295,'y'),(1268,249,1440,293,'Marker 1'),(1506,254,1673,289,'Marker 2'),(1758,276,1795,287,'…'),(986,310,1102,360,'Cell 1'),(986,371,1102,421,'Cell 2'),(986,432,1102,482,'Cell 3'),(1022,523,1063,533,'…')]
    return [Label((a,b,c,d),t,title=t=='A',align='left' if t=='A' or t.startswith('Cell ') and t[-1].isdigit() else 'center') for a,b,c,d,t in x]


def map_labels():
    labels=[Label((284,34,314,68),'C',align='left',title=True),Label((697,125,894,162),'Reference',title=True),Label((2153,125,2406,162),'Leiden–Astra',title=True),Label((3073,148,3245,199),'Cell type',align='left'),Label((422,1679,608,1730),'2,000 px',align='left',fixed=(430,1707))]
    cell_types=['Enterocyte','Stroma','Smooth muscle','Plasma','M2 Macrophage','CD8+ T','Nerve','CD66+ Enterocyte','TA','CD4+ T cell','Endothelial','Goblet','MUC1+ Enterocyte','DC','B','Cycling TA','M1 Macrophage','Paneth','Neuroendocrine','Neutrophil','ICC','CD57+ Enterocyte','NK']
    for i,t in enumerate(cell_types):
        y=215+61*i
        labels.append(Label((3134,y,3510,y+38),t,align='left',fixed=(3140,y+17)))
    return labels
