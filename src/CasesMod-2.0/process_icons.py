import os, urllib.request
from PIL import Image

urls = {
 "cicon_chest": "https://www.codebuff.com/api/v1/generate-image/0771c945-d9c1-4dbb-bcec-64b426a42cee.jpg",
 "cicon_diamond": "https://www.codebuff.com/api/v1/generate-image/4675747c-f43a-4ced-aab7-4602b523704c.jpg",
 "cicon_skull": "https://www.codebuff.com/api/v1/generate-image/5a26fa3e-418f-4547-8899-afb8bdee0da9.jpg",
 "cicon_star": "https://www.codebuff.com/api/v1/generate-image/c1226079-9dbb-4e59-8baf-f36f5c23e16e.jpg",
 "cicon_target": "https://www.codebuff.com/api/v1/generate-image/bce3fbb5-af8e-4038-9db0-7f494542c4f8.jpg",
 "icon_gift": "https://www.codebuff.com/api/v1/generate-image/a26bddb7-2e6e-4347-a789-2e7027b337ba.jpg",
 "icon_roulette": "https://www.codebuff.com/api/v1/generate-image/6e65231a-b8c5-4044-b89c-348835660312.jpg",
}
out = "D:/AI_Work/CasesMod/art/icons"
for name,url in urls.items():
    path = os.path.join(out, name+".jpg")
    urllib.request.urlretrieve(url, path)
    im = Image.open(path).convert("RGB")
    # remove light gray background
    px = im.load()
    w,h = im.size
    for y in range(h):
        for x in range(w):
            r,g,b = px[x,y]
            # neutral light bg
            if r>150 and g>150 and b>150 and max(r,g,b)-min(r,g,b)<25:
                px[x,y] = (0,0,0)
    im = im.convert("RGBA")
    # alpha from luminance-ish: black bg -> transparent
    alpha = im.split()[0].point(lambda v: 0 if v<30 else min(255, int((v-30)/225*255)))  # not ideal
    # Better: use original color saturation; set alpha based on not-bg
    # Recompute alpha: transparent if original was bg
    # We'll just threshold: if pixel is black (bg removed) -> 0 else 255
    a = Image.new("L",(w,h),0)
    ap = a.load()
    for y in range(h):
        for x in range(w):
            r,g,b = im.getpixel((x,y))[:3]
            if not (r==0 and g==0 and b==0):
                ap[x,y]=255
    im.putalpha(a)
    # crop bbox
    bbox = im.getbbox()
    if bbox:
        im = im.crop(bbox)
    im.save(os.path.join(out, name+".png"))
    print("saved", name, im.size)
