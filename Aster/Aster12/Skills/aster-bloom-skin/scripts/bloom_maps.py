"""Aster Bloom Paint linear 8-bit authoring maps. Requires Pillow."""
from pathlib import Path
import argparse
from PIL import Image

GROUPS = {
    "SkinPaint": ("Warmth", "Form", "Lustre", "Feather"),
    "PaintAndContact": ("Outfit", "Pigment"),
}
BLANK = {"Warmth": 0, "Form": 128, "Lustre": 0, "Feather": 128,
         "Outfit": 0, "Pigment": (255, 255, 255)}

def load(root, name, mode):
    path = root / (name + ".png")
    with Image.open(path) as f:
        if f.format != "PNG" or f.mode != mode:
            raise ValueError(f"{path} must be an 8-bit {mode} PNG, found {f.format} {f.mode}")
        # Avoid converting an RGB16 input silently to an RGB8 image.
        with path.open("rb") as src:
            header = src.read(26)
        if header[24] != 8:
            raise ValueError(f"{path} is not 8-bit")
        if "transparency" in f.info:
            raise ValueError(f"{path} contains a transparency key")
        return f.copy()

def unpack(root):
    result = {}
    for name, fields in GROUPS.items():
        im = load(root, name, "RGBA")
        planes = list(im.split())
        for channel in fields:
            result[channel] = Image.merge("RGB", planes[:3]) if channel == "Pigment" else planes[0]
            del planes[:len(result[channel].getbands())]
    return result

def read_channels(root):
    return {k: load(root / "Channels", k, "RGB" if k == "Pigment" else "L") for k in BLANK}

def validate(ch):
    sizes = {im.size for im in ch.values()}
    if len(sizes) != 1:
        raise ValueError("Channel sizes differ: " + str({k:im.size for k,im in ch.items()}))
    return next(iter(sizes))

def pack(ch):
    validate(ch)
    return {name:Image.merge("RGBA", [plane for k in fields for plane in ch[k].split()])
            for name, fields in GROUPS.items()}

def check(root, expected, baseline=None):
    actual = unpack(root)
    validate(actual)
    mismatches = [k for k in expected if expected[k].size != actual[k].size or
                  expected[k].tobytes() != actual[k].tobytes()]
    if mismatches:
        raise ValueError("Channel mismatch: " + ", ".join(mismatches))
    if baseline:
        old = unpack(baseline)
        changed = [k for k in old if k != "Outfit" and
                   (actual[k].size != old[k].size or actual[k].tobytes() != old[k].tobytes())]
        if changed:
            raise ValueError("Skin changed during outfit swap: " + ", ".join(changed))
        print("All five skin channels match the baseline")

def save(folder, images, replace):
    files = [(folder / (k + ".png"), image) for k,image in images.items()]
    if not replace:
        collisions = [p.name for p,_ in files if p.exists()]
        if collisions:
            raise FileExistsError("Existing outputs: " + ", ".join(collisions) + ". Use a new folder or --replace.")
    folder.mkdir(parents=True, exist_ok=True)
    for path, image in files:
        image.save(path)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["init", "split", "pack", "check", "outfit"])
    p.add_argument("root", type=Path, help="asset folder containing Channels/ and/or the two packed PNGs")
    p.add_argument("--size", type=int, default=2048, help="square resolution for init")
    p.add_argument("--replace", action="store_true", help="allow refresh of outputs for this action")
    p.add_argument("--baseline", type=Path, help="packed mother maps for an outfit-only change")
    option=p.add_mutually_exclusive_group()
    option.add_argument("--contact", type=Path, help="single-channel 8-bit contact PNG for outfit")
    option.add_argument("--clear-contact", action="store_true", help="zero contact for an unfitted outfit")
    args = p.parse_args()
    root = args.root
    if args.action=="outfit":
        if not args.baseline or not (args.contact or args.clear_contact):
            p.error("outfit requires --baseline and --contact FILE or --clear-contact")
        if args.replace or (root.exists() and (not root.is_dir() or any(root.iterdir()))):
            p.error("outfit needs a new or empty destination")
    elif args.contact or args.clear_contact or (args.baseline and args.action!="check"):
        p.error("Use --baseline with check or outfit, contact options only with outfit")
    if args.action == "init":
        if not 1 <= args.size <= 8192:
            p.error("--size for init must be in 1..8192")
        channels = {k:Image.new("RGB" if k=="Pigment" else "L",(args.size,args.size),v)
                    for k,v in BLANK.items()}
    elif args.action == "outfit":
        channels = unpack(args.baseline)
        size = validate(channels)
        if args.contact:
            if args.contact.suffix != ".png":
                p.error("--contact must be an 8-bit grayscale .png file")
            channels["Outfit"] = load(args.contact.parent, args.contact.stem, "L")
        else:
            channels["Outfit"] = Image.new("L", size, 0)
    elif args.action == "split":
        channels = unpack(root)
    else:
        channels = read_channels(root)
    size = validate(channels)
    if args.action in ("init","split","outfit"):
        save(root/"Channels",channels,args.replace)
        channels = read_channels(root)
    if args.action in ("pack","outfit"):
        save(root,pack(channels),args.replace)
    if args.action != "init":
        check(root,channels,args.baseline)
    print(args.action,"OK",root,size)
    print("8-bit ranges:",{k:v.getextrema() for k,v in channels.items()})
if __name__ == "__main__":
    main()
