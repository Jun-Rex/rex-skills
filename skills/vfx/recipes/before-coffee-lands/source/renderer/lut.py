# 用法: python lut.py 输出目录。用 Blender 自己的 AgX + Medium High Contrast 生成 3D 查找表: 输入线性值先取 log2, 范围 [-12,7] 档, 65 级
import bpy, numpy as np, os, sys
D=sys.argv[1]; N=65
g=2.0**np.linspace(-12,7,N); B,G,R=np.meshgrid(g,g,g,indexing='ij'); a=np.stack([R,G,B,np.ones_like(R)],-1).reshape(N,N*N,4).astype(np.float32)
bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; v=s.view_settings; v.view_transform='AgX'
for look,name in(('AgX - Medium High Contrast','中高'),):
    v.look=look; v.exposure=0; I=bpy.data.images.new('t'+name,N*N,N,float_buffer=True); I.colorspace_settings.name='Linear Rec.709'; I.pixels.foreach_set(a.ravel()); s.render.image_settings.file_format='PNG'; s.render.image_settings.color_depth='16'; s.render.image_settings.color_mode='RGB'
    f=f'{D}/lut.png'; I.save_render(f,scene=s); import cv2; o=cv2.imread(f,-1)[::-1,:,::-1].astype(np.float32)/65535; np.save(f'{D}/色调.tmp.npy',o.reshape(N,N,N,3)); os.replace(f'{D}/色调.tmp.npy',f'{D}/色调_{name}.npy'); os.remove(f); print(name,o.shape,o.reshape(N,N,N,3)[40,40,40],o.max())
