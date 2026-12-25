import sys; from PIL import Image
out, w, cols = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); ims = [Image.open(p).convert('RGB') for p in sys.argv[4:]]; h = round(w * ims[0].height / ims[0].width); W = Image.new('RGB', (w * cols, h * -(-len(ims) // cols)))
[W.paste(i.resize((w, h), Image.LANCZOS), ((k % cols) * w, (k // cols) * h)) for k, i in enumerate(ims)]; W.save(out)
