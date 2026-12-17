#!/usr/bin/env python3
"""Liste ou extrait les fichiers d'une ISO PS2 (ISO 9660), sans dépendance.

    python tools/iso_extract.py "Worms 3D.iso"                # liste
    python tools/iso_extract.py "Worms 3D.iso" extracted/     # extrait tout
    python tools/iso_extract.py "Worms 3D.iso" extracted/ SLES_518.43 MODULES/

Les filtres gardent les chemins qui commencent par l'un des préfixes donnés.
Le dossier extracted/ est ignoré par git : n'y commite rien.
"""
import os
import struct
import sys

SECTOR = 2048


def walk(f, lba, size, path=""):
    f.seek(lba * SECTOR)
    data = f.read(size)
    i = 0
    while i < len(data):
        length = data[i]
        if length == 0:  # fin des entrées dans ce secteur
            i = (i // SECTOR + 1) * SECTOR
            continue
        rec = data[i:i + length]
        elba, esize = struct.unpack_from("<I", rec, 2)[0], struct.unpack_from("<I", rec, 10)[0]
        name = rec[33:33 + rec[32]].decode("latin1")
        if name not in ("\x00", "\x01"):
            p = f"{path}/{name.split(';')[0]}" if path else name.split(";")[0]
            if rec[25] & 2:
                yield from walk(f, elba, esize, p)
            else:
                yield p, elba, esize
        i += length


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    iso, out, prefixes = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else None), sys.argv[3:]
    with open(iso, "rb") as f:
        f.seek(16 * SECTOR)
        pvd = f.read(SECTOR)
        if pvd[1:6] != b"CD001":
            sys.exit("Pas une image ISO 9660")
        root = pvd[156:190]
        for p, lba, size in walk(f, struct.unpack_from("<I", root, 2)[0], struct.unpack_from("<I", root, 10)[0]):
            if prefixes and not any(p.upper().startswith(x.upper()) for x in prefixes):
                continue
            print(f"{size:>12}  lba={lba:<8} {p}")
            if out:
                dest = os.path.join(out, p)
                os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
                f.seek(lba * SECTOR)
                with open(dest, "wb") as o:
                    left = size
                    while left:
                        chunk = f.read(min(left, 1 << 20))
                        if not chunk:
                            sys.exit(f"ISO tronquée : {p} incomplet")
                        o.write(chunk)
                        left -= len(chunk)


if __name__ == "__main__":
    main()
