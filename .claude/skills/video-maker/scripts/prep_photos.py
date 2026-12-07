import sys, os
from PIL import Image, ImageOps, ImageFilter, ImageEnhance
U, P = sys.argv[1], sys.argv[2]
m = {"003":"c12bda5e","007":"b3742218","014":"a7bb66aa","017":"b71982ff","022":"a8661d55","023":"b5508b33","024":"29e5be00","025":"75ce2b5e","036":"1908b5f0","037":"072bc4be","038":"41bd74ce","039":"bfeddcd0","041":"576d2831","043":"f13cf6a3","044":"a385c0a0","050":"0aff8273","060":"97179256","064":"2391808b","074":"ef975b2e","081":"807f1bb6"}
for k,v in m.items():
    im = ImageOps.exif_transpose(Image.open(f"{U}/{v}-image.jpg")).convert("RGB")
    w,h = im.size
    card = im.copy(); card.thumbnail((1400,1400), Image.LANCZOS)
    card.save(f"{P}/p{k}.jpg", quality=90)
    # blurred background 1920x1080 cover
    bg = ImageOps.fit(im, (1920,1080), Image.LANCZOS, centering=(0.5,0.45))
    bg = bg.resize((480,270), Image.LANCZOS).filter(ImageFilter.GaussianBlur(10)).resize((1920,1080), Image.LANCZOS)
    bg = ImageEnhance.Brightness(bg).enhance(0.42); bg = ImageEnhance.Color(bg).enhance(0.85)
    bg.save(f"{P}/bg{k}.jpg", quality=85)
    print(k, w, h)
# full-bleed sharp versions for title/ending
for k,c in (("003",0.42),("007",0.5)):
    im = ImageOps.exif_transpose(Image.open(f"{U}/{m[k]}-image.jpg")).convert("RGB")
    ImageOps.fit(im,(2112,1188),Image.LANCZOS,centering=(0.5,c)).save(f"{P}/full{k}.jpg", quality=90)
