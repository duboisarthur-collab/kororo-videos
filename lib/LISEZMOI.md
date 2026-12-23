# Code réutilisable des vidéos Kororo (actu politique)

Base reprise du code Kuroro, adaptée à Kororo (lapin rose, bleu nuit et jaune).
Copier ce dossier hors du dépôt, puis dans le script du jour :
`sys.path.insert(0, "<dossier>/lib")` et lancer avec `python3 -I`.
Ne rien mettre ici de propre au jour (texte, vidéo, son, image, clé).

Fichiers du jour à écrire (hors lib) : `script_jour.py` (liste SEQ de
(partie, texte affiché, texte voix), parties INTRO, F1, F2, F3, FIN), un script
de timing (étape 5), un script musique, et `main.py` (une fonction scene(k) par
séquence + image d'aperçu + rendu). Mettre des espaces insécables dans
« 87 % », « 1 000 € », « 23 octobre ».

## voix.py (étapes 5A, 5C, 5D)
- `budget(limit, count, reset_unix)` : dict R, T, N, B, C, ok (créneaux 7h20, 9h20, 15h20, 17h20 Paris, réserve 1 500).
- `mots_affiches(texte)` : mots affichés, signes isolés (! ? : ; » . % €) collés en espace insécable.
- `associer_voix(mots_aff, texte_voix)` : version voix de chaque mot affiché.
- `poids_mot(mot_voix)` : poids phonétique (kokoro-onnx Tokenizer, fr-fr).
- `lire_wav`, `decouper_phrases(x, sr, poids_phrases, pauses=[...])` : bornes des phrases.
  Passer `pauses=[pauses_attendues(voix) for ...]` : une correction (programmation
  dynamique sur les silences) évite de couper après un « Pourquoi ? » de début de phrase.
- `bornes_depuis_temps(x, sr, temps)` : contrôle manuel des frontières de phrases quand les écarts dépassent 45 % : lister les silences, repérer les « Pourquoi ? » (silence ~0,5 s après le début de leur phrase) et les longues pauses, puis donner les instants ; chacun est collé au silence le plus proche.
- `timing_mots(seg, sr, aff, voix_par_mot)` : [mot, début, fin] dans la phrase.
- `couper_normaliser(seg, sr)` : coupe les bords (garde 40 ms), ~-18 dBFS.
- `montage_auto(phrases, parties, sr)` : pauses 0,3 s (même partie) / 0,7 s (changement), allongées jusqu'à 61 s si besoin.
- `bouche(piste, sr, fps, nb_images)` : niveaux 0..3 par image.

## musique.py (étape 6)
- `generer(duree, changements=[débuts des faits])` : ~-31 dB, pic -20 dB, fondus 0,4 / 1,5 s.
- `mixer(voix_wav, musique_wav, sortie_wav)` : voix +3 dB, sidechain, limiteur 0,95.
- `volumedetect(path)`.

## personnage.py
- `pose(bouche, cligne, bras, oreille)` : Kororo (dessiné à 2x, en cache), 380x470.
- `composer_bande(edition, date, t, niveau_bouche)` : bande du bas 1080x420 (halo, bureau KORORO, ACTU POLITIQUE, date · SOIR).
- `fond_apercu()`, `kororo_grand(560)` : pour l'image d'aperçu. Couleurs : `JAUNE`, `BLEU_NUIT`.

## symboles.py
- `symbole(nom, taille, **options)` : RGBA carré. horloge(h, m) règle les aiguilles sur la vraie heure. `NOMS` donne la liste. Politique :
  hemicycle(colores, couleur), urne, bulletin, balance, pieces, billet, cadenas,
  document_tampon(texte), megaphone, pancarte(texte), constitution, micro, gerbe,
  bougie, drapeau, porte, retraite, graphique_baisse, carte_presse, colonnes,
  carte_france, calendrier(jour, mois), horloge, sablier, loupe, silhouette, journal(titre), bouclier (enfant protégé),
  croix (refus), graphique_hausse, clap et ticket(texte) (cinéma), marteau (travaux), carotte (blague), tasse (café),
  telephone (réseaux sociaux), voiture, peage (barrière), panneau_autoroute, radiateur (logement mal isolé),
  panneau_solaire, soleil, gelule (médicament), dent (dentiste), ambulance (transport sanitaire), magasin (commerces), colombe (dialogue, diplomatie), eglise, sapin (Noël, marchés de Noël), feu_artifice (Nouvel An), soldat (Sentinelle)...
  document_tampon : texte limité à 6 lettres.

## mise_en_page.py
- `PARTIES` (INTRO, F1, F2, F3, FIN : fond doux, couleur des pastilles), `ETIQUETTES` (POURQUOI, CONSEQUENCES, SUITE, DEBAT).
- `fond_scene(partie, "FAIT 1/3", filigrane, mot_cle, mots_jaunes, etiquette)` : zone 1080x1500 statique.
- `Element(img, x, y, label, t0, effet)`, `Fleche(x0,y0,x1,y1,t0)`, `Texte(...)` : objets animés, `.dessiner(im, t)`.
- `carte(lignes, largeur, taille, bord, titre, icone)` : carte blanche (qui ? combien ? quand ?).
- `etiquette(texte)`, `zoom(im, p)` (3 %), `dessiner_sous_titres(img, mots, t)` (mot courant jaune, jamais de retour à la ligne juste après un nombre : « 2 / mai »).
- `image_complete(illu, edition, date, t_global, bouche, mots_seq, t_seq)` : image 1080x1920.
- `controle_chevauchements(elements)` : liste les étiquettes ou cartes qui se touchent ou débordent, à lancer sur toutes les séquences avant le rendu.
- Grille conseillée : centres x=280/800, y=540/950, mot-clé y=200. Contenu important au-dessus de y=1150.

## rendu.py (étape 7)
- `bornes_images(starts, duree)`, `rendre_tout([(f(j)->image, n, sortie.mp4)], 2)` (images lues dans l'ordre).
- `manim(script, scene, dossier)`, `lire_video(path, w, h)`, `concat`, `ajouter_son`, `duree`, `extraire_image`.

Séquence Manim : fond de la couleur de la partie (1080x1500, frame 10.8 x 15),
lire ses images avec `lire_video` et coller par-dessus le haut (0 à 300 px) de
`fond_scene(...)` pour le bandeau et le mot-clé.
Dans Manim, un Text Poppins de font_size 36 fait environ 31 px de large par lettre : 30 lettres = 940 px, taille 27 pour 37 lettres.
Dans Manim, garder le contenu entre y=285 et y=1150 px : au-dessus, il passe sous le bandeau et le mot-clé collés par-dessus.

Manim : une séquence très courte (moins de 2 s) demande des animations de 0,4 à 0,6 s, sinon la dernière arrive après la fin.

Manim : ne pas compter le temps avec un updater dt sur camera.frame (il n'est pas appelé si le frame n'est pas ajouté) : utiliser self.renderer.time pour attendre jusqu'à l'instant d'un mot, et self.add(camera.frame) pour que le zoom tourne. Animer plusieurs barres dans le même self.play quand la séquence est courte.

Symboles : pancarte(texte) est limitée à 8 lettres (« VIE CHÈRE » serait coupé).
