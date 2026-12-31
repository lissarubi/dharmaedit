import re
import cv2
import numpy as np
from rapidocr import ModelType, RapidOCR

leitor = RapidOCR(params={"Det.model_type": ModelType.SMALL, "Rec.model_type": ModelType.MEDIUM, "Global.log_level": "error"})


def ler(img):
    if img.size == 0:
        return [], 0
    img = cv2.copyMakeBorder(img, 6, 6, 6, 6, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    if img.shape[0] >= 1.5 * img.shape[1]:
        img = np.rot90(img).copy()
    r = leitor(img, use_det=False, use_cls=False, use_rec=True)
    if not r.txts:
        return "", 0
    return re.sub(r"\s", "", r.txts[0]), float(r.scores[0])


def intervalos(v):
    r = []
    i = None
    for k, x in enumerate(list(v) + [False]):
        if x and i is None:
            i = k
        if not x and i is not None:
            r.append([i, k])
            i = None
    return r


def limites(b, x0, x1, y0, y1):
    n, l, st, c = cv2.connectedComponentsWithStats(b[y0:y1, x0:x1], connectivity=8)
    g = [s for s in st[1:] if s[3] >= 24 or s[2] >= 24]
    if not g:
        return x0, x1
    a = sorted(s[0] for s in g)
    d = sorted(s[0] + s[2] for s in g)
    return x0 + a[int(len(a) * 0.04)], x0 + d[min(len(d) - 1, int(len(d) * 0.96))]


def duplas(b, g0, g1, y0, y1):
    m = (g0 + g1) // 2
    f = b[y0:y1, m - 10 : m + 11]
    ok = np.zeros(y1 - y0, bool)
    for d in range(-9, 10):
        vazio = f[:, 10 + d - 1 : 10 + d + 2].sum(1) == 0
        for i, j in intervalos(vazio):
            if j - i >= 88:
                e = b[y0 + i : y0 + j, g0 : m + d - 1].any(1).mean()
                r = b[y0 + i : y0 + j, m + d + 2 : g1].any(1).mean()
                if e > 0.45 and r > 0.45:
                    ok[i:j] = True
    r = []
    for i, j in intervalos(ok):
        if r and i - r[-1][1] < 60:
            r[-1][1] = j
        else:
            r.append([i, j])
    return [(y0 + i, y0 + j, m) for i, j in r if j - i >= 88]


def marcas(b, direita, y0, y1, folga):
    a = max(0, direita - folga)
    z = min(b.shape[1], direita + 30)
    n, l, st, c = cv2.connectedComponentsWithStats(b[y0:y1, a:z], connectivity=8)
    r = []
    for k in range(1, n):
        x, y, w, h, ar = st[k]
        if not (9 <= w <= 24 and 9 <= h <= 26 and ar >= 35) or x == 0 or x + w >= z - a:
            continue
        if x + w / 2 + a < direita - folga / 2:
            continue
        cx, cy = x + w // 2, y + h // 2
        p = l[y : y + h, x : x + w] == k
        mi = b[y0 + cy - 2 : y0 + cy + 3, a + cx - 2 : a + cx + 3].mean()
        bola = mi < 0.35 and ar / (w * h) < 0.62
        if not bola and np.corrcoef(np.argwhere(p).T)[0, 1] < 0.5:
            continue
        r.append((y0 + y + h / 2, "。" if bola else "、"))
    return r


def pontas(b, g0, g1, ya, yb, ds):
    r = []
    m = (g0 + g1) // 2
    for ini in (True, False):
        for alt in ((72, 104), (30, 50)):
            f = b[ya:yb, g0:g1]
            v = intervalos(f.any(1))
            if not v:
                continue
            achou = False
            for d in range(-9, 10):
                u = b[ya:yb, m + d - 1 : m + d + 2].sum(1) == 0
                w = intervalos(u)
                w = [q for q in w if (q[0] <= v[0][0] + 3 if ini else q[1] >= v[-1][1] - 3)]
                if not w:
                    continue
                q = w[0] if ini else w[-1]
                a, z = (v[0][0], q[1]) if ini else (q[0], v[-1][1])
                tt = np.flatnonzero(f[a:z].any(1))
                if not len(tt):
                    continue
                a2, z2 = a + tt[0], a + tt[-1] + 1
                if alt[0] <= z2 - a2 <= alt[1] and f[a2:z2, : m + d - 1 - g0].any(1).mean() > 0.55 and f[a2:z2, m + d + 2 - g0 :].any(1).mean() > 0.55:
                    if ini:
                        z3 = min([k[0] for k in v if k[0] >= z2] or [z2])
                        r.append((ya + a2, ya + (z2 + z3) // 2, m + d))
                    else:
                        r.append((ya + a2 - 2, ya + z2, m + d))
                    achou = True
                    break
            if achou:
                break
    return [q for q in r if all(q[1] <= a or q[0] >= z for a, z, _ in ds)]


def pontuar(txt, y0, y1, ms, nota=False):
    if not txt:
        return txt
    p = (y1 - y0) / len(txt)
    q = nota if nota is not True else 65.3
    if nota and abs(q * len(txt) - (y1 - y0)) < 60:
        p = q
    r = list(txt)
    add = {}
    for y, s in ms:
        i = int(round((y - y0) / p - 0.93))
        add[min(max(i, 0), len(r) - 1)] = s
    return "".join(c + add.get(i, "") for i, c in enumerate(r))


def pontuar_letras(txt, letras, ms):
    r = list(txt)
    add = {}
    if len(letras) != len(r) or not r:
        return None
    cs = []
    for a, _, q in letras:
        cs.append(sum(p[1] for p in q) / 4)
    d = np.median(np.diff(cs)) if len(cs) > 1 else 66
    for y, m in ms:
        k = min(range(len(cs)), key=lambda i: abs(cs[i] + 0.46 * d - y))
        add[k] = m
    return "".join(c + add.get(i, "") for i, c in enumerate(r))


def marcas_nota(b, g0, g1, m, a, z, lado):
    n, l, st, c = cv2.connectedComponentsWithStats(b[a:z, max(0, g0 - 6) : g1 + 26], connectivity=8)
    o = max(0, g0 - 6)
    r = []
    for k in range(1, n):
        x, y, w, h, ar = st[k]
        c = o + x + w / 2
        if not (12 <= w <= 22 and 10 <= h <= 20 and ar >= 65):
            continue
        if lado == "d" and c < m + 12 or lado == "e" and not m - 26 <= c <= m + 9:
            continue
        p = np.argwhere(l[y : y + h, x : x + w] == k)
        if np.corrcoef(p.T)[0, 1] < 0.68 or w < 14:
            continue
        r.append((a + y + h / 2, "、"))
    return r


def estender(b, g0, g1, ya, yb, ds):
    r = []
    for a, z, m in ds:
        for fim in (True, False):
            i, j = (z, min(yb, z + 66)) if fim else (max(ya, a - 66), a)
            if fim and yb - z > 80 or not fim and a - ya > 80:
                continue
            if j - i < 20:
                if fim:
                    z = yb
                else:
                    a = ya
                continue
            f = b[i:j, max(0, g0 - 3) : g1 + 3]
            v = np.flatnonzero(f.any(0))
            if not len(v) or v[-1] - v[0] < 72:
                continue
            if min(f[:, k : k + 2].sum() for k in range(m - g0 - 11, m - g0 + 17)) <= 5:
                if fim:
                    z = yb
                else:
                    a = ya
        r.append((a, z, m))
    return r


def tinta(b, x0, x1, y0, y1):
    v = np.flatnonzero(b[y0:y1, x0:x1].any(1))
    return (y0 + v[0], y0 + v[-1] + 1) if len(v) else (y0, y1)


def otimizar(cor, b, g0, g1, ya, yb, ds):
    H = b.shape[0]
    t0, t1 = tinta(b, g0, g1, ya, yb)
    L = round((t1 - t0 + 6) / 66)
    p = (t1 - t0 + 6) / L
    cache = {}
    if L < 2:
        return None

    def y(k):
        return int(round(t0 - 3 + p * k))

    def corte(k, u, w):
        c = y(k)
        if k == 0 or k == L:
            return max(0, min(H, c + (4 if k else 0)))
        return min(range(max(0, c - 15), min(H, c + 16)), key=lambda q: (int(b[q : q + 2, u:w].sum()), abs(q - c)))

    ini = []
    for a, z, m in ds:
        i = max(0, min(L, round((a - t0) / p)))
        j = max(0, min(L, round((z - t0) / p)))
        if j > i:
            ini.append([i, j, m])
    if not ini:
        return None

    def nota(txt, cf, u, w, i, j):
        q0, q1 = tinta(b, u, w, y(i), y(j))
        r = max(1, round((q1 - q0 + 4) / p))
        return cf * cf * max(0, 1 - abs(len(txt) - r) / r), r

    def med(tipo, i, j, m):
        k = (tipo, i, j, m)
        if k in cache:
            return cache[k]
        if tipo == "n":
            a, z = corte(i, g0, g1), corte(j, g0, g1)
            h0, h1 = limites(b, g0, g1 + 1, a, z)
            q0, q1 = tinta(b, h0, h1 + 1, a, z)
            t, c = ler(cor[max(0, q0 - 3) : q1 + 3, max(0, h0 - 4) : h1 + 4])
            e, r = nota(t, c, h0, h1 + 1, i, j)
            v = (e * (j - i), [(q0, q1, t, c, h1)])
        else:
            tot = 0
            l = []
            for u, w in ((m, g1 + 3), (max(0, g0 - 3), m)):
                a, z = corte(i, u, w), corte(j, u, w)
                q0, q1 = tinta(b, u, w, a, z)
                t, c = ler(cor[max(0, q0 - 3) : q1 + 3, u:w])
                e, r = nota(t, c, u, w, i, j)
                tot += e * (j - i) / 2
                l.append((q0, q1, t, c, 0))
            if not l[0][2]:
                tot = 0
            v = (tot, l)
        cache[k] = v
        return v

    def segs(ns):
        r = []
        k = 0
        for i, j, m in ns:
            if i > k:
                r.append(("n", k, i, 0))
            r.append(("x", i, j, m))
            k = j
        if k < L:
            r.append(("n", k, L, 0))
        return r

    def total(ns):
        return sum(med(*x)[0] for x in segs(ns))

    def ok(ns):
        k = 0
        for i, j, m in ns:
            if i < k or j <= i or j > L:
                return False
            k = j
        return True

    at = ini
    if not ok(at):
        return None
    best = total(at)
    for _ in range(3):
        antes = best
        for q in range(len(at)):
            for lado in (0, 1):
                base = [list(x) for x in at]
                for d in (-2, -1, 1, 2):
                    nv = [list(x) for x in base]
                    nv[q][lado] += d
                    if nv[q][lado] < 0 or not ok(nv):
                        continue
                    v = total(nv)
                    if v > best + 0.05:
                        best = v
                        at = nv
        q = 0
        while q < len(at):
            nv = [x for k, x in enumerate(at) if k != q]
            v = total(nv)
            if v > best + 0.05:
                best = v
                at = nv
            else:
                q += 1
        if best <= antes + 0.05:
            break
    r = []
    for tp, i, j, m in segs(at):
        l = med(tp, i, j, m)[1]
        for w, (q0, q1, t, c, h1) in enumerate(l):
            if not t:
                continue
            ms = marcas(b, h1, q0, min(H, q1 + 25), 4) if tp == "n" else marcas_nota(b, g0, g1, m, q0, min(H, q1 + 12), "de"[w])
            r.append(dict(tipo="n" if tp == "n" else "de"[w], t=pontuar(t, q0, q1, ms, p), c=c))
        if tp != "n" and r and r[-1]["tipo"] == "d":
            r.append(dict(tipo="e", t="", c=1.0))
    return r


def pagina(cor, cx, rosto, eh_borda):
    cz = cv2.cvtColor(cor, cv2.COLOR_BGR2GRAY)
    b = (cz < 150).astype("uint8")
    H, W = b.shape
    its = []
    for x in cx:
        q = np.array(x["caixa"])
        its.append(
            dict(
                x0=int(q[:, 0].min()),
                x1=int(q[:, 0].max()),
                y0=int(q[:, 1].min()),
                y1=int(q[:, 1].max()),
                t=re.sub(r"\s", "", x["texto"]),
                c=x["conf"],
                l=[k for k in x["letras"] if k[0].strip()],
            )
        )
    borda = [x for x in its if not rosto and eh_borda(x, W)]
    corpo = [x for x in its if x not in borda]
    cols = []
    for x in sorted(corpo, key=lambda x: -(x["x1"] - x["x0"])):
        for c in cols:
            s = min(c["x1"], x["x1"]) - max(c["x0"], x["x0"])
            if s > 0.5 * (x["x1"] - x["x0"]):
                c["i"].append(x)
                break
        else:
            cols.append(dict(x0=x["x0"], x1=x["x1"], i=[x]))
    cols.sort(key=lambda c: -(c["x0"] + c["x1"]))
    sai = []
    pre = []
    bons = [(c["x0"] + c["x1"]) / 2 for c in cols if len(c["i"]) == 1 and 80 < c["x1"] - c["x0"] <= 125 and c["i"][0]["c"] > 0.93 and len(c["i"][0]["t"]) > 20]
    dif = [a - z for a, z in zip(bons, bons[1:]) if 95 < a - z < 125]
    passo = np.median(dif) if dif else 110
    for c in cols:
        ya = max(0, min(x["y0"] for x in c["i"]) - 4)
        yb = min(H, max(x["y1"] for x in c["i"]) + 4)
        x0 = max(0, c["x0"] - 4)
        x1 = min(W, c["x1"] + 4)
        maior = max(c["i"], key=lambda x: len(x["t"]))
        ritmo = (maior["y1"] - maior["y0"]) / max(1, len(maior["t"]))
        ys = sorted(c["i"], key=lambda x: x["y0"])
        sobre = any(p["y1"] - q["y0"] > 30 for p, q in zip(ys, ys[1:]))
        estranho = not rosto and (
            sobre or min(x["c"] for x in c["i"]) < 0.93 or (len(maior["t"]) > 20 and not 61 < ritmo < 72) or any(x["x1"] - x["x0"] < 72 for x in c["i"])
        )
        if estranho and x1 - x0 > 126 and bons:
            alvo = (x0 + x1) / 2
            v = min(bons, key=lambda q: abs(q - alvo))
            ce = v + passo * round((alvo - v) / passo)
            x0, x1 = max(0, int(ce - passo / 2 - 4)), min(W, int(ce + passo / 2 + 4))
        g0, g1 = limites(b, x0, x1, ya, yb)
        ds = duplas(b, g0, g1, ya, yb) if estranho else []
        ds = estender(b, g0, g1, ya, yb, ds)
        curtas = []
        pre.append([c, x0, x1, ya, yb, g0, g1, ds, estranho, sobre, maior])
    for k, (c, x0, x1, ya, yb, g0, g1, ds, estranho, sobre, maior) in enumerate(pre):
        curtas = []
        if not rosto and g1 - g0 < 100 and len(maior["t"]) > 8:
            ant = k == 0 or any(q[1] >= pre[k - 1][4] - 45 for q in pre[k - 1][7])
            dep = k == len(pre) - 1 or any(q[0] <= pre[k + 1][3] + 45 for q in pre[k + 1][7])
            for q in pontas(b, g0, g1, ya, yb, ds):
                if q[0] <= ya + 45 and ant or q[1] >= yb - 45 and dep:
                    curtas.append(q)
        ds = sorted(ds + curtas)
        pre[k][7] = ds
        lidas = {}
        for a, z, m in list(ds):
            v = []
            for u, w in ((m, g1 + 3), (max(0, g0 - 3), m)):
                i, j = tinta(b, u, w, a, z)
                v.append((i, j, *ler(cor[max(0, i - 3) : j + 3, u:w])))
            if (
                min(v[0][3], v[1][3]) < (0.9 if (a, z, m) in curtas else 0.6)
                or min(len(v[0][2]), len(v[1][2])) < (1 if (a, z, m) in curtas else 2)
                or (a, z, m) in curtas
                and max(len(v[0][2]), len(v[1][2])) > 2
            ):
                ds.remove((a, z, m))
            else:
                lidas[a] = v
        partes = []
        ot = otimizar(cor, b, g0, g1, ya, yb, ds) if ds and g1 - g0 <= 110 else None
        if ot:
            partes = ot
        elif ds or estranho and sobre:
            y = ya
            for a, z, m in ds + [(yb, yb, 0)]:
                if a - y > 40:
                    i, j = tinta(b, g0, g1, y, a)
                    h0, h1 = limites(b, g0, g1 + 1, i, j)
                    t, cf = ler(cor[max(0, i - 3) : j + 3, max(0, h0 - 4) : h1 + 4])
                    partes.append(dict(tipo="n", t=pontuar(t, i, j, marcas(b, h1, i, min(H, j + 25), 4)), c=cf))
                if z > a:
                    for lado, (i, j, t, cf) in zip("de", lidas[a]):
                        partes.append(dict(tipo=lado, t=pontuar(t, i, j, marcas_nota(b, g0, g1, m, i, min(H, j + 12), lado), True), c=cf))
                y = z
        else:
            for x in sorted(c["i"], key=lambda x: x["y0"]):
                i, j = tinta(b, g0, g1, max(0, x["y0"] - 4), min(H, x["y1"] + 4))
                h0, h1 = limites(b, max(0, x["x0"] - 4), min(W, x["x1"] + 4), i, j)
                ms = []
                for q in range(i, j, 350):
                    qq = min(j, q + 350)
                    _, hh = limites(b, max(0, x["x0"] - 4), min(W, x["x1"] + 4), q, qq)
                    ms += [m for m in marcas(b, min(hh, h1 + 4), max(0, q - 20), min(H, qq + 25), 4) if q <= m[0] < q + 350 or qq == j and m[0] >= q]
                partes.append(dict(tipo="n", t=pontuar_letras(x["t"], x["l"], ms) or pontuar(x["t"], i, j, ms), c=x["c"]))
        sai.append(dict(estranho=bool(estranho), notas=len(ds), x0=x0, x1=x1, y0=ya, y1=yb, larg=int(g1 - g0), partes=partes))
    return dict(borda=[x["t"] for x in borda], colunas=sai)


def linha(c):
    s = ""
    for p in c["partes"]:
        s += p["t"] if p["tipo"] == "n" else ("〔" + p["t"] if p["tipo"] == "d" else p["t"] + "〕")
    return s
