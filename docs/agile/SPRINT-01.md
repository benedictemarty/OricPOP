# Sprint 1 : fondations

Objectif : savoir si le code d'origine passe en NMOS, avoir la bibliothèque de dessin et les images du format C.

| US | Livrable | Test |
|---|---|---|
| US-001 (fait) | `tools/audit_nmos.py`, `docs/AUDIT-NMOS.md` | tests : opcodes, listing synthétique, code réel |
| US-002 (fait) | `src/dessin.s` (reprise de `hires3.s` de Neo6502POP) | test Phosphoric : image exacte, cycles bornés |
| US-003 (fait) | `tools/images_oric.py` | tests de taille, d'absence d'image effacée, de relecture |
