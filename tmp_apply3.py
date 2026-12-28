from docx import Document
from docx.shared import Emu
from PIL import Image

p = r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx"
doc = Document(p)

m = {
    22: "c42_8_png_007.png", 23: "c42_6_png_005.png", 24: "c42_12_png_011.png",
    27: "c42_4_png_003.png", 28: "c42_9_png_008.png", 29: "c42_3_png_002.png",
    31: "c42_5_png_004.png", 32: "c42_28_png_020.png", 33: "c42_27_png_019.png",
    34: "c42_26_png_018.png", 35: "c42_32_png_024.png", 36: "c42_24_png_016.png",
    37: "c65_87_png_110.png", 38: "c42_29_png_021.png", 39: "c42_33_png_025.png",
    40: "c42_23_png_015.png", 42: "c42_25_png_017.png", 43: "c42_48_png_033.png",
    44: "c42_47_png_032.png", 45: "c42_52_png_037.png", 46: "c42_49_png_034.png",
    47: "c42_50_png_035.png", 48: "c42_46_png_031.png", 49: "c42_43_png_028.png",
    51: "c42_45_png_030.png",
}
targets = {"/word/media/image%d.png" % k: v for k, v in m.items()}
sizes = {k: Image.open(r"C:\New-folder--17-\nb_imgs\%s" % v).size for k, v in m.items()}

done = []
for sh in doc.inline_shapes:
    blip = sh._inline.graphic.graphicData.pic.blipFill.blip
    rid = blip.embed
    part = doc.part.related_parts[rid]
    key = str(part.partname)
    if key not in targets:
        continue
    k = int(key.rsplit("image", 1)[1].split(".")[0])
    with open(r"C:\New-folder--17-\nb_imgs\%s" % targets[key], "rb") as f:
        part._blob = f.read()
    w, h = sizes[k]
    sh.height = Emu(int(sh.width * h / w))
    done.append(k)

doc.save(p)
print("replaced", len(done), sorted(done))
