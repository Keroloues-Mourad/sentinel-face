from PIL import Image
import io, zipfile
z=zipfile.ZipFile(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
m={22:"c42_8_png_007.png",23:"c42_6_png_005.png",24:"c42_12_png_011.png",27:"c42_4_png_003.png",28:"c42_9_png_008.png",29:"c42_3_png_002.png",31:"c42_5_png_004.png",32:"c42_28_png_020.png",33:"c42_27_png_019.png",34:"c42_26_png_018.png",35:"c42_32_png_024.png",36:"c42_24_png_016.png",37:"c65_87_png_110.png",38:"c42_29_png_021.png",39:"c42_33_png_025.png",40:"c42_23_png_015.png",42:"c42_25_png_017.png",43:"c42_48_png_033.png",44:"c42_47_png_032.png",45:"c42_52_png_037.png",46:"c42_49_png_034.png",47:"c42_50_png_035.png",48:"c42_46_png_031.png",49:"c42_43_png_028.png",51:"c42_45_png_030.png"}
for k,v in m.items():
    a=Image.open(io.BytesIO(z.read("word/media/image%d.png"%k))).size
    b=Image.open("nb_imgs/"+v).size
    ra=a[0]/a[1]; rb=b[0]/b[1]
    print("image%-3d %4dx%-4d ar %.3f -> %-24s %4dx%-4d ar %.3f  diff %+.2f%%"%(k,a[0],a[1],ra,v,b[0],b[1],rb,100*(rb-ra)/ra))
