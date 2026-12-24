"""四足骨架，小马小羊共用。所有父子关系在这里用 numpy 算完，Blender 里每根骨头都是独立的，烘出来不会歪。

坐标：角色站好时脸朝 +X，左边是 +Y，上是 +Z。镜头从 -Y 往里看，所以跑动是画面从左往右。
角度一律弧度。pitch 正数是抬头，yaw 正数是往左（+Y，画面深处）转，roll 正数是往右（-Y，镜头这边）歪。
"""
import bpy, copy
import numpy as np
import lib

LEGS = ('FL', 'FR', 'HL', 'HR')                 # 前左 前右 后左 后右。右侧（-Y）靠镜头

def Rx(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def Ry(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def Rz(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def rpy(pitch=0, yaw=0, roll=0): return Rz(yaw) @ Ry(-pitch) @ Rx(roll)
def mat(R=np.eye(3), t=(0, 0, 0)): M = np.eye(4); M[:3, :3] = R; M[:3, 3] = t; return M
def tr(M, p): return M[:3, :3] @ np.asarray(p, float) + M[:3, 3]

def horse_joints():
    """小马各关节站好时的位置（米）。换造型就改这里的数，动作不用改。"""
    J = dict(root=(0, 0, .60), hip=(-.26, 0, .60), chest=(.24, 0, .60), neck=(.38, 0, .76), head=(.56, 0, 1.02),
             earL=(.44, .13, 1.32), earR=(.44, -.13, 1.32), lock=(.56, 0, 1.36),
             mane=[(.38, 0, 1.24), (.28, 0, 1.06), (.22, 0, .88)],
             tail=[(-.52, 0, .74), (-.64, 0, .70), (-.75, 0, .62), (-.83, 0, .52)], tail_end=(-.88, 0, .40),
             mouth=(.93, 0, .98), bell=(.47, 0, .66))
    for n, x, y, top in (('FL', .27, .15, .50), ('FR', .27, -.15, .50), ('HL', -.30, .15, .50), ('HR', -.30, -.15, .50)):
        b = .015 if n[0] == 'F' else -.02
        J[n] = dict(top=(x, y, top), knee=(x + b, y, .28), ankle=(x, y, .08), foot=(x, y, 0.))
    return J

def lamb_joints():
    """小羊大约是小马的六成高，头更大，腿更短。"""
    J = dict(root=(0, 0, .36), hip=(-.12, 0, .36), chest=(.11, 0, .36), neck=(.18, 0, .45), head=(.25, 0, .55),
             earL=(.22, .15, .68), earR=(.22, -.15, .68), lock=(.24, 0, .80), mane=[],
             tail=[(-.27, 0, .42)], tail_end=(-.35, 0, .42), mouth=(.46, 0, .53), bell=(.30, 0, .38))
    for n, x, y in (('FL', .12, .085), ('FR', .12, -.085), ('HL', -.13, .085), ('HR', -.13, -.085)):
        b = .008 if n[0] == 'F' else -.01
        J[n] = dict(top=(x, y, .28), knee=(x + b, y, .16), ankle=(x, y, .05), foot=(x, y, 0.))
    return J

class Rig:
    def __init__(s, name, J):
        s.name, s.J = name, J; A = lambda k: np.array(J[k], float); s.rest = {}
        for b in ('hip', 'chest', 'neck', 'head', 'earL', 'earR', 'lock'): s.rest[b] = A(b)
        for i, p in enumerate(J['mane']): s.rest[f'mane{i}'] = np.array(p, float)
        for i, p in enumerate(J['tail']): s.rest[f'tail{i}'] = np.array(p, float)
        for n in LEGS:
            s.rest[n + '_up'] = np.array(J[n]['top'], float); s.rest[n + '_lo'] = np.array(J[n]['knee'], float); s.rest[n + '_hoof'] = np.array(J[n]['ankle'], float)
        s.bones = list(s.rest); s.root = A('root')
        s.leg = {n: (np.linalg.norm(np.subtract(J[n]['knee'], J[n]['top'])), np.linalg.norm(np.subtract(J[n]['ankle'], J[n]['knee']))) for n in LEGS}

    def pose(s, **k):
        """站好的姿势，改哪样写哪样。返回普通字典，可以随便改。"""
        p = dict(pos=s.root.copy(), rot=[0., 0., 0.],          # 身体中心在世界里的位置；pitch yaw roll
                 stretch=1., squash=1., breath=1., bend=0.,    # 前后拉长；上下压扁；胸口鼓起；背弓起来(+)或塌下去(-)
                 neck=[0., 0., 0.], head=[0., 0., 0.],         # pitch yaw roll，都相对「身体朝向的水平面」，身体颠头不会跟着乱晃
                 follow=.25,                                   # 脖子跟着身体俯仰的比例
                 foot={n: np.array(s.J[n]['foot'], float) for n in LEGS},   # 蹄底中心在世界里的位置
                 hoof={n: 0. for n in LEGS},                   # 蹄子俯仰，正数是蹄尖翘起，负数是蹄尖点地
                 hyaw={},                                      # 蹄子朝向 {腿名: yaw}，不写就跟身体。着地的蹄子写死，身体扭的时候才不会在地上蹭
                 droop=0.,                                     # 0 到 1，累了尾巴往下耷拉，springs 会用
                 ears=[[0., 0.], [0., 0.]],                    # 左右耳，每只 [前后, 往外张]
                 swing={},                                     # 弹簧算出来的 {骨名: 3x3}，见 springs()
                 face={})                                      # 表情，名字见 FACE
        p.update(copy.deepcopy(k)); return p

    def solve(s, p):
        """姿势 → {骨名: 世界 4x4}，另带 mouth（叼东西的点）、bell（挂铃铛的点）、body。"""
        out = {}; pitch, yaw, roll = p['rot']; B = mat(rpy(pitch, yaw, roll), p['pos'])
        st, sq = p['stretch'], p['squash']; w = 1 / np.sqrt(max(st * sq, .2)); S = np.diag([st, w, sq, 1.])
        def frame(b, extra=0.):
            loc = (s.rest[b] - s.root) * np.array([st, w, sq]); return B @ mat(Ry(-extra), loc)
        out['hip'] = frame('hip', p['bend'] / 2); out['chest'] = frame('chest', -p['bend'] / 2)
        C, H = out['chest'], out['hip']
        inC = lambda q: tr(C, (np.asarray(q, float) - s.rest['chest']) * np.array([st, w, sq]))
        inH = lambda q: tr(H, (np.asarray(q, float) - s.rest['hip']) * np.array([st, w, sq]))
        n = p['neck']; Nk = mat(rpy(n[0] + p['follow'] * pitch, yaw + n[1], n[2] + p['follow'] * roll), inC(s.rest['neck']))
        h = p['head']; Hd = mat(rpy(h[0], yaw + h[1], h[2]), tr(Nk, s.rest['head'] - s.rest['neck']))
        out['neck'], out['head'] = Nk, Hd; inHd = lambda q: tr(Hd, np.asarray(q, float) - s.rest['head']); sw = p['swing']
        for i, e in enumerate(('earL', 'earR')):
            a, b = p['ears'][i]; out[e] = mat(Hd[:3, :3] @ Rx((-1, 1)[i] * b) @ Ry(-a), inHd(s.rest[e]))
        out['lock'] = mat(sw.get('lock', Hd[:3, :3]), inHd(s.rest['lock']))
        for i in range(len(s.J['mane'])):
            b = f'mane{i}'; k = np.clip((s.rest[b][2] - s.rest['neck'][2]) / (s.rest['head'][2] - s.rest['neck'][2]), 0, 1)
            pos = (1 - k) * tr(Nk, s.rest[b] - s.rest['neck']) + k * inHd(s.rest[b]); out[b] = mat(sw.get(b, (Hd if k > .5 else Nk)[:3, :3]), pos)
        M = None
        for i in range(len(s.J['tail'])):
            b = f'tail{i}'; pos = inH(s.rest[b]) if M is None else tr(M, s.rest[b] - s.rest[f'tail{i-1}'])
            M = out[b] = mat(sw.get(b, H[:3, :3]), pos)
        fwd = B[:3, 0]
        for n in LEGS:
            top = (inC if n[0] == 'F' else inH)(s.rest[n + '_up']); hf = p['hoof'][n]
            hy = p.get('hyaw', {}).get(n, yaw); Rh = Rz(hy) @ Ry(-hf); hh = s.J[n]['ankle'][2] - s.J[n]['foot'][2]
            toe = np.array([.055 * np.sign(-hf) if hf else 0, 0, 0]) * (hh / .08)           # 绕蹄尖或蹄跟转，不绕中心，免得插进地里
            ank = np.asarray(p['foot'][n], float) + Rz(hy) @ toe + Rh @ (np.array([0, 0, hh]) - toe)
            a, b = s.leg[n]; v = ank - top; d = np.linalg.norm(v); u = v / max(d, 1e-6); L = a + b; k = 1.
            soft = L * .97
            if d > soft: k = 1 + (d - soft) / L; de = soft                                    # 够不着就把腿拉长一点，不会突然弹直
            else: de = d
            de = max(de, abs(a - b) + 1e-3); ca = np.clip((a * a + de * de - b * b) / (2 * a * de), -1, 1)
            bd = 1. if n[0] == 'F' else -1.                                                  # 前膝往前拱，后腿飞节往后拱
            t = fwd - u * (fwd @ u); t = t / max(np.linalg.norm(t), 1e-6)
            knee = top + (u * ca + t * bd * np.sqrt(1 - ca * ca)) * a * (d / de)
            side = np.cross(t, u); r0u, r0l = s.rest[n + '_lo'] - s.rest[n + '_up'], s.rest[n + '_hoof'] - s.rest[n + '_lo']
            def aim(rest, now):
                f = lambda z, y: (lambda z, x: np.stack([x, np.cross(z, x), z], -1))(z / np.linalg.norm(z), (lambda x: x / np.linalg.norm(x))(np.cross(y, z)))
                return f(now, side) @ f(rest, np.array([0, -1., 0]) if np.cross([1, 0, 0], rest)[1] < 0 else np.array([0, 1., 0])).T
            z = lambda now, rest: np.diag([1, 1, np.linalg.norm(now) / np.linalg.norm(rest)])
            out[n + '_up'] = mat(aim(r0u, knee - top) @ z(knee - top, r0u), top)
            out[n + '_lo'] = mat(aim(r0l, ank - knee) @ z(ank - knee, r0l), knee); out[n + '_hoof'] = mat(Rh, ank)
        c = np.diag([p['breath']] * 3 + [1.]); out['hip'] = out['hip'] @ S; out['chest'] = out['chest'] @ S @ c
        out['mouth'] = mat(Hd[:3, :3], inHd(s.J['mouth'])); out['bell'] = mat(C[:3, :3], inC(s.J['bell'])); out['body'] = B
        return out

    # ---------- 会甩的部分 ----------
    def springs(s, poses, fps=24, stiff=140., damp=9., grav=3., wind=None, sub=8, warm=24):
        """鬃毛、刘海、尾巴用小球弹簧从头算到尾，结果写回 pose['swing']。同样的输入每次都一样。
        wind(i)->3 向量，加在小球上的风。stiff 越小甩得越开，damp 越小晃得越久。"""
        if not poses: return poses
        chains = [[b] for b in s.bones if b.startswith('mane') or b == 'lock'] + [[b for b in s.bones if b.startswith('tail')]]
        tip = {}
        for c in chains:
            for i, b in enumerate(c):
                if b.startswith('tail'): tip[b] = (s.rest[c[i + 1]] if i + 1 < len(c) else np.array(s.J['tail_end'], float)) - s.rest[b]
                elif b == 'lock': tip[b] = np.array([.10, 0, -.10])
                else: tip[b] = np.array([-.14, 0, -.10])
        for p in poses: p['swing'] = {}
        base = [s.solve(p) for p in poses]; X, V = {}, {}; dt = 1 / fps / sub
        for i in range(-warm, len(poses)):
            j = max(i, 0); nxt = base[min(j + 1, len(poses) - 1)] if i >= 0 else base[0]; gv = grav * (1 + 11 * poses[j].get('droop', 0.)); w = np.zeros(3) if wind is None else np.asarray(wind(j), float)
            sw = {}
            for c in chains:
                if not c: continue
                par = 'hip' if c[0].startswith('tail') else ('head' if c[0] == 'lock' or s.rest[c[0]][2] > (s.rest['neck'][2] + s.rest['head'][2]) / 2 else 'neck')
                for u in range(sub):
                    t = (u + 1) / sub; lerp = lambda A, B: A + (B - A) * t
                    piv = lerp(base[j][c[0]][:3, 3], nxt[c[0]][:3, 3]); q = lerp(base[j][par][:3, :3], nxt[par][:3, :3]); q = q / np.linalg.norm(q, axis=0)
                    for b in c:
                        ln = np.linalg.norm(tip[b]); goal = piv + q @ tip[b]
                        if b not in X: X[b], V[b] = goal.copy(), np.zeros(3)
                        V[b] += dt * (stiff * (goal - X[b]) - damp * V[b] + np.array([0, 0, -gv]) + w); X[b] = X[b] + dt * V[b]
                        d = X[b] - piv; X[b] = piv + d / max(np.linalg.norm(d), 1e-6) * ln
                        R = turn(q @ tip[b], X[b] - piv) @ q; sw[b] = R; piv = X[b]; q = R
            if i >= 0: poses[i]['swing'] = sw
        return poses

    # ---------- 进 Blender ----------
    def build(s):
        a = bpy.data.armatures.new(s.name + '骨'); o = bpy.data.objects.new(s.name + '骨架', a); bpy.context.scene.collection.objects.link(o)
        bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT')
        for b in s.bones:
            e = a.edit_bones.new(b); e.head = s.rest[b]; e.tail = s.rest[b] + np.array([0, .05, 0]); e.roll = 0
        bpy.ops.object.mode_set(mode='OBJECT'); o.hide_render = True
        for b in s.bones: o.pose.bones[b].rotation_mode = 'QUATERNION'
        s.arm = o; return o

    def bake(s, frames, poses):
        """整段动作烘进骨架。返回每帧的 solve 结果，灯笼、铃铛、落脚点都能从里面取。"""
        res = [s.solve(p) for p in poses]
        for b in s.bones:
            l, q, k = lib.decompose(np.array([r[b] for r in res])); l = l - s.rest[b]; P = f'pose.bones["{b}"].'
            for i in range(3): lib.fcurve(s.arm, P + 'location', i, frames, l[:, i])
            for i in range(4): lib.fcurve(s.arm, P + 'rotation_quaternion', i, frames, q[:, i])
            for i in range(3): lib.fcurve(s.arm, P + 'scale', i, frames, k[:, i])
        return res

def turn(a, b):
    """把方向 a 转到 b 的最小旋转。"""
    a = a / max(np.linalg.norm(a), 1e-9); b = b / max(np.linalg.norm(b), 1e-9); v = np.cross(a, b); c = a @ b
    if c < -.9999: return Rz(np.pi)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)

def pendulum(pivots, length, fps=24, damp=1.6, drag=.0, wind=None, sub=16, warm=48, g=9.8):
    """灯笼挂在嘴上怎么晃。pivots (n,3) 是挂点，返回 (n,3,3) 灯笼的旋转。"""
    P = np.asarray(pivots, float); x = P[0] + [0, 0, -length]; v = np.zeros(3); dt = 1 / fps / sub; out = []
    for i in range(-warm, len(P)):
        j = max(i, 0); a, b = P[j], P[min(j + 1, len(P) - 1)] if i >= 0 else P[0]; w = np.zeros(3) if wind is None else np.asarray(wind(j), float)
        if i >= 0: out.append(turn(np.array([0, 0, -1.]), x - a))
        for u in range(sub):
            piv = a + (b - a) * (u + 1) / sub; v += dt * (np.array([0, 0, -g]) - damp * v + w); y = x + dt * v
            d = y - piv; y = piv + d / np.linalg.norm(d) * length; v = (y - x) / dt; x = y
    return np.array(out)

# 表情的名字，造型里的形态键照这个起名，动作里往 pose['face'] 填 0 到 1
FACE = dict(blinkL='左眼闭上', blinkR='右眼闭上', happy='眼睛笑弯', worry='眉毛或眼皮成八字，害怕', brave='眉毛压低，下决心',
            smile='嘴角上扬', open='嘴张开喘气', puff='腮帮鼓起来憋气', gazex='眼珠往前(+)往后(-)看', gazez='眼珠往上(+)往下(-)看')
