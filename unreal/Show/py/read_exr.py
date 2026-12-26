import bpy,sys,numpy as np
def rd(p):
    i=bpy.data.images.load(p); i.colorspace_settings.name="Non-Color"; w,h=i.size; a=np.empty(w*h*4,np.float32); i.pixels.foreach_get(a); return a.reshape(h,w,4)[::-1,:,:3]
if __name__=="__main__":
    a=rd(sys.argv[-1]); print("EXR",a.shape,a.max((0,1)),np.percentile(a,[50,99,99.9])); np.save(sys.argv[-1][:-4]+".npy",a)
