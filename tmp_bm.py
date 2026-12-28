import numpy as np, random

def bm_ref(s):
    n=len(s); C=[0]*(n+1); B=[0]*(n+1); C[0]=B[0]=1
    L=0; m=1
    for i in range(n):
        d=s[i]
        for j in range(1,L+1): d ^= C[j]&s[i-j]
        if d==0: m+=1
        elif 2*L<=i:
            T=C[:]; C=[a^b2 for a,b2 in zip(C,[0]*m+B[:n+1-m])]
            L=i+1-L; B=T; m=1
        else:
            C=[a^b2 for a,b2 in zip(C,[0]*m+B[:n+1-m])]; m+=1
    return L

def rint(blk):
    M=len(blk)
    return int.from_bytes(np.packbits(np.asarray(blk,np.uint8), bitorder='big').tobytes(),'big') >> (8*((M+7)//8)-M)

def bm_int(R,M):
    C=1; B=1; L=0; m=1
    for i in range(M):
        W=(R>>(M-1-i)) & ((1<<(L+1))-1)
        d=(C&W).bit_count()&1
        if d:
            T=C; C^=B<<m
            if 2*L<=i:
                L=i+1-L; B=T; m=1
            else: m+=1
        else: m+=1
    return L

random.seed(1)
for M in [3,5,10,20,50,100,500]:
    ok=True
    for _ in range(300):
        s=[random.randint(0,1) for _ in range(M)]
        a=bm_ref(s); b=bm_int(rint(s),M)
        if a!=b:
            ok=False; print('MISMATCH',M,s,a,b); break
    print(M,'ok' if ok else 'FAIL')
for s in [[0,0,1],[0]*20,[1]*20,[1,0,0,0,1,1]]:
    M=len(s); print(s[:6], bm_ref(s), bm_int(rint(s),M))
