# © 2026 SAS BELM DEVELOPPEMENT. Tous droits réservés.
# Fabrique la banque du test final (règle 33) à partir de data/bank/corrections.json (600 questions).
# Sorties :
#   data/banque-joueur.json : énoncés et propositions, SANS la clé (livré aux pages joueur et tour).
#   data/bank_enc.json      : positions des bonnes réponses et corrigés, chiffrés avec le code de la tour.
#   data/bank/sources.json  : source de chaque question (page « Sources et références », jamais publiée).
# Le chiffrement est propre au jeu : clé = PBKDF2(code de la tour, sel = identifiant du jeu).
# Le code de la tour est demandé à la saisie (masquée, deux fois) : il n'est ni lu depuis un fichier,
# ni affiché, ni écrit sur le disque, ni présent dans le dépôt ou le chat.
import json, os, sys, base64, hashlib, random, ast, getpass
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME_ID = 'jeu26-systemes-information'
ITER = 200000
SRC = os.path.join(R, 'data', 'bank', 'corrections.json')

def lire(e, champ):
    v = e[champ]
    return ast.literal_eval(v) if isinstance(v, str) and v[:1] in '[{' else v

def controles(bank):
    erreurs = []
    nums = [int(e['num']) for e in bank]
    if len(bank) != 600: erreurs.append(f'{len(bank)} questions au lieu de 600 (règle 33)')
    if len(set(nums)) != len(nums): erreurs.append('numéros en double')
    for e in bank:
        n = int(e['num']); p = lire(e, 'propositions')
        if len(p) != 4 or len(set(x.strip().lower() for x in p)) != 4: erreurs.append(f'Q{n} : 4 propositions distinctes attendues')
        if e['bonne_lettre'] not in 'ABCD' or p['ABCD'.index(e['bonne_lettre'])] != e['bonne']: erreurs.append(f'Q{n} : bonne réponse incohérente')
        if int(e['niveau']) not in (1, 2, 3): erreurs.append(f'Q{n} : niveau {e["niveau"]}')
        src = str(e.get('source') or '')
        if not src or 'compl' in src.lower(): erreurs.append(f'Q{n} : source à compléter')
        if not str(e.get('correction') or '').strip(): erreurs.append(f'Q{n} : corrigé manquant')
    return erreurs

def demander_code():
    """Code de la tour : saisi deux fois sans affichage. Rien n'est écrit si les saisies diffèrent."""
    a = getpass.getpass('Code de la tour (saisie masquée) : ')
    b = getpass.getpass('Ressaisir le code : ')
    if not a or a != b:
        sys.exit('Saisies vides ou différentes : aucun fichier écrit.')
    return a

def main():
    bank = json.load(open(SRC, encoding='utf-8'))
    erreurs = controles(bank)
    if erreurs:
        print('Contrôles non passés :'); [print('  -', x) for x in erreurs]
        sys.exit(1)
    rng = random.Random(25600)   # déterministe : même banque à chaque fabrication
    bank.sort(key=lambda e: int(e['num']))
    themes = sorted({int(e['theme']) for e in bank})
    ti = {t: i for i, t in enumerate(themes)}
    # Position de la bonne réponse : équilibrée (150 par lettre), sans trois identiques de suite.
    pos = [i % 4 for i in range(len(bank))]; rng.shuffle(pos)
    def series(): return [i for i in range(len(pos) - 2) if pos[i] == pos[i + 1] == pos[i + 2]]
    for _ in range(100000):
        s = series()
        if not s: break
        i = s[0] + 2; j = rng.randrange(len(pos)); pos[i], pos[j] = pos[j], pos[i]
    assert not series()
    pub, cle, sources = {'themes': [[f'Thème {t}', ''] for t in themes], 'q': []}, {}, {}
    for n, e in enumerate(bank):
        num = int(e['num'])
        bonne = lire(e, 'propositions')['ABCD'.index(e['bonne_lettre'])]
        autres = [x for x in lire(e, 'propositions') if x != bonne]
        rng.shuffle(autres)
        opts = autres[:]; opts.insert(pos[n], bonne)
        pub['q'].append([num, ti[int(e['theme'])], int(e['niveau']), e['enonce'], opts])
        cle[str(num)] = [pos[n], e['correction']]
        sources[str(num)] = e['source']
    code = demander_code()
    sel_sel = hashlib.sha256(GAME_ID.encode('utf-8')).digest()[:16]
    iv = os.urandom(12)
    k = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=sel_sel, iterations=ITER).derive(code.encode('utf-8'))
    ct = AESGCM(k).encrypt(iv, json.dumps({'k': cle}, ensure_ascii=False).encode('utf-8'), None)
    D = os.path.join(R, 'data')
    json.dump(pub, open(os.path.join(D, 'banque-joueur.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    json.dump({'salt': base64.b64encode(sel_sel).decode(), 'iv': base64.b64encode(iv).decode(), 'ct': base64.b64encode(ct).decode(), 'it': ITER},
              open(os.path.join(D, 'bank_enc.json'), 'w'))
    os.makedirs(os.path.join(D, 'bank'), exist_ok=True)
    json.dump(sources, open(os.path.join(D, 'bank', 'sources.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    del code, k
    lettres = {L: pos.count(i) for i, L in enumerate('ABCD')}
    longue = sum(1 for n, e in enumerate(bank) if len(pub['q'][n][4][pos[n]]) == max(len(x) for x in pub['q'][n][4]))
    print('banque', len(pub['q']), 'questions ; lettres', lettres, '; bonne réponse la plus longue', longue, '/600')

if __name__ == '__main__':
    main()
