import os, pickle
from array import array
from itertools import permutations

# Face/piece indices
U, R, F, D, L, B = 0, 1, 2, 3, 4, 5
URF,UFL,ULB,UBR,DFR,DLF,DBL,DRB = range(8)
UR,UF,UL,UB,DR,DF,DL,DB,FR,FL,BL,BR = range(12)
FACE_IDX = {'U':0,'R':1,'F':2,'D':3,'L':4,'B':5}

# Facelet positions for each corner (U/D face first, then the other two)
CF = [
    (8, 9,20),(6,18,38),(0,36,47),(2,45,11),
    (29,26,15),(27,44,24),(33,53,42),(35,17,51),
]
# Facelet positions for each edge
EF = [
    (5,10),(7,19),(3,37),(1,46),
    (32,16),(28,25),(30,43),(34,52),
    (23,12),(21,41),(50,39),(14,48),
]
# Solved colors for corners (matches CF ordering)
CC = [
    (U,R,F),(U,F,L),(U,L,B),(U,B,R),
    (D,F,R),(D,L,F),(D,B,L),(D,R,B),
]
# Solved colors for edges
EC = [
    (U,R),(U,F),(U,L),(U,B),
    (D,R),(D,F),(D,L),(D,B),
    (F,R),(F,L),(B,L),(R,B),
]

# Move definitions on CubieCube
# Each move: (corner_cycle, co_delta, edge_cycle, eo_delta)
_MOVES_RAW = [
    # U
    ("UBR,URF,UFL,ULB", [0,0,0,0], "UB,UR,UF,UL", [0,0,0,0]),
    # R
    ("URF,DFR,DRB,UBR", [2,1,2,1], "UR,FR,DR,BR", [0,0,0,0]),
    # F
    ("UFL,URF,DFR,DLF", [1,2,1,2], "UF,FR,DF,FL", [1,1,1,1]),
    # D
    ("DFR,DLF,DBL,DRB", [0,0,0,0], "DF,DL,DB,DR", [0,0,0,0]),
    # L
    ("ULB,UFL,DLF,DBL", [1,2,1,2], "UL,FL,DL,BL", [0,0,0,0]),
    # B
    ("UBR,ULB,DBL,DRB", [2,1,2,1], "UB,BL,DB,BR", [1,1,1,1]),
]
_CNAME = {'URF':URF,'UFL':UFL,'ULB':ULB,'UBR':UBR,'DFR':DFR,'DLF':DLF,'DBL':DBL,'DRB':DRB}
_ENAME = {'UR':UR,'UF':UF,'UL':UL,'UB':UB,'DR':DR,'DF':DF,'DL':DL,'DB':DB,'FR':FR,'FL':FL,'BL':BL,'BR':BR}

MOVE_NAMES = []
for face in ('U','R','F','D','L','B'):
    for suffix in ('','2',"'"):
        MOVE_NAMES.append(face+suffix)

# CubieCube
class CubieCube:
    __slots__ = ('cp','co','ep','eo')

    def __init__(self):
        self.cp = list(range(8))
        self.co = [0]*8
        self.ep = list(range(12))
        self.eo = [0]*12

    def copy(self):
        c = CubieCube()
        c.cp = self.cp[:]
        c.co = self.co[:]
        c.ep = self.ep[:]
        c.eo = self.eo[:]
        return c

    def multiply(self, other):
        cp, co, ep, eo = [0]*8,[0]*8,[0]*12,[0]*12
        for i in range(8):
            cp[i] = self.cp[other.cp[i]]
            co[i] = (self.co[other.cp[i]] + other.co[i]) % 3
        for i in range(12):
            ep[i] = self.ep[other.ep[i]]
            eo[i] = (self.eo[other.ep[i]] + other.eo[i]) % 2
        self.cp, self.co, self.ep, self.eo = cp, co, ep, eo

    @staticmethod
    def from_face_string(s):
        fc = [FACE_IDX[c] for c in s]
        cc = CubieCube()

        for i in range(8):
            f0, f1, f2 = CF[i]
            c = (fc[f0], fc[f1], fc[f2])
            # identify piece
            piece = -1
            for j in range(8):
                if set(c) == set(CC[j]):
                    piece = j
                    break
            if piece < 0:
                raise ValueError(f"Invalid corner at slot {i}")
            cc.cp[i] = piece
            # orientation: which rotation puts the U/D sticker at f0
            ud = CC[piece][0]  # the U or D color of this piece
            if c[0] == ud: cc.co[i] = 0
            elif c[1] == ud: cc.co[i] = 1
            else: cc.co[i] = 2

        for i in range(12):
            f0, f1 = EF[i]
            face0 = f0 // 9
            c = (fc[f0], fc[f1])
            # identify piece
            piece = -1
            for j in range(12):
                if set(c) == set(EC[j]):
                    piece = j
                    break
            if piece < 0:
                raise ValueError(f"Invalid edge at slot {i}")
            cc.ep[i] = piece
            # orientation
            face1 = f1 // 9
            c0, c1 = c
            if face0 in (U, D):
                ori = 0 if c0 in (U, D) else 1
            elif face0 in (F, B):
                ori = 0 if c0 in (F, B) else 1
            else:  # face0 is R or L
                if face1 in (U, D):
                    ori = 0 if c1 in (U, D) else 1
                else:
                    ori = 0 if c1 in (F, B) else 1
            cc.eo[i] = ori

        return cc

    # Coordinates
    def get_twist(self):
        v = 0
        for i in range(7):
            v = 3*v + self.co[i]
        return v

    def set_twist(self, v):
        s = 0
        for i in range(6, -1, -1):
            self.co[i] = v % 3
            s += self.co[i]
            v //= 3
        self.co[7] = (3 - s % 3) % 3

    def get_flip(self):
        v = 0
        for i in range(11):
            v = 2*v + self.eo[i]
        return v

    def set_flip(self, v):
        s = 0
        for i in range(10, -1, -1):
            self.eo[i] = v % 2
            s += self.eo[i]
            v //= 2
        self.eo[11] = s % 2

    def get_slice(self):
        s, n = 0, 0
        for i in range(11, -1, -1):
            if 8 <= self.ep[i] <= 11:
                s += _comb(11-i, n+1)
                n += 1
        return s

    def set_slice(self, idx):
        sliceEdges = [FR, FL, BL, BR]
        otherEdges = [UR, UF, UL, UB, DR, DF, DL, DB]
        ep = [None] * 12
        # place the 4 slice edges in the correct combination of 4 slots
        a = idx
        x = 3
        for j in range(11, -1, -1):
            if _comb(j, x + 1) <= a:
                a -= _comb(j, x + 1)
            else:
                ep[j] = sliceEdges[x]
                x -= 1
                if x < 0:
                    break
        # fill remaining slots with the 8 non-slice edges
        oi = 0
        for j in range(12):
            if ep[j] is None:
                ep[j] = otherEdges[oi]
                oi += 1
        self.ep = ep

    def get_corners(self):
        return _perm_to_idx(self.cp)

    def set_corners(self, idx):
        self.cp = _idx_to_perm(idx, 8)

    def get_edges8(self):
        ep8 = self.ep[:8]
        return _perm_to_idx(ep8)

    def set_edges8(self, idx):
        self.ep[:8] = _idx_to_perm(idx, 8)

    def get_slice2(self):
        ep4 = [self.ep[i]-8 for i in range(8,12)]
        return _perm_to_idx(ep4, 4)

    def set_slice2(self, idx):
        perm = _idx_to_perm(idx, 4)
        for i in range(4):
            self.ep[8+i] = perm[i]+8

    def is_solved(self):
        return (self.cp == list(range(8)) and all(x==0 for x in self.co)
                and self.ep == list(range(12)) and all(x==0 for x in self.eo))

    def to_face_string(self):
        NAMES = 'URFDLB'
        fc = [None] * 54
        # Centers are fixed
        for f in range(6):
            fc[f * 9 + 4] = NAMES[f]
        for i in range(8):
            piece, ori = self.cp[i], self.co[i]
            for k in range(3):
                fc[CF[i][(ori + k) % 3]] = NAMES[CC[piece][k]]
        for i in range(12):
            piece, ori = self.ep[i], self.eo[i]
            for k in range(2):
                fc[EF[i][(ori + k) % 2]] = NAMES[EC[piece][k]]
        return ''.join(fc)

def _comb(n, k):
    if k < 0 or k > n: return 0
    if k == 0 or k == n: return 1
    k = min(k, n-k)
    r = 1
    for i in range(k):
        r = r * (n-i) // (i+1)
    return r

def _perm_to_idx(perm, n=None):
    if n is None: n = len(perm)
    idx, k = 0, 1
    for i in range(n-2, -1, -1):
        s = sum(1 for j in range(i+1, n) if perm[j] < perm[i])
        idx += s * k
        k *= (n-i)
    return idx

def _idx_to_perm(idx, n):
    perm = list(range(n))
    result = [0]*n
    for i in range(n-1, -1, -1):
        result[i] = perm[idx % (i+1)]
        perm.pop(idx % (i+1))
        idx //= (i+1)
    return result

# Build basic move cubes
def _build_basic_moves():
    moves = []
    for cc_cyc, co_d, ec_cyc, eo_d in _MOVES_RAW:
        mc = CubieCube()
        corners = [_CNAME[x] for x in cc_cyc.split(',')]
        edges   = [_ENAME[x] for x in ec_cyc.split(',')]
        for i, c in enumerate(corners):
            mc.cp[c] = corners[(i+1)%4]
            mc.co[c] = co_d[(i+1)%4]
        for i, e in enumerate(edges):
            mc.ep[e] = edges[(i+1)%4]
            mc.eo[e] = eo_d[(i+1)%4]
        moves.append(mc)
    return moves

_BASE = _build_basic_moves()  # 6 quarter-turns

def _all_move_cubes():
    all_m = []
    for mc in _BASE:
        m1 = mc.copy()
        m2 = mc.copy(); m2.multiply(mc)
        m3 = m2.copy(); m3.multiply(mc)
        all_m.extend([m1, m2, m3])
    return all_m

MOVES = _all_move_cubes()

# Table generation
_CACHE = os.path.join(os.path.dirname(__file__), 'solver_tables.pkl')

def _make_move_table(get_coord, set_coord, n, moves):
    table = [None]*n
    for i in range(n):
        row = []
        cc = CubieCube()
        set_coord(cc, i)
        for m in moves:
            tmp = cc.copy()
            tmp.multiply(m)
            row.append(get_coord(tmp))
        table[i] = row
    return table

def _make_prun_table(move_table1, n1, move_table2, n2, sym_move=None):
    size = n1 * n2
    prun = bytearray([255]*size)
    prun[0] = 0
    frontier = [0]
    depth = 0
    while frontier:
        next_f = []
        for idx in frontier:
            i1, i2 = divmod(idx, n2)
            for m in range(18):
                ni1 = move_table1[i1][m]
                ni2 = move_table2[i2][m] if move_table2 else m
                nidx = ni1*n2 + ni2
                if prun[nidx] == 255:
                    prun[nidx] = depth+1
                    next_f.append(nidx)
        frontier = next_f
        depth += 1
        if depth > 20: break
    return prun

def _identity_table(n, moves):
    return [[i]*18 for i in range(n)]

def load_tables():
    if os.path.exists(_CACHE):
        with open(_CACHE,'rb') as f:
            return pickle.load(f)
    print("[solver] Computing tables (one-time, ~30s)…", flush=True)
    t = {}
    t['twist']    = _make_move_table(CubieCube.get_twist, CubieCube.set_twist, 2187, MOVES)
    t['flip']     = _make_move_table(CubieCube.get_flip, CubieCube.set_flip, 2048, MOVES)
    t['slice']    = _make_move_table(CubieCube.get_slice, CubieCube.set_slice, 495, MOVES)
    t['corners']  = _make_move_table(CubieCube.get_corners, CubieCube.set_corners, 40320, MOVES)
    t['edges8']   = _make_move_table(CubieCube.get_edges8, CubieCube.set_edges8, 40320, MOVES)
    t['slice2']   = _make_move_table(CubieCube.get_slice2, CubieCube.set_slice2, 24, MOVES)

    print("[solver] Computing pruning tables…", flush=True)
    t['p1_tf'] = _make_prun_table(t['twist'], 2187, t['flip'], 2048)
    t['p1_sf'] = _make_prun_table(t['slice'], 495, t['flip'], 2048)
    t['p2_cs'] = _make_prun_table(t['corners'], 40320, t['slice2'], 24)
    t['p2_es'] = _make_prun_table(t['edges8'], 40320, t['slice2'], 24)

    with open(_CACHE,'wb') as f:
        pickle.dump(t, f)
    print("[solver] Tables ready.", flush=True)
    return t

# Lazy-loaded tables
_T = None
def _tables():
    global _T
    if _T is None: _T = load_tables()
    return _T

# Phase-1 allowed moves: all 18
_P1_MOVES = list(range(18))
# Phase-2 allowed moves: U, U2, U', D, D2, D', R2, L2, F2, B2
# indices: U=0,1,2  R=3,4,5  F=6,7,8  D=9,10,11  L=12,13,14  B=15,16,17
# R2=4, L2=13, F2=7, B2=16
_P2_MOVES = [0,1,2, 4, 7, 9,10,11, 13, 16]

def _p1_heuristic(twist, flip, sl, T):
    h = T['p1_tf'][twist*2048+flip]
    h2 = T['p1_sf'][sl*2048+flip]
    return max(h, h2)

def _p2_heuristic(corners, edges8, sl2, T):
    h = T['p2_cs'][corners*24+sl2]
    h2 = T['p2_es'][edges8*24+sl2]
    return max(h, h2)

def _phase1(twist, flip, sl, depth, bound, path, last_move, T):
    h = _p1_heuristic(twist, flip, sl, T)
    if h == 0:
        return True
    if h > depth:
        return False
    for m in _P1_MOVES:
        # prune consecutive same-face moves
        face = m // 3
        if last_move >= 0:
            lf = last_move // 3
            if lf == face: continue
            if lf // 2 == face // 2 and lf > face: continue  # opposite face order
        nt = T['twist'][twist][m]
        nf = T['flip'][flip][m]
        ns = T['slice'][sl][m]
        path.append(m)
        if _phase1(nt, nf, ns, depth-1, bound, path, m, T):
            return True
        path.pop()
    return False

def _phase2(corners, edges8, sl2, depth, bound, path, last_move, T):
    h = _p2_heuristic(corners, edges8, sl2, T)
    if h == 0:
        return True
    if h > depth:
        return False
    for m in _P2_MOVES:
        face = m // 3
        if last_move >= 0:
            lf = last_move // 3
            if lf == face: continue
            if lf // 2 == face // 2 and lf > face: continue
        nc = T['corners'][corners][m]
        ne = T['edges8'][edges8][m]
        ns2 = T['slice2'][sl2][m]
        path.append(m)
        if _phase2(nc, ne, ns2, depth-1, bound, path, m, T):
            return True
        path.pop()
    return False

def solve(face_string: str) -> str:
    T = _tables()
    cc = CubieCube.from_face_string(face_string)

    twist = cc.get_twist()
    flip  = cc.get_flip()
    sl    = cc.get_slice()
    corners = cc.get_corners()
    edges8  = cc.get_edges8()
    sl2     = cc.get_slice2()

    if cc.is_solved():
        return ""

    best = None

    for max1 in range(13):
        p1_path = []
        if _phase1(twist, flip, sl, max1, max1, p1_path, -1, T):
            # Apply phase-1 moves to get phase-2 state
            cc2 = cc.copy()
            for m in p1_path:
                cc2.multiply(MOVES[m])

            c2 = cc2.get_corners()
            e2 = cc2.get_edges8()
            s2 = cc2.get_slice2()

            for max2 in range(19 - max1):
                p2_path = []
                if _phase2(c2, e2, s2, max2, max2, p2_path, p1_path[-1] if p1_path else -1, T):
                    full = p1_path + p2_path
                    if best is None or len(full) < len(best):
                        best = full
                    break  # no need to try longer phase 2

            if best is not None:
                break

    if best is None:
        raise ValueError("No solution found (cube may be invalid)")

    return ' '.join(MOVE_NAMES[m] for m in best).strip()
