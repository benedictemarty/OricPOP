#!/usr/bin/env python3
"""E15-7 : les airs du jeu et des scènes (US-017). Airs originaux, en hijaz sur ré comme celui de l'écran titre : la musique d'origine n'est pas dans
les sources publiées. Les numéros sont ceux de l'original (s_Danger, s_Vict...). Une unité vaut une image du jeu (1/12 s).
Dans le jeu (src/musique.s), un octet par note ; dans les scènes (src/scene.s), des écritures toutes prêtes dans le PSG."""

GAMME = {"C": 0, "Db": 1, "D": 2, "Eb": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "Ab": 8, "A": 9, "Bb": 10, "B": 11}
DUREES = (1, 2, 3, 4, 6, 8, 12, 16)
VOLUMES, PLANCHER = (13, 11), 6         # attaque de chaque voie ; le volume baisse d'une unité par image jusqu'au plancher
# numéro : (nom d'origine, chant, basse). « - » : silence
JEU = {
    1: ("Accid", "A4:2 G4:2 F#4:2 Eb4:4 D4:8", "D3:6 G2:4 D2:8"),
    2: ("Heroic", "D5:3 C5:1 Bb4:2 A4:4 G4:2 F#4:2 Eb4:2 D4:12", "D3:6 A2:4 G2:6 D2:12"),
    3: ("Danger", "D4:2 Eb4:1 D4:1 F#4:4 Eb4:2 C4:2 D4:8", "D2:2 D2:2 D2:2 D2:2 Eb2:2 Eb2:2 D2:8"),
    4: ("Sword", "D4:1 F#4:1 A4:1 D5:3 Eb5:1 D5:8", "D3:6 A2:1 D3:8"),
    5: ("Rejoin", "D4:2 A4:2 D5:2 C5:2 Bb4:2 A4:2 D5:8", "D3:6 G2:4 A2:2 D3:8"),
    6: ("Shadow", "D4:3 Ab4:3 G4:3 Eb4:3 D4:8", "D3:6 Eb3:6 D2:8"),
    7: ("Vict", "D4:1 D4:1 A4:3 Bb4:1 A4:2 F#4:2 A4:8", "D3:6 G2:4 D3:8"),
    8: ("Stairs", "A4:1 Bb4:1 C5:1 D5:6", "A2:3 D3:6"),
    9: ("Upstairs", "D4:2 Eb4:1 F#4:1 G4:2 A4:2 Bb4:1 A4:1 C5:2 D5:12", "D3:4 G2:4 A2:4 D3:12"),
    10: ("Jaffar", "D3:4 Eb3:4 D3:2 Ab3:6 G3:2 F#3:2 Eb3:4 D3:12", "D2:8 D2:8 Eb2:8 D2:12"),
    11: ("Potion", "D4:1 Eb4:1 F#4:1 G4:1 A4:1 Bb4:1 C5:1 D5:1 Eb5:1 D5:8", "D3:4 G2:4 A2:1 D3:8"),
    12: ("ShortPot", "A4:1 Bb4:1 A4:1 D5:6", "D3:3 D3:6"),
}
SCENES = {
    3: JEU[3],
    13: ("Timer", "D4:6 Eb4:2 F#4:4 Eb4:4 D4:8 C4:4 Eb4:4 D4:16", "D3:8 D3:8 G2:8 A2:8 D2:16"),
    14: ("Tragic", "A4:8 Bb4:4 A4:4 G4:8 F#4:4 Eb4:4 F#4:12 Eb4:4 D4:16", "D3:16 G2:16 A2:8 Eb2:8 D2:16"),
    15: ("Embrace", "D4:4 F#4:4 A4:8 Bb4:3 A4:1 G4:4 F#4:4 G4:4 A4:8 D5:8 C5:4 Bb4:4 A4:4 G4:2 A4:2 F#4:4 Eb4:4 D4:16",
         "D3:16 G2:8 D3:8 G2:8 D3:8 A2:8 G2:8 A2:8 D2:16"),
    16: ("Heartbeat", "-:16 A4:4 Bb4:2 A4:2 G4:4 F#4:4 Eb4:6 D4:16", "D2:2 D2:6 D2:2 D2:6 D2:2 D2:6 D2:2 D2:6 D2:2 D2:6 D2:2 D2:12"),
}
# la scène d'ouverture a sa propre numérotation (celle des airs du titre)
OUVERTURE = {
    4: ("Prolog", "D4:12 Eb4:4 F#4:8 G4:8 A4:16 Bb4:4 A4:4 G4:8 F#4:8 G4:4 F#4:4 Eb4:16 D4:8 F#4:8 A4:16 D5:12 C5:4 Bb4:8 A4:8 G4:8 F#4:4 Eb4:4 D4:16",
        "D3:16 D3:16 D3:16 G2:16 D3:16 G2:16 D3:16 A2:16 G2:16 D3:16 G2:16 D2:16"),
    5: ("Sumup", "A4:8 D5:8 C5:4 Bb4:4 A4:8 Bb4:8 A4:4 G4:4 F#4:16 G4:8 A4:4 Bb4:4 A4:8 F#4:8 Eb4:8 F#4:4 G4:4 F#4:16 D4:8 A4:8 G4:4 F#4:4 Eb4:8 D4:32",
        "D3:16 A2:16 G2:16 D3:16 G2:16 D3:16 Eb3:16 D3:16 D3:16 A2:16 D2:32"),
    6: ("Epilog", "D4:8 F#4:8 A4:12 Bb4:4 A4:8 G4:8 F#4:16 G4:8 A4:8 D5:16 C5:8 Bb4:8 A4:16 D5:8 A4:8 Bb4:8 G4:8 A4:8 F#4:4 Eb4:4 D4:32",
        "D3:16 D3:16 G2:16 D3:16 G2:16 D3:16 G2:16 D3:16 D3:16 G2:16 A2:16 D3:32"),
    7: ("Princess", "A4:4 Bb4:2 A4:2 G4:4 F#4:4 G4:2 F#4:2 Eb4:4 D4:12", "D3:8 G2:8 A2:8 D3:12"),
    8: ("Squeek", "Eb5:1 D5:1 Eb5:1 -:2 D5:1 C5:1 D5:2", "-:8 -:1"),
    9: ("Vizier", "D3:4 Eb3:4 D3:2 Ab3:6 G3:4 Eb3:4 D3:12", "D2:8 D2:8 Eb2:8 D2:12"),
    10: ("Buildup", "D4:2 Eb4:2 D4:2 F#4:2 Eb4:2 G4:2 F#4:2 A4:2 G4:2 Bb4:2 A4:2 C5:2 Eb5:12", "D2:4 D2:4 Eb2:4 Eb2:4 F#2:4 G2:4 A2:12"),
    11: ("Magic", "D5:1 A4:1 F#4:1 D4:1 Eb5:1 Bb4:1 G4:1 Eb4:1 D5:1 A4:1 F#4:1 D4:1 Eb5:12", "D3:4 Eb3:4 D3:4 Eb3:12"),
    12: ("StTimer", "D4:6 Eb4:2 F#4:4 Eb4:4 D4:8 C4:4 Eb4:4 D4:16", "D3:8 D3:8 G2:8 A2:8 D2:16"),
}
CENTIEMES = 8                           # durée d'une unité dans les scènes


def notes(texte):
    """[(note MIDI ou None, unités)]."""
    sortie = []
    for mot in texte.split():
        nom, duree = mot.split(":")
        sortie.append((None if nom == "-" else 12 * (int(nom[-1]) + 1) + GAMME[nom[:-1]], int(duree)))
    return sortie


def periode(midi):
    return round(1_000_000 / (16 * 440 * 2 ** ((midi - 69) / 12)))


def unites(air):
    return sum(d for _, d in notes(air[1]))


def macro():
    """Tables de src/musique.s : une note = numéro x 8 + code de durée (0 : fin)."""
    hauteurs = sorted({n for a in JEU.values() for v in a[1:] for n, _ in notes(v) if n is not None})
    assert len(hauteurs) < 32
    donnees, debuts, places = bytearray(), ([], []), {}
    for numero in range(1, 13):
        for voie in (0, 1):
            texte = JEU[numero][1 + voie]
            if texte not in places:
                places[texte] = len(donnees)
                donnees += bytes((hauteurs.index(n) + 1) * 8 + DUREES.index(d) for n, d in notes(texte)) + b"\0"
            debuts[voie].append(places[texte])
    assert len(donnees) <= 256
    lignes = [("mu_airs", donnees), ("mu_deb", debuts[0]), ("mu_deb2", debuts[1]), ("mu_plo", [periode(n) & 255 for n in hauteurs]),
              ("mu_phi", [periode(n) >> 8 for n in hauteurs]), ("mu_dur", DUREES), ("mu_vol", VOLUMES)]
    return ("MAC_AIRS .segment\n" + "\n".join(f"{n}: .byte " + ", ".join(map(str, v)) for n, v in lignes) + "\n.endm\n")


def ecritures(air):
    """[{registre: valeur}] du PSG, unité par unité : ce que fait src/musique.s (voies B et C)."""
    sortie = [{} for _ in range(unites(air) + 1)]
    for voie in (0, 1):
        t = 0
        for n, d in notes(air[1 + voie]):
            v = VOLUMES[voie] if n is not None else 0
            if n is not None:
                sortie[t].update({2 + 2 * voie: periode(n) & 255, 3 + 2 * voie: periode(n) >> 8})
            for k in range(d):
                if t + k < len(sortie) and (k == 0 or v > PLANCHER):
                    v -= k > 0 and v > PLANCHER
                    sortie[t + k][9 + voie] = v
            t += d
    sortie[-1] = {9: 0, 10: 0}
    return sortie


# le coup de tonnerre de la scène d'ouverture : bruit de la voie A, un claquement sec puis un roulement qui s'éteint (période du bruit, volume)
TONNERRE = [(p, v) for p, v in zip([3, 6, 12, 20, 26] + [31] * 21, (15, 15, 15, 14, 15, 13, 15, 12, 14, 13, 11, 14, 10, 12, 9, 11, 8, 10, 7, 8, 6, 7, 5, 4, 2, 0))]


def partition(placements, tonnerre=None):
    """Octets lus par src/scene.s pour [(début en centièmes, air)] et, s'il y a lieu, l'instant du tonnerre : attente, nombre d'écritures, (registre, valeur)... ; attente 0 : fin."""
    moments = {}
    for debut, air in placements:
        for k, regs in enumerate(ecritures(air)):
            if regs:
                moments.setdefault(debut + k * CENTIEMES, {}).update(regs)
    for k, (bruit, volume) in enumerate(TONNERRE if tonnerre is not None else ()):
        moments.setdefault(tonnerre + k * CENTIEMES // 2 * (1 if k < 4 else 2) - (0 if k < 4 else 4 * CENTIEMES // 2), {}).update({6: bruit, 8: volume})
    sortie, t = bytearray(), -1
    for m in sorted(moments):
        while m - t > 255:
            sortie += bytes((255, 0))
            t += 255
        sortie += bytes((m - t, len(moments[m]))) + bytes(x for rv in sorted(moments[m].items()) for x in rv)
        t = m
    return bytes(sortie) + b"\0"
