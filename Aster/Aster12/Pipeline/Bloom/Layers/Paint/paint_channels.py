"""Lossless PNG channel separation for artists. No color conversion, no premultiply.
Usage: python paint_channels.py split | pack | check [--folder PATH]
"""
from pathlib import Path
import argparse
from PIL import Image
def run():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mode',choices=['split','pack','check'])
    ap.add_argument('--folder',type=Path,default=Path(__file__).resolve().parent)
    args=ap.parse_args()
    dest=args.folder/'Channels'
    maps={'SkinPaint.png':(('Warmth','L'),('Form','L'),('Lustre','L'),('Feather','L')),
          'PaintAndContact.png':(('Outfit','L'),('Pigment','RGB'))}
    if args.mode=='split':dest.mkdir(exist_ok=True)
    for name,fields in maps.items():
        path=args.folder/name
        if args.mode!='pack':
            source=Image.open(path)
            assert source.size==(2048,2048) and source.mode=='RGBA'
            split=source.split()
        out=[]
        for key,channels in fields:
            target=dest/(key+'.png')
            if args.mode=='split':
                count=len(channels)
                Image.merge(channels,split[:count]).save(target)
                split=split[count:]
            with Image.open(target) as img:
                assert img.size==(2048,2048) and img.mode==channels,(target,img.mode,img.size)
                out.extend(img.split())
        merged=Image.merge('RGBA',out)
        if args.mode=='pack':
            merged.save(path)
        else:
            assert merged.tobytes()==source.tobytes(),name
        print(args.mode,name,'2048 RGBA')
if __name__=='__main__':run()
