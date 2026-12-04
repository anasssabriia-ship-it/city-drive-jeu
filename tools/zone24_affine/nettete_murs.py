"""Netteté sélective des façades floues (roses, passe 2 du 2026-12-03) : à x3, les grandes zones de mur (couleurs
dominantes k-means, peu de détails) et les bandeaux clairs deviennent un enduit net (couleur de la zone x ombrage basse
fréquence de la photo x grain) à bords francs ; le reste (menuiseries, câbles) = photo agrandie Lanczos + accentuation.
Remplace Real-ESRGAN (torch cassé ; l exe ncnn-vulkan n a pas été autorisé à tourner)."""
import cv2, numpy as np
def grain(h,w,seed,amp):
    r=np.random.default_rng(seed); g=cv2.resize(r.standard_normal((h//2,w//2)).astype(np.float32),(w,h))*0.6+r.standard_normal((h,w)).astype(np.float32)*0.5
    g2=cv2.resize(r.standard_normal((h//40+2,w//40+2)).astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC)
    return 1+amp*g/g.std()+0.02*g2/g2.std()
def net5(img,k=3,K=7,seed=1):
    h,w=img.shape[:2]; H,W=h*k,w*k
    flat=cv2.edgePreservingFilter(img,flags=1,sigma_s=20,sigma_r=0.15)
    U=cv2.resize(flat,(W,H),interpolation=cv2.INTER_CUBIC)
    lab=cv2.cvtColor(U,cv2.COLOR_BGR2LAB).reshape(-1,3).astype(np.float32)
    _,_,C=cv2.kmeans(lab[::31],K,None,(cv2.TERM_CRITERIA_EPS+cv2.TERM_CRITERIA_MAX_ITER,20,1.0),2,cv2.KMEANS_PP_CENTERS)
    L=((lab[:,None,:]-C[None])**2).sum(2).argmin(1).reshape(H,W).astype(np.uint8); L=cv2.medianBlur(L,9)
    aire=np.bincount(L.ravel(),minlength=K)/L.size
    gx=cv2.Sobel(cv2.cvtColor(U,cv2.COLOR_BGR2GRAY),cv2.CV_32F,1,0,ksize=5); gy=cv2.Sobel(cv2.cvtColor(U,cv2.COLOR_BGR2GRAY),cv2.CV_32F,0,1,ksize=5)
    calme=cv2.GaussianBlur((np.sqrt(gx*gx+gy*gy)<60).astype(np.float32),(0,0),2*k)>0.75
    murs=[i for i in range(K) if aire[i]>0.08]; clair=int(np.argmax(C[:,0]))
    garde=np.isin(L,murs+[clair])
    M=(garde&(calme|(L==clair))).astype(np.uint8); M=cv2.medianBlur(M*255,9)/255.0
    M=cv2.GaussianBlur(M.astype(np.float32),(0,0),0.8)[...,None]
    Cb=cv2.cvtColor(C.reshape(1,K,3).astype(np.uint8),cv2.COLOR_LAB2BGR).reshape(K,3).astype(np.float32)/255
    O=cv2.resize(img.astype(np.float32)/255,(W,H),interpolation=cv2.INTER_LANCZOS4)
    P=Cb[L]; lo=cv2.GaussianBlur(O,(0,0),5*k); lp=cv2.GaussianBlur(P,(0,0),5*k)
    E=P*np.clip(lo/(lp+1e-3),0.85,1.15)*grain(H,W,seed,0.03)[...,None]
    E=cv2.GaussianBlur(E,(0,0),0.6)
    b=cv2.GaussianBlur(O,(0,0),1.2); Os=O+0.8*(O-b)
    R=Os*(1-M)+E*M
    return np.clip(R*255,0,255).astype(np.uint8)
if False:
    r=cv2.imread('img/rose_00__0_facades.jpg'); c=r[380:835,1383:1728]; o=net5(c)
    cv2.imwrite('t5_b.jpg',np.hstack([cv2.resize(c,(o.shape[1],o.shape[0]),interpolation=cv2.INTER_CUBIC),o]))
