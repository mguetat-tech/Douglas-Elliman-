"""Lit dans Overture Maps (dépôt public S3) les bâtiments OSM et les quartiers du
secteur, sans télécharger les fichiers mondiaux : seuls les blocs utiles sont lus."""
import io
import re
from concurrent.futures import ThreadPoolExecutor

import pyarrow as pa
import pyarrow.parquet as pq

import config as C


class Distant(io.RawIOBase):
    """Fichier distant lu par plages d'octets."""

    def __init__(self, requete, cle, taille):
        self.requete, self.url, self.taille, self.pos = requete, C.OVERTURE + cle, taille, 0

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, o, w=0):
        self.pos = o if w == 0 else self.pos + o if w == 1 else self.taille + o
        return self.pos

    def read(self, n=-1):
        n = self.taille - self.pos if n < 0 else min(n, self.taille - self.pos)
        if n <= 0:
            return b""
        r = self.requete(self.url, headers={"Range": f"bytes={self.pos}-{self.pos + n - 1}"})
        self.pos += len(r.content)
        return r.content


def lister(requete, prefixe):
    cles, jeton = [], None
    while True:
        p = {"list-type": 2, "prefix": prefixe}
        if jeton:
            p["continuation-token"] = jeton
        t = requete(C.OVERTURE, params=p).text
        cles += [(k, int(s)) for k, s in
                 re.findall(r"<Key>([^<]+)</Key>.*?<Size>(\d+)</Size>", t, re.S)]
        m = re.search(r"<NextContinuationToken>([^<]+)", t)
        if not m:
            return cles
        jeton = m[1]


def derniere_version(requete):
    t = requete(C.OVERTURE, params={"list-type": 2, "prefix": "release/", "delimiter": "/"}).text
    return max(re.findall(r"<Prefix>release/([^/<]+)/", t))


def lire(requete, version, theme, colonnes):
    """Lignes (dict) dont l'emprise touche le secteur."""
    o, s, e, n = C.EMPRISE

    def ouvrir(f):
        return pq.ParquetFile(pa.PythonFile(Distant(requete, *f), mode="r"))

    def blocs(f):
        md = ouvrir(f).metadata
        ix = {md.schema.column(i).path: i for i in range(md.num_columns)}
        res = []
        for i in range(md.num_row_groups):
            st = {c: md.row_group(i).column(ix[f"bbox.{c}"]).statistics
                  for c in ("xmin", "xmax", "ymin", "ymax")}
            if (st["xmin"].min <= e and st["xmax"].max >= o
                    and st["ymin"].min <= n and st["ymax"].max >= s):
                res.append((f, i))
        return res

    with ThreadPoolExecutor(16) as ex:
        utiles = [b for l in ex.map(blocs, lister(requete, f"release/{version}/{theme}/")) for b in l]
    with ThreadPoolExecutor(6) as ex:
        tables = ex.map(lambda b: ouvrir(b[0]).read_row_group(b[1], columns=colonnes + ["bbox"]), utiles)
        for t in tables:
            for l in t.to_pylist():
                b = l["bbox"]
                if b["xmin"] <= e and b["xmax"] >= o and b["ymin"] <= n and b["ymax"] >= s:
                    yield l
