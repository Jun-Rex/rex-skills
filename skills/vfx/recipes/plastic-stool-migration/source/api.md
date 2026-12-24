# 渲染器接口：想自己写新镜头，照这个来

`import rt`（rt.py，封装 C++ 光追，Embree）。所有数组 numpy float32。单位米，Z 朝上。运行时要在 source/ 里。

## 原型和实例
- `R.mesh(name, V(n,3), F(m,3), mat, N=None(自动平滑,夹角大处自动断), attr=None(n,2)) -> pid`；mat 是整数或 (m,) 每面一个。attr=[磨白0..1, 透光0..1]。同名只注册一次，直接返回旧 pid。
- 材质号：0 透光塑料（凳子） 1 草叶/树叶（双面透光） 2 泥土地面（程序化土色，按世界坐标） 3 深色哑金属 4 黑尼龙/黑塑料 5 黑网布（半透孔） 6 旧胶合板 7 水面 8 普通漫反射（石头、树干、土丘） 9 亮金属 10 水珠（透明，按球折射，看见倒过来的天和地，掺两成多白沫）
- `fr.add(pid, M0(N,3,4), M1(N,3,4)=None, color(N,3)|(3,)=白, wear(N,)=0.3, dirt(N,)=0.2, seed(N,)=0)`：M0 快门开、M1 快门关的 3×4 仿射矩阵（行主序，p' = M[:, :3] p + M[:, 3]）。color 是线性反照率颜色，乘在材质上（塑料、草、漫反射直接用它当底色）。
- `fr.mesh(V0,V1,F,mat,color,attr=None,wear=.3,dirt=.2)`：每帧现给的可变形网格，世界坐标。
- 矩阵小工具在 rt：`T(x,y,z)`, `Rx,Ry,Rz(a)`, `S(s)`, `mul(A,B)`，都支持广播成 (N,3,4)。
## 一帧
```python
fr = rt.Frame(t)                       # t 秒，本镜内时间，只用来推水面、尘土、云的流动
fr.cam(pos0, look0, fov_deg(水平), pos1=None, look1=None, focus=米, fstop=, lens_mm=, roll=0)   # 1 是快门关时的位置，做镜头运动模糊；景深圆 = lens_mm/fstop
fr.sun(dir=(x,y,z)指向太阳, color=(3,), size_deg=0.6)
fr.sky(zenith=(3,), horizon=(3,), glow=(3,), glow_pow=8, cloud=0..1, amb=1.0)   # 线性亮度，中灰地面曝光后约 0.18；horizon 同时是雾色基调
fr.fog(density=每米, height=米, color=None(默认取地平线色), glow=0.6)   # 高度雾=空气透视，朝太阳方向自动更亮
fr.dust(grid(ny,nx), ext=(x0,y0,x1,y1), h=尘土高度米, color=(3,), noise=米(团块大小), wind=(x,y), sigma=每米最大密度)  # 只能调一次；grid 0..1 是贴地浓度
fr.clouds(z0,z1,cover,sigma)           # 体积云层，S6b 用
fr.water(foam(ny,nx), ext, amp=波幅米, scale=波长米, flow=(x,y))        # 给材质 7 用
fr.far(米)                              # 体积雾算到多远，默认 3000
```
## 镜头文件
`shots/S1.py` 这样写：`def build(R, f): return fr`，f 是全片帧号（从 timeline.json 的区间里来），快门开 f，快门关 f+0.5。只由 f 决定，随机全用固定种子。可以另写 `def post(f): return dict(exposure=1.0, warp=0..1 热浪强度, warp_y=(上,下) 画面高度比例, sat=1.0, warm=0, contrast=1, fade=0..1黑)`。手持抖动写进相机，用 `rt.shake(f, amp_deg, seed)` 返回 (yaw,pitch) 弧度，低频为主。
预览：`~/.stool-tools/venv/bin/python render_frames.py --帧 90,100 --宽 640 --采样 6 --出 ~/塑料凳大迁徙/试`。
## 公用库
- `kit.py`（模型）：`kit.stool(R, lod)`→(凳面pid, 腿pid列表4个)，lod 0 主角 1 中 2 低；`kit.herd(fr,R,pos(N,3),yaw(N,),t秒,speed(N,),seed(N,),cam_pos,scale=1)` 大群跑步一句话搞定（自动分 LOD、颜色新旧、相位各不同、运动模糊）；`kit.place(fr,R,pose0,pose1,lod,color,wear,dirt,burn=False,small=False)` 放主角凳；`kit.chair(fr,R,状态0,状态1)`；`kit.table(fr,R,状态0,状态1)`；树、石头、土丘。
- `field.py`（草原）：`field.grass(fr,R,cam_pos,look,fov,t,density=1,height=.5,rmax=,mask=fn(x,y)->0..1 高度倍率,color=)`，`field.ground(fr,R,height_fn=None)`。
- `motion.py`（动作）：run/walk/idle/graze/alert/jump/newborn/nudge/swim/startle/back_away/stack_jump/attention/blink。姿势 = dict(pos(N,3), q(N,4 wxyz), legs(N,4,3 pitch,splay,bend))，不带批量时 N=1。
