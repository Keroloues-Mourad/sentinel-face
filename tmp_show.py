p = open(r'C:\New-folder--17-\sentinel_face_identity.py','r',encoding='utf-8').read().splitlines()
def show(start,end):
    for i in range(start-1,min(end,len(p))):
        print(f"{i+1}: {p[i]}")
show(1885,2060)
