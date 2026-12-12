"""Trames locales pour composer une lettre immédiatement à partir des réponses."""

OPENINGS = {
    "space": (
        "Le facteur des étoiles",
        [
            "Un petit satellite cogne contre le hublot de la cabine. Dans sa pince, une enveloppe porte un timbre de la Lune.",
            "Sur la carte du ciel, une étoile se détache et se met à rouler. Elle s’arrête au bord d’une planète couleur de miel.",
        ],
    ),
    "forest": (
        "Le courrier des racines",
        [
            "Quelqu’un gratte à la porte du grand chêne. Un renard passe le museau par un trou de l’écorce et dépose une enveloppe sur la mousse.",
            "Le renard pose sa patte sur la carte. Entre deux fougères, des lucioles dessinent un sentier jusqu’à une souche creuse.",
        ],
    ),
    "sea": (
        "La bouteille qui remontait le courant",
        [
            "Une bouteille verte nage à contre-courant et saute dans la barque. Une petite enveloppe est coincée sous le bouchon.",
            "Une baleine souffle un nuage de gouttes. À travers cette pluie minuscule, la carte révèle une île en forme de coquillage.",
        ],
    ),
    "castle": (
        "La lettre aux pattes de velours",
        [
            "Un tout petit chat noir se glisse sous la porte de la tour. Il s’appelle Moustache et porte une enveloppe plus grande que sa tête.",
            "Moustache bondit sur la carte. Sous sa patte, une tour pivote et laisse apparaître une cour secrète au milieu du château.",
        ],
    ),
}
LANDMARKS = {
    "space": "la station des comètes",
    "sea": "le phare des marées",
    "forest": "la cabane du hibou",
    "castle": "la galerie des portraits",
}
STOPS = [
    (
        "Le mécanisme à l’envers",
        "une horloge sans aiguilles",
        "Remonter le ressort",
        "Suivre le tic-tac",
    ),
    (
        "Le bal des ombres",
        "un théâtre miniature",
        "Jouer la pièce",
        "Passer derrière le rideau",
    ),
    (
        "Le jardin de papier",
        "un bouquet de fleurs pliées",
        "Déplier le coquelicot",
        "Arroser les fleurs",
    ),
    (
        "L’orchestre invisible",
        "un minuscule violon",
        "Pincer la corde dorée",
        "Chercher le musicien",
    ),
    (
        "La poche du vent",
        "un cerf-volant en soie",
        "Dérouler la ficelle",
        "Sauter dans la nacelle",
    ),
    (
        "Les miettes de lune",
        "un moulin de poche",
        "Faire tourner les ailes",
        "Suivre la farine",
    ),
    (
        "Le pont des murmures",
        "une passerelle de bois",
        "Traverser à petits pas",
        "Appeler de l’autre côté",
    ),
    (
        "La bibliothèque nomade",
        "un livre qui marche",
        "Lire la dernière page",
        "Suivre les empreintes",
    ),
    (
        "Les couleurs disparues",
        "un prisme de cristal",
        "Viser la lumière",
        "Observer les reflets",
    ),
    (
        "La clef des songes",
        "un coffret en nacre",
        "Essayer la petite clef",
        "Écouter le coffret",
    ),
    (
        "Le dernier message",
        "un médaillon de cuivre",
        "Réunir les indices",
        "Inviter tous les amis",
    ),
]


def path_choices(story, branch):
    n = story["current_chapter"]
    return list(STOPS[min(n, 10)][2:])


def continuation(story, choice, branch):
    title, obj, *_ = STOPS[story["current_chapter"] - 1]
    result = (
        (
            "Un courant d’air emporte la poussière et découvre "
            if branch
            else "Une dalle se soulève et libère "
        )
        + obj
        + "."
    )
    place = LANDMARKS[story["theme"]]
    return title, [
        f"« {choice} », voilà la décision de {story['hero']}. {result}",
        f"Une silhouette minuscule s’échappe de sa cachette et file vers {place}. Dans son sillage, une traînée d’encre fraîche dessine une carte.",
    ]


def compose(story, plan, line, attempt, choice, branch):
    h = story["hero"]
    p = story["profile"]
    n = story["current_chapter"]
    if n and len(story["chapters"][-1]["draft"].get("segments", [])):
        return next_letter(story, line, choice, branch)
    target = p["length"]
    last = n == 11
    place = LANDMARKS[story["theme"]]
    events = plan["events"]
    interests = p.get("interests") or "les cartes et les passages secrets"
    trait = {
        "Courage": "Malgré un petit frisson, tu avances la main.",
        "Inventivité": "Tu plies un coin du papier pour en faire une loupe.",
        "Patience": "Tu laisses le papier se déplier à son rythme.",
        "Gentillesse": "Tu murmures quelques mots doux pour le rassurer.",
    }.get(p.get("personality"), "Tu retournes la feuille pour examiner le verso.")
    tone = {
        "Humour": "Un éternuement fait sauter ton chapeau. Le papier s’excuse en hoquetant.",
        "Poésie": "Il flotte un parfum de pluie et de noisettes grillées.",
        "Tendresse": "Une douce chaleur vient se blottir au creux de ta main.",
        "Aventure": "Tu as juste le temps de rattraper le papier au vol.",
    }.get(p.get("tone"), "Qui a bien pu écrire ton prénom avec cette encre invisible ?")
    result = []

    def tell(text):
        result.append(line(text))

    def say(text):
        result.append(line(text, True))

    tell(
        f"Bonjour {h} ! "
        + (
            "Tu te souviens de ta décision ? " + plan["consequence"] + " "
            if n and not p.get("quest")
            else ""
        )
        + events[0]
    )
    if not n:
        tell(
            f"À l’intérieur, une carte et un mot écrit en lettres minuscules. « {h}, j’ai besoin de ton aide. Ta mission ? {choice}. Pour me trouver, cherche ce qui manque sur la carte. » La signature a disparu. À sa place, trois petits trous laissent passer la lumière."
        )
    else:
        tell(
            f"Le vent tourne les pages de ton carnet jusqu’à la page {n + 1}. Quelqu’un y a glissé un message. « {h}, il manque un morceau à notre carte. Sans lui, impossible de retrouver {place}. » Trois trous minuscules percent le papier."
        )
    tell(
        {
            "space": "Le moteur de ta fusée ronronne si doucement que tu entends les petits cailloux de la ceinture d’astéroïdes rebondir contre la coque. Au loin, une planète bleue passe devant le soleil. Tout devient sombre dans la cabine, sauf les trois trous sur le papier.",
            "castle": "Dans le couloir, les armures se penchent pour mieux voir. Le casque de la plus petite tombe en faisant un bruit de casserole. Tu retiens un fou rire. Derrière la visière, deux moustaches frémissent, puis une souris en uniforme te fait signe de garder le silence.",
            "sea": "La barque tangue sur une vague plus haute que les autres. Le vent sent le sel et les algues fraîches. Un crabe grimpe le long de la rame, secoue ses pinces pour les sécher et se penche au-dessus de la carte avec un air très sérieux.",
            "forest": "Le renard se roule en boule près de tes pieds. Dans les branches, les oiseaux se taisent un à un. Même les feuilles arrêtent de trembler. Seul un gland dévale la colline, rebondit contre ta chaussure et s’ouvre comme une toute petite boîte à musique.",
        }[story["theme"]]
    )
    say("Regarde, ça brille !")
    if story["theme"] == "castle" and n:
        bark = attempt == 1 and any(
            f["statement"] == "Moustache est un chat noir." for f in story["facts"]
        )
        tell(
            ("Moustache aboie." if bark else "Moustache miaule.")
            + " Sa patte effleure le bord de la feuille. Une ligne d’or frémit sous ses griffes."
        )
    tell(
        f"{trait} {tone} Tout au fond d’un pli, tu découvres une écriture qui ressemble à la tienne. Tu reconnais même le petit motif que tu dessines quand tu penses à ce que tu aimes tant, {interests}."
    )
    if target >= 500:
        tell(
            "Sur la première ligne, une phrase se forme à mesure que tu la lis. « Deux fois je frappe, une fois je me tais. Réponds dans ma langue, et je te montrerai le chemin. » En dessous, trois ronds sont alignés. Le dernier est vide. Tu poses un doigt dessus. Rien."
        )
    if target >= 700:
        tell(
            "Tu essayes de colorier le rond avec ton crayon. Mauvaise idée ! La tache grise se met à gonfler comme un ballon. Elle avale un point, puis une virgule, puis le début de la phrase. Tu attrapes ta gomme et tu frottes si fort que des miettes te tombent sur les genoux."
        )
        tell(
            "Une des miettes se redresse sur deux pattes fines. Elle te fait une révérence, rassemble les autres et les conduit jusqu’au bord de la feuille. De là, elles plongent toutes ensemble dans ta poche. Tu décides de les garder. On ne sait jamais quand une armée de gommes peut être utile."
        )
    say("Écoute avec moi !")
    tell(
        "Toc, toc… Puis rien. Le bruit vient du papier. Tu frappes trois fois, mais la carte se roule sur elle-même, aussi serrée qu’une coquille d’escargot. Tu recommences, moins fort. Cette fois, après le deuxième coup, tu gardes la main en l’air. Une seconde passe. Deux. La carte s’ouvre en grand."
    )
    if story["world_elements"]:
        for e in story["world_elements"]:
            tell(
                f"Ton dessin de {e['name']} se détache du papier. Tu te rappelles ce que tu avais imaginé. « {e['description']} » Grâce à {e['name']}, tu repères enfin les trois marques à relier. Une ligne lumineuse jaillit de la pointe de ton crayon."
            )
    else:
        tell(
            "Tu approches la feuille de la lumière. Les trois trous projettent trois points sur ta manche. En les reliant du bout du doigt, tu fais apparaître une flèche. Sa pointe bouge dès que tu respires."
        )
    tell(events[-1])
    if target >= 500:
        tell(
            "Il reste une difficulté. Le chemin tracé sur la carte est si étroit qu’une fourmi devrait y marcher de côté. Tu te penches pour mieux voir. À chaque souffle, la ligne s’élargit un peu. Tu gonfles tes joues et tu souffles jusqu’à ce que le passage soit assez grand pour toi."
        )
        say("Viens, on y va !")
        tell(
            "Au premier pas, le sol fait un bruit de page tournée. Au deuxième, une pluie de lettres te chatouille le nez. Tu en attrapes une poignée et tu les ranges sur ta paume. Avec un peu de patience, elles finissent par former un mot tout simple. « Merci. »"
        )
    if target >= 700:
        tell(
            "Une petite voix s’élève alors de ta poche. Les miettes de gomme ont repris leur marche. Elles portent chacune un signe ramassé en chemin. Il y a un accent tout tordu, une boucle, deux points et même un morceau de majuscule qui dépasse comme une voile de bateau."
        )
        tell(
            "Tu leur offres un coin de ton mouchoir pour se reposer. La plus petite refuse de lâcher son trésor. C’est un point d’interrogation presque aussi grand qu’elle. Tu l’aides à le planter dans la terre. Aussitôt, une tige enroulée surgit entre tes doigts et déploie une feuille de papier quadrillé."
        )
    say("Qui est là ?")
    if last:
        tell(
            f"Enfin, tout s’éclaire. Le premier message venait de toi ! Tu reconnais ton écriture et cette façon de laisser de la place pour un dessin. La mission est accomplie. Tu ranges les douze lettres dans ta boîte à trésors et poses ton crayon à côté. Merci pour cette aventure, {h}."
        )
    else:
        tell(
            f"« C’est moi qui t’ai envoyé le message ! » souffle une voix. Devant toi, deux chemins viennent de se dessiner. Le premier monte en spirale, le second passe sous la carte. Sur les deux, tu reconnais les traces de pas d’un être pas plus grand que ton pouce. À toi de décider, {h}."
        )
    if not n:
        result[-1] = line(
            f"« C’est moi qui t’ai envoyé le message ! » souffle une voix. Tu baisses les yeux. Sur le papier se dresse une horloge sans aiguilles. Un ressort d’argent dépasse du cadran, et pourtant un tic-tac résonne au loin, derrière toi. Qui essaie de te parler, {h} ?"
        )
    return result


# Deux conséquences et un indice propres à chaque décision imprimée.
CLUES = [
    (
        "Les chiffres quittent le cadran à toute vitesse. Le douze roule à tes pieds.",
        "Le bruit t’amène derrière le cadran. Une seconde minuscule s’y est endormie.",
        "une seconde de plus",
    ),
    (
        "Le public des marionnettes se lève et applaudit. Tu n’as pourtant encore rien dit.",
        "Tu surprends les ombres en pleine répétition. L’une d’elles oublie de suivre sa marionnette.",
        "une ombre sans propriétaire",
    ),
    (
        "Dans chaque pli, tu trouves une graine en forme de lettre.",
        "Sous la pluie, une racine remonte jusqu’à ta main. Tu sens qu’elle bat comme un cœur.",
        "une graine d’alphabet",
    ),
    (
        "Une note très grave secoue la poussière. Les grains se rassemblent en une portée musicale.",
        "Tu retrouves un grillon caché dans le violon. Il a oublié la dernière mesure de sa chanson.",
        "une note de musique",
    ),
    (
        "Le fil s’allonge jusqu’à la cime des nuages. Un petit paquet glisse vers toi.",
        "La nacelle prend de la hauteur. Tu aperçois une île qui n’existe sur aucune carte.",
        "une poignée de vent",
    ),
    (
        "À chaque tour, le moulin approche la lune d’un petit cran.",
        "La piste blanche te conduit à un four où gonflent des croissants de lune.",
        "un rayon de lune",
    ),
    (
        "À chaque pas, une planche te souffle un mot de passe.",
        "Ton écho te répond avec une voix différente de la tienne. Quelqu’un imite chacun de tes appels.",
        "un mot de passe",
    ),
    (
        "Tu découvres une dédicace qui porte ton nom et la date de demain.",
        "Une petite déchirure laisse une trace d’encre à chaque pas du livre.",
        "une page du lendemain",
    ),
    (
        "Un arc-en-ciel se pose sur ta manche. Il lui manque une couleur.",
        "Dans le reflet, tout le monde marche à reculons, sauf un peintre qui te fait de grands signes.",
        "une couleur oubliée",
    ),
    (
        "La serrure cligne des yeux et demande où est passée sa sœur jumelle.",
        "Dans le fond du coffret, un rêve minuscule ronfle si fort que le couvercle se soulève.",
        "un rêve encore tout chaud",
    ),
    (
        "Les indices forment un cercle parfait. Une place vide au milieu a exactement ta taille.",
        "Tes amis se mettent en cercle et se donnent la main. Le médaillon se réchauffe.",
        "le souvenir du premier jour",
    ),
]


def next_letter(story, line, choice, branch):
    n = story["current_chapter"]
    profile = story["profile"]
    hero = story["hero"]
    size = profile["length"]
    scene, obj, action, other = STOPS[n - 1]
    left, right, clue = CLUES[n - 1]
    effect = {action: left, other: right}.get(
        choice,
        "Ton idée surprend tout le monde. Pendant quelques secondes, personne n’ose bouger. Puis une lumière traverse le sol en suivant tes pas.",
    )
    place = LANDMARKS[story["theme"]]
    companion = {
        "space": "le petit satellite",
        "sea": "le crabe",
        "forest": "le renard",
        "castle": "Moustache",
    }[story["theme"]]
    result = []

    def tell(text):
        result.append(line(text))

    def say(text):
        result.append(line(text, True))

    tell(
        f"Te revoilà, {hero} ! Hier soir, juste avant de fermer ton carnet, tu as entouré ces mots au crayon. « {choice} ». Ce matin, à la place du cercle, tu trouves {obj}. Impossible de faire semblant de dormir encore un peu."
    )
    tell(
        effect
        + f" À côté de toi, {companion} surveille la scène avec attention. Tu t’approches et découvres une étiquette cousue avec du fil bleu. On peut y lire « Objet trouvé près de {place}. À rendre avant la nuit. »"
    )
    say("Je vais voir !")
    if branch:
        tell(
            "Tu retournes l’étiquette. Trois points rouges dessinent une patte d’oiseau. Tu as déjà vu cette marque ! Tu ouvres la fenêtre et siffles entre tes dents. Un moineau coiffé d’une casquette de facteur se pose sur le rebord. Il n’a pas de lettre pour toi. Il vient en chercher une."
        )
    else:
        tell(
            "Le fil bleu se défait sous tes doigts. Tu tires dessus, tout doucement. À l’autre bout, un moineau coiffé d’une casquette de facteur tente de décoller. Sa sacoche est restée accrochée au fil. Tu défais le nœud. L’oiseau se pose sur ton poignet et reprend son souffle."
        )
    tell(
        f"« On m’a chargé de livrer {clue}, explique le facteur. Mais mon paquet a disparu entre deux battements d’ailes. » Il vide sa sacoche. Il en tombe une plume, une tartine à moitié mangée et un bouton de nacre. Le moineau rougit jusqu’au bec."
    )
    if size >= 500:
        say("Montre-moi le chemin.")
        tell(
            "Pour refaire son trajet, le facteur te prête sa deuxième casquette. Dès que tu la poses sur ta tête, tu deviens aussi léger qu’un flocon. Il suffit de lever un coude pour tourner. Ton premier virage se termine dans un panier de linge. Le deuxième est presque parfait."
        )
        tell(
            f"De là-haut tu aperçois enfin {place}. Au milieu des toits, un carré bleu attire ton attention. C’est exactement la couleur du fil de l’étiquette. Tu descends en spirale, tout doucement pour ne pas effrayer les hirondelles qui font la sieste."
        )
    if size >= 700:
        tell(
            "Sur le toit, une assemblée de chaussettes discute à voix basse. Il y en a de toutes les couleurs et de toutes les tailles, mais aucune ne va avec une autre. Le facteur explique que c’est ici que viennent se réfugier les chaussettes perdues les jours de lessive."
        )
        tell(
            "La doyenne, une grande chaussette à carreaux, veut bien te renseigner. En échange, elle aimerait que tu l’aides à reconnaître sa jumelle. Tu examines les carreaux un à un. Tous se ressemblent. Puis tu aperçois, près du talon, une petite reprise en forme de cœur."
        )
    drawings = story["world_elements"]
    if drawings:
        item = drawings[-1]
        tell(
            f"Une idée te traverse. Tu ressors le dessin de {item['name']}. « {item['description']} » Une seconde plus tard, {item['name']} vient à la rescousse. Avec cette aide inattendue, le facteur repère une couture bleue dans la doublure de son sac."
        )
        if len(drawings) > 1:
            tell(
                "Sur la page voisine, tes autres créations ont laissé un message signé "
                + ", ".join(e["name"] for e in drawings[:-1])
                + ". « Regarde bien dans la poche secrète ! »"
            )
    else:
        tell(
            "Tu ramasses le bouton de nacre et tu le retournes. Un brin de fil bleu pend encore à l’un des trous. Tu compares le fil à celui de la doublure du sac. C’est le même ! Tu passes le doigt le long de la couture."
        )
    say("Le voilà !")
    if size >= 700:
        tell(
            "La grande chaussette pousse un cri de joie. Derrière le rabat du sac, sa jumelle brandit un coin du paquet. Elle avait remarqué la déchirure et tentait de la recoudre avec les moyens du bord. Tu lui rends son bouton. Les deux chaussettes remercient le facteur en lui offrant leurs services de couturières."
        )
        tell(
            "Pendant que leurs aiguilles s’activent, tu griffonnes une adresse sur le dos de l’étiquette. Si un jour il manque quelque chose dans ta maison, tu sauras où écrire. À condition, bien sûr, de trouver un timbre assez léger pour voyager à dos de moineau."
        )
    tell(
        f"Le paquet est là, entre les deux épaisseurs de tissu. Il est si plat que le facteur l’avait pris pour une carte postale. À ta grande surprise, l’adresse indique « Pour {hero}, en main propre ». Le moineau bombe le torse et te remet solennellement {clue}."
    )
    if size >= 500:
        tell(
            f"Sur le papier d’emballage, une ligne vient compléter la mission inscrite dans ton carnet. « {profile.get('quest') or 'Percer le secret de la carte'} ». Tu ranges soigneusement ta trouvaille à côté des indices déjà réunis. Le facteur salue et s’envole en décrivant un grand cercle au-dessus de toi."
        )
    if n == 11:
        tell(
            f"Les douze pages du carnet se déplient comme les pétales d’une fleur. Tu reconnais enfin l’écriture de ton mystérieux correspondant. C’était la tienne ! Avec tes dessins et tes décisions, tu as accompli ta mission. Le carnet se referme. Sur la couverture, tu écris fièrement « Les aventures de {hero} »."
        )
    else:
        tell(
            f"À peine la nuit tombée, tu entends frapper à la vitre. Derrière la fenêtre se balance {STOPS[n][1]}. Le moineau est déjà loin, mais sa casquette flotte encore dans les airs. Tu tends les mains pour la rattraper. À l’intérieur, deux petits billets attendent ta réponse."
        )
    return result
