"""Draw the 64 retained-cell Figure S8 values in the published layout."""
from argparse import ArgumentParser
import csv
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASELINE_SHA256 = '07dbcbc8b8295388af6ccd1349e0f152737f0a7b957f67bcbb2451699a11332c'
SCORES_SHA256 = 'd0d24b2da21bbacacbf6b373bb73c46cafdbc1768a77e2666d779265c8d738c7'
FIGURE_SIZE = (3900, 2352)
COLORBAR = (1170, 2167, 2731)
MAX_PERCENT = 75
ARIAL = Path('/System/Library/Fonts/Supplemental/Arial.ttf')
PANELS = (('A','google','Argon'), ('B','anthropic','Opus'),
          ('C','openai','Astra'), ('D','deepseek','DeepSeek'))
METHODS = (('leiden','Leiden'), ('pixie_tiff','PIXIE'),
           ('spatialsort','SpatialSort'), ('flowsom','FlowSOM'))
INPUTS = (('selected_names','Selected names'), ('selected_means','Selected means'),
          ('all_means','All means'), ('all_means_fractions','Means + fractions'))
X_INTERVALS = ((478,790), (793,1105), (1108,1420), (1423,1735))
Y_INTERVALS = (((390,548), (551,708), (711,869), (872,1029)),
               ((1376,1533), (1536,1694), (1697,1854), (1857,2015)))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read_scores(path):
    with path.open(newline='') as handle:
        rows = [row for row in csv.DictReader(handle) if row['scope']=='equal_region']
    scores = {(row['family'],row['method'],row['input']): row for row in rows}
    expected = {(family,method,key) for _,family,_ in PANELS for method,_ in METHODS for key,_ in INPUTS}
    if len(rows)!=64 or set(scores)!=expected:
        raise ValueError('The scores must contain one aggregate for each of the 64 published cells.')
    return scores


def get_text_bbox(tile, background):
    y,x = np.where(np.any(tile != background, axis=2))
    return int(x.min()), int(y.min()), int(x.max())+1, int(y.max())+1


def render(baseline, scores_input, output, font_path):
    if digest(baseline)!=BASELINE_SHA256 or digest(scores_input)!=SCORES_SHA256:
        raise ValueError('Input hashes differ from the published S8 baseline or verified scores.')
    with Image.open(baseline) as original:
        if original.size != FIGURE_SIZE or original.mode != 'RGB':
            raise ValueError('Expected the native RGB Figure S8 artwork.')
        raw = np.asarray(original).copy()
        dpi = original.info['dpi']
    updated = raw.copy()
    allowed = np.zeros(raw.shape[:2], dtype=bool)
    scores = read_scores(scores_input)
    font = ImageFont.truetype(str(font_path),46)
    palette_left, palette_y, palette_right = COLORBAR
    palette = raw[palette_y,palette_left:palette_right]
    verification_rows=[]

    def color(percent):
        if not 0 <= percent <= MAX_PERCENT:
            raise ValueError(f'Agreement {percent} falls outside the published color scale.')
        return palette[round(percent/MAX_PERCENT*(len(palette)-1))]

    for panel_index,(panel,family,model) in enumerate(PANELS):
        for row_index,(method,method_label) in enumerate(METHODS):
            for col_index,(input_key,input_label) in enumerate(INPUTS):
                row = scores[(family,method,input_key)]
                fixed = 100*float(row['fixed_agreement'])
                retained = 100*float(row['conditional_agreement'])
                if int(row['retained_cells'])+int(row['excluded_cells']) != 62369:
                    raise ValueError('The B004 retained and excluded counts must sum to 62,369.')
                dx = 1942*(panel_index%2)
                x0,x1 = (x+dx for x in X_INTERVALS[col_index])
                y0,y1 = Y_INTERVALS[panel_index//2][row_index]
                old_tile = raw[y0:y1,x0:x1]
                old_background = old_tile[10,10]
                calibration_error = int(np.abs(old_background.astype(int)-color(fixed)).max())
                if calibration_error>2:
                    raise ValueError(f'Tile and fixed score do not match in {panel}/{method}/{input_key}.')
                text_box = get_text_bbox(old_tile, old_background)
                if not (text_box[0]>50 and text_box[1]>35 and text_box[2]<260 and text_box[3]<125):
                    raise ValueError('Unexpected text placement or extra markings inside a published tile.')
                old_glyph = Image.new('L',(200,100))
                ImageDraw.Draw(old_glyph).text((100,50),f'{fixed:.1f}',fill=255,font=font,anchor='mm')
                old_glyph_box = old_glyph.getbbox()
                text_center = (x0 + round((text_box[0]+text_box[2]-old_glyph_box[0]-old_glyph_box[2])/2) + 100,
                               y0 + round((text_box[1]+text_box[3]-old_glyph_box[1]-old_glyph_box[3])/2) + 50)
                edge = raw[y0-1:y1+1,x0-1:x1+1].astype(float)
                old_tint = 255-old_background.astype(float)
                shade = np.clip((255-edge)@old_tint/(old_tint@old_tint),0,1)
                shade[1:-1,1:-1] = 1
                background = color(retained)
                updated[y0-1:y1+1,x0-1:x1+1] = np.rint(255-shade[:,:,None]*(255-background.astype(float))).astype(np.uint8)
                allowed[y0-1:y1+1,x0-1:x1+1] = True
                verification_rows.append({
                    'panel':panel,'family':family,'model':model,'method':method_label,'input':input_label,
                    'plot_row':row_index,'plot_column':col_index,'x0':x0,'y0':y0,'x1_exclusive':x1,'y1_exclusive':y1,
                    'text_anchor_x':text_center[0],'text_anchor_y':text_center[1],
                    'baseline_percent':format(fixed,'.12f'),'retained_percent':format(retained,'.12f'),
                    'displayed_percent':f'{retained:.1f}','retained_cells':row['retained_cells'],
                    'excluded_cells':row['excluded_cells'],'correct_cells':row['correct_cells'],
                    'fill_rgb':','.join(map(str,background)),'baseline_palette_error_max_channel':calibration_error,
                })
    figure = Image.fromarray(updated)
    draw = ImageDraw.Draw(figure)
    for entry in verification_rows:
        draw.text((entry['text_anchor_x'],entry['text_anchor_y']),entry['displayed_percent'],font=font,anchor='mm',fill='black')
    changed_pixels = np.any(np.asarray(figure)!=raw,axis=2)
    if np.any(changed_pixels & ~allowed):
        raise ValueError('A pixel changed outside the published heatmap tile boxes.')
    for entry in verification_rows:
        if not np.any(changed_pixels[entry['y0']:entry['y1_exclusive'],entry['x0']:entry['x1_exclusive']]):
            raise ValueError('An intended heatmap tile was not updated.')
    output.parent.mkdir(parents=True,exist_ok=True)
    figure.save(output,dpi=dpi,optimize=True)
    with Image.open(output) as saved:
        assert saved.size == FIGURE_SIZE and saved.info['dpi'] == dpi
        assert np.array_equal(np.asarray(saved),np.asarray(figure))
    with output.with_name('figure_s8_plot_values.csv').open('w',newline='') as handle:
        writer=csv.DictWriter(handle,fieldnames=verification_rows[0].keys());writer.writeheader();writer.writerows(verification_rows)
    receipt={
        'public_baseline_commit':'bd1465b4bda5277f2fd78ea53b57b1c0288a60bf',
        'baseline_sha256':digest(baseline),'score_source_sha256':digest(scores_input),
        'output_png_sha256':digest(output),'dimensions_px':list(FIGURE_SIZE),'dpi':list(dpi),
        'plotted_conditions':len(verification_rows),'changed_pixel_count':int(changed_pixels.sum()),
        'pixel_identical_outside_heatmap_tiles':True,'color_scale_percent':[0,MAX_PERCENT],
        'retained_percent_range':[min(float(x['retained_percent']) for x in verification_rows),max(float(x['retained_percent']) for x in verification_rows)],
    }
    output.with_name('verification.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt,indent=2))


if __name__ == '__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('baseline',type=Path,help='Pinned public Figure S8 PNG')
    parser.add_argument('scores',type=Path,help='Verified condition scores CSV')
    parser.add_argument('output',type=Path,help='Retained-cell Figure S8 PNG')
    parser.add_argument('--font',type=Path,default=ARIAL,help='Arial Regular font file')
    args=parser.parse_args()
    render(args.baseline,args.scores,args.output,args.font)
