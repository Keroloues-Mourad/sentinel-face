import hashlib
pairs=[("nb_imgs\\c42_6_png_005.png",r"C:\graduation face id\New folder (17)\sentinel_work_lfw\results\graphs\lfw_06_confusion.png"),
("nb_imgs\\c42_26_png_018.png",r"C:\graduation face id\New folder (17)\sentinel_work_celebrity\results\graphs\celebrity_06_confusion.png"),
("nb_imgs\\c65_87_png_110.png",r"C:\graduation face id\New folder (17)\sentinel_work_celebrity\results\graphs\celebrity_10_encrypted_template.png")]
for a,b in pairs:
    ha=hashlib.md5(open(a,"rb").read()).hexdigest()
    hb=hashlib.md5(open(b,"rb").read()).hexdigest()
    print(ha==hb, a)
