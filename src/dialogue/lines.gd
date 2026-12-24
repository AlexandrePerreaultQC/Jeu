extends RefCounted
## Toutes les répliques des habitants. Ajouter une réplique = ajouter une ligne, dans la
## bonne situation et sous le bon rôle. Mode d'emploi : docs/paroles.md.
##
## Une réplique est courte (TalkRules.MAX_LENGTH), dite à voix haute, sans vulgarité.
## Elle ne s'accorde jamais au genre de celui qui parle (les prénoms sont mêlés).
## Les situations et leurs réglages sont dans talk_rules.gd.

## Sorte de créature -> rôles dont elle tire ses répliques. Le premier donne son métier.
const ROLES := {
	"farmer": ["farmer"],
	"pauper": ["pauper"],
	"villager": ["villager"],
	"burgher": ["rich"],
	"militia": ["militia"],
	"soldier": ["soldier"],
	"pedlar": ["pedlar"],
	"merchant": ["merchant", "rich"],
	"patron": ["patron"],
	"musician": ["musician"],
}
## Métier affiché à côté du prénom.
const TRADES := {
	"farmer": "fermier", "pauper": "villageois", "villager": "artisan", "militia": "milicien",
	"soldier": "soldat", "rich": "bourgeois", "pedlar": "colporteur",
	"merchant": "riche marchand", "patron": "habitué", "musician": "ménestrel",
}
## Le même, pour les prénoms féminins (characters.gd, HIGH_NAMES).
const TRADES_FEMININE := {
	"farmer": "fermière", "pauper": "villageoise", "villager": "artisane", "militia": "milicienne",
	"soldier": "soldate", "rich": "bourgeoise", "pedlar": "colporteuse",
	"merchant": "riche marchande", "patron": "habituée", "musician": "ménestrelle",
}

## situation -> rôle -> répliques. « any » vaut pour tous les rôles de la situation, en plus
## des leurs.
const LINES := {
	"welcome": { # un étranger arrive
		"patron": [
			"Entrez, il reste une place au banc !",
			"Fermez la porte, la chaleur s'en va.",
		],
		"musician": [
			"Bienvenue ! Asseyez-vous, on joue.",
			"Un nouveau public ! Entrez, entrez.",
		],
		"farmer": [
			"Bienvenue, étranger.",
			"Holà ! Vous venez de la côte ?",
			"Bien le bonjour. Gare à mes choux.",
			"Un nouveau visage ! Ça change des poules.",
			"Salut à vous. La terre est bonne, par ici.",
		],
		"pauper": [
			"Bonjour… vous n'auriez pas un croûton ?",
			"Bienvenue. Ici on n'a pas grand-chose.",
			"Tiens, un étranger. Soyez bon avec nous.",
			"Le salut soit sur vous, voyageur.",
		],
		"militia": [
			"Halte-là… Bon, soyez le bienvenu.",
			"Bonjour, étranger. Je vous ai à l'œil.",
			"Bienvenue. Ici, les ennuis restent dehors.",
			"D'où venez-vous ? Peu importe, bienvenue.",
		],
		"soldier": [
			"Étranger, soyez le bienvenu en ville.",
			"Bon séjour. Respectez la loi du seigneur.",
			"Salut. La garde veille, dormez en paix.",
			"Bienvenue. Les rues sont sûres, grâce à nous.",
		],
		"pedlar": [
			"Bien le bonjour, compagnon de route !",
			"Un voyageur ! Vos pieds valent les miens.",
			"Salut, étranger. La route a été longue ?",
		],
		"merchant": [
			"Soyez le bienvenu, noble voyageur.",
			"Ah, une nouvelle clientèle. Bienvenue.",
		],
		"rich": [
			"Bienvenue. Essuyez vos bottes, je vous prie.",
			"Tiens, un aventurier. Comme c'est pittoresque.",
			"Bonjour. Vous n'êtes pas d'ici, cela se voit.",
		],
		"villager": [
			"Bonjour ! Vous cherchez l'atelier ?",
			"Salut. Bienvenue chez nous.",
			"Tiens, du monde sur la route !",
			"Entrez au village, on ne mord pas.",
		],
	},
	"calm": { # un garde conseille de rester tranquille
		"militia": [
			"Restez calme, et tout ira bien.",
			"Pas de grabuge dans ce village, compris ?",
			"Du calme, l'ami. On est entre gens paisibles.",
			"Marchez droit et personne ne vous cherchera.",
			"Ici on règle tout à la parole. D'abord.",
			"Gardez la tête froide, étranger.",
		],
		"soldier": [
			"Restez calme dans l'enceinte de la ville.",
			"Pas de querelle sous ma garde.",
			"Circulez tranquillement, et tout ira bien.",
			"La paix du seigneur s'applique à tous.",
			"Un conseil : les mains loin de ce qui brille.",
			"Tenez-vous bien, et nous serons amis.",
		],
	},
	"warn_weapon": { # arme à la main, trop près
		"militia": [
			"Holà, rangez-moi ça.",
			"Doucement avec votre arme.",
			"Cette arme me rend nerveux. Baissez-la.",
			"Pointez ça ailleurs, voulez-vous ?",
			"Pas d'arme à la main dans ce village.",
		],
		"soldier": [
			"Rangez ça, étranger. Tout de suite.",
			"Une arme nue ? Je vous conseille la prudence.",
			"Un geste de travers et c'est la geôle.",
			"Baissez votre arme, par ordre du seigneur.",
			"Je n'aime pas ce que vous tenez là.",
		],
	},
	"warn_chest": { # trop près d'un coffre ou du bien d'autrui
		"militia": [
			"Ce n'est pas à vous. N'y touchez pas.",
			"Les mains dans les poches, l'ami.",
			"Ce coffre a un maître. Passez votre chemin.",
			"Je vous vois lorgner. Mauvaise idée.",
			"Prenez ça, et tous les gardes le sauront.",
		],
		"soldier": [
			"Éloignez-vous de ce qui n'est pas à vous.",
			"Voler ici, c'est la corde. Songez-y.",
			"Ce bien appartient à la ville. Reculez.",
			"Touchez à ça, et je sonne l'alarme.",
			"Regardez avec les yeux seulement.",
		],
	},
	"hail": { # un marchand appelle
		"pedlar": [
			"Approchez ! Troc honnête, sans monnaie !",
			"J'ai dans ma hotte de quoi vous plaire.",
			"Psst ! Un échange, ça vous dit ?",
			"Venez voir, ça ne coûte que le regard.",
			"Des bandages, des flèches, venez troquer !",
			"Ne partez pas sans avoir vu mes trouvailles.",
			"Troc, troc ! Le meilleur de la côte !",
		],
		"merchant": [
			"Venez marchander, j'ai de belles pièces.",
			"Des potions rares, pour qui sait choisir.",
			"Approchez, la qualité se paie en nature.",
			"Une armure digne de vous vous attend ici.",
			"Mon étal n'a pas d'égal. Jugez vous-même.",
			"Faisons affaire, voulez-vous ?",
			"Vous avez l'air de manquer de bon acier.",
		],
	},
	"after_trade": {
		"pedlar": [
			"Marché conclu ! Que la route vous soit douce.",
			"Affaire faite. Vous y avez gagné, croyez-moi.",
			"Merci bien ! Revenez quand vous voulez.",
			"Voilà qui allège ma hotte. Merci !",
			"Tope là. Vous marchandez comme un ancien.",
		],
		"merchant": [
			"Excellent choix, vraiment.",
			"Un plaisir de traiter avec vous.",
			"Marché conclu. Prenez-en grand soin.",
			"Vous me ruinez… mais avec élégance.",
			"Voilà un échange qui nous honore.",
		],
	},
	"theft": { # vu en train de voler
		"patron": [
			"Au voleur, en pleine taverne !",
			"Hé ! Reposez ça !",
		],
		"musician": [
			"Voleur ! Jusque sous mon nez !",
		],
		"farmer": [
			"Au voleur ! Au voleur !",
			"Hé ! C'est à nous, ça !",
			"Je vous ai vu ! Gardes !",
		],
		"pauper": [
			"Même à nous, vous prenez ?!",
			"Au voleur ! À moi !",
			"J'ai tout vu ! Honte à vous !",
		],
		"militia": [
			"Pris sur le fait ! Arrêtez-le !",
			"Voleur ! Rendez-vous !",
			"Cette fois, c'est trop. Aux armes !",
		],
		"soldier": [
			"Au nom du seigneur, halte !",
			"Crime ! Gardes, à moi !",
			"Vous allez le regretter. Saisissez-le !",
		],
		"pedlar": [
			"Au voleur ! Gare à vos sacs !",
			"Ça alors, sans se gêner ! Gardes !",
		],
		"merchant": [
			"Ma fortune ! Gardes, à l'aide !",
			"Quel affront ! Qu'on l'arrête !",
		],
		"rich": [
			"Scandaleux ! Appelez la garde !",
		],
		"villager": [
			"Au voleur ! Je vous ai vu !",
			"Rendez ça ! Gardes !",
		],
	},
	"assault": { # vu en train de frapper ou de tuer un habitant
		"patron": [
			"Pas de sang dans la taverne !",
			"À la garde ! On frappe les gens !",
		],
		"musician": [
			"Arrêtez ! Cessez donc de frapper !",
		],
		"farmer": [
			"À l'assassin ! Gardes !",
			"Laissez-nous tranquilles ! À l'aide !",
		],
		"pauper": [
			"Ne frappez plus ! Pitié !",
			"Au secours ! On nous attaque !",
		],
		"militia": [
			"Bas les armes ! Arrêtez-le !",
			"On frappe nos gens ! Aux armes !",
		],
		"soldier": [
			"Agression ! Gardes, à moi !",
			"Vous paierez ce sang. Saisissez-le !",
		],
		"pedlar": [
			"À l'aide ! Un forcené !",
			"Il cogne ! Sauve qui peut !",
		],
		"merchant": [
			"Quelle horreur ! Gardes !",
			"Arrêtez cette brute, vite !",
		],
		"rich": [
			"On assassine ! Faites quelque chose !",
		],
		"villager": [
			"Au secours ! On nous frappe !",
			"Arrêtez ça ! À la garde !",
		],
	},
	"wanted": { # je suis recherché et on me reconnaît
		"patron": [
			"Pas de hors-la-loi à notre table !",
		],
		"musician": [
			"Je ne chanterai pas vos exploits !",
		],
		"farmer": ["C'est lui ! Celui que les gardes cherchent !", "N'approchez pas de ma famille !"],
		"pauper": ["Partez, vous allez nous attirer malheur !", "Je n'ai rien vu… mais allez-vous-en !"],
		"militia": ["Le voilà ! Sus au hors-la-loi !", "Plus d'issue, brigand !", "Je te tiens, gredin !"],
		"soldier": ["Hors-la-loi en vue ! Avec moi !", "Jetez vos armes, c'est fini !", "Toute la garde vous cherche !"],
		"pedlar": ["Je ne traite pas avec les hors-la-loi !", "Oh non, pas de ça chez moi !"],
		"merchant": ["Aucun commerce avec un brigand !", "Arrière, malandrin !"],
		"rich": ["Un bandit ! Ici ! Faites quelque chose !"],
		"villager": [
			"C'est vous qu'on cherche ! Partez !",
			"Un hors-la-loi ! Rentrez tous chez vous !",
		],
	},
	"fear": { # une bête ou un brigand rôde, ou une arme de trop près
		"patron": [
			"Posez ça, on boit tranquillement ici.",
		],
		"musician": [
			"Doucement ! Mes cordes et moi sommes fragiles.",
		],
		"farmer": [
			"J'ai comme un mauvais pressentiment…",
			"Vous avez entendu grogner ?",
			"Doucement avec ça, je ne veux pas d'ennuis.",
			"Mes bêtes sont nerveuses, ce n'est pas bon.",
		],
		"pauper": [
			"Pitié, je n'ai rien qui vaille.",
			"Ne me faites pas de mal…",
			"Il y a quelque chose qui rôde.",
			"J'ai peur, restons près des maisons.",
		],
		"pedlar": [
			"Holà, on peut causer sans pointer ça !",
			"Les routes ne sont plus sûres, je vous le dis.",
			"Quelque chose a bougé là-bas…",
		],
		"merchant": [
			"Gardes ? Restez près de moi, je vous prie.",
			"Rangez donc cela, vous m'inquiétez.",
		],
		"rich": [
			"Cet endroit n'est plus sûr du tout.",
		],
		"villager": [
			"Rangez ça, je ne fais que passer.",
			"J'ai entendu quelque chose, pas vous ?",
		],
	},
	"fight": { # on se bat tout près
		"patron": [
			"Ça cogne dehors. Restons au chaud.",
		],
		"musician": [
			"Des coups ? Je range mes cordes.",
		],
		"farmer": ["Ça cogne par là ! Restons à l'écart.", "Encore une bagarre… Pauvres récoltes."],
		"pauper": ["On se bat ! Cachez-vous !", "Oh là là, ça va mal finir."],
		"militia": ["Qui se bat ? Du calme là-bas !", "J'entends le fer. Restez derrière moi."],
		"soldier": ["Des armes ! Restez à couvert.", "Encore du grabuge. Que personne ne bouge."],
		"pedlar": ["Des coups ? Je remballe.", "Loin de ma marchandise, les querelles !"],
		"merchant": ["Quelle violence… C'est mauvais pour le troc."],
		"rich": ["Ces gens n'ont donc aucune manière ?"],
		"villager": [
			"On se bat là-bas. Je rentre.",
			"Ça ferraille, restons à l'abri.",
		],
	},
	"night": {
		"patron": [
			"La nuit ? L'heure de la meilleure bière.",
		],
		"musician": [
			"La nuit, les airs lents portent loin.",
		],
		"any": [
			"La nuit tombe vite, aujourd'hui.",
			"Les loups s'enhardissent, à cette heure.",
			"On n'y voit goutte.",
		],
		"farmer": ["Les poules sont rentrées ? Bon.", "Demain, debout avant le coq."],
		"pauper": ["Une nuit de plus sans feu…", "Au moins les étoiles sont gratuites."],
		"militia": ["La ronde de nuit, toujours pour moi.", "Qui va là ? Ah, une ombre."],
		"soldier": ["Ouvrez l'œil, la nuit est traîtresse.", "Encore quatre heures avant la relève."],
		"pedlar": ["Je plierai bagage au matin.", "La nuit, je dors sur ma hotte."],
		"merchant": ["J'allume les chandelles, elles coûtent cher."],
		"rich": ["Une coupe de vin et au lit."],
		"villager": [
			"L'atelier ferme, la chandelle est chère.",
		],
	},
	"rain": {
		"patron": [
			"Qu'il pleuve, on a à boire.",
		],
		"musician": [
			"La pluie me donne la mesure.",
		],
		"any": [
			"Quel temps de chien !",
			"Cette pluie n'en finira donc pas ?",
			"Mettez-vous à l'abri, ça tombe dru.",
		],
		"farmer": ["Bonne pluie pour les blés.", "Ça fera pousser les raves."],
		"pauper": ["Le toit fuit encore…", "Mes souliers prennent l'eau."],
		"militia": ["Mon fer va rouiller.", "Monter la garde sous l'eau, quelle joie."],
		"soldier": ["Sous l'armure, on macère.", "La pluie efface les traces. Méfiance."],
		"pedlar": ["Ma marchandise ! Vite, une toile !"],
		"merchant": ["Mes velours ne supportent pas l'eau."],
		"rich": ["Qu'on me porte un manteau sec."],
	},
	"mist": { # la brume approche
		"patron": [
			"La brume ? Un dernier verre, et on file.",
		],
		"musician": [
			"La brume vient. Encore un air ?",
		],
		"any": [
			"La brume avance… Voyez comme elle est noire.",
			"Ne traînez pas, la brume arrive.",
			"Vers le château, vite, avant la brume !",
		],
		"farmer": ["Adieu mes champs, la brume les prend."],
		"pauper": ["La brume ne demande pas qui est riche."],
		"militia": ["Repli vers l'intérieur, la brume monte."],
		"soldier": ["La brume gagne. Ne restez pas là."],
		"pedlar": ["Je file avant d'avoir la brume aux mollets."],
		"merchant": ["Cette brume va gâter tout mon stock."],
		"rich": ["Cette brume est d'une grossièreté…"],
	},
	"gates": { # le château s'ouvre
		"patron": [
			"Le château s'ouvre ! Ça s'arrose.",
		],
		"musician": [
			"Portes ouvertes : voilà un sujet de ballade.",
		],
		"any": [
			"Les portes du château sont ouvertes !",
			"Vous avez entendu ? Le château s'ouvre !",
			"Depuis le temps que ces portes dormaient…",
		],
		"farmer": ["Moi, au château ? Avec ces sabots ?"],
		"pauper": ["On dit qu'il y a de l'or, là-dedans."],
		"militia": ["Le seigneur reçoit… à sa manière."],
		"soldier": ["Qui franchit ces portes affronte le seigneur."],
		"pedlar": ["Des trésors là-haut ! Rapportez-m'en."],
		"merchant": ["Voilà qui va faire monter les prix."],
		"rich": ["Et personne ne m'a invité ?"],
	},
	"crown": { # je porte la couronne
		"patron": [
			"Une couronne ! La tournée est pour vous ?",
		],
		"musician": [
			"Une couronne ! J'en ferai une chanson.",
		],
		"any": ["Cette couronne… Vous avez déjà vaincu !"],
		"farmer": ["Une couronne ! Faut-il que je m'incline ?"],
		"pauper": ["Majesté, un petit quignon ?"],
		"militia": ["Couronne ou pas, on se tient tranquille."],
		"soldier": ["Mes respects. Mais la loi reste la loi."],
		"pedlar": ["Un client couronné ! Quelle journée !"],
		"merchant": ["Une tête couronnée ! Venez, venez donc."],
		"rich": ["Jolie couronne. Un peu voyante, non ?"],
	},
	"mounted": { # j'arrive à cheval
		"patron": [
			"Le cheval reste dehors, l'ami.",
		],
		"musician": [
			"Il a de l'oreille, votre cheval ?",
		],
		"any": ["Au pas dans le village, s'il vous plaît."],
		"farmer": ["Belle bête ! Elle tire la charrue ?", "Attention aux poules !"],
		"pauper": ["Un cheval… Il mange mieux que moi."],
		"militia": ["Pas de galop entre les maisons.", "Tenez bien votre monture."],
		"soldier": ["Cavalier, ralentissez.", "Une fière monture. D'où la tenez-vous ?"],
		"pedlar": ["Avec un cheval, je ferais fortune."],
		"merchant": ["Une monture ! Vous voyez du pays."],
		"rich": ["J'en ai deux bien plus beaux."],
	},
	"idle": { # seul, à son affaire
		"patron": [
			"À la santé de l'île !",
			"Encore une chope, et je rentre.",
			"La soupe d'ici tient au corps.",
			"Il joue bien, le ménestrel.",
			"Qui a pris ma place près du feu ?",
			"Celle-là, ma mère la chantait presque.",
		],
		"musician": [
			"Un croûton pour le ménestrel ?",
			"Cette corde se désaccorde toujours.",
			"Celui-ci, je viens de l'inventer.",
			"J'ai les doigts qui chauffent.",
			"Demain, un air sur le troll.",
		],
		"farmer": [
			"Encore un sillon et j'arrête.",
			"Les navets ne s'arrachent pas seuls.",
			"Mon dos se souviendra de ce champ.",
			"Ça sent le foin coupé.",
			"Faudrait réparer cette clôture.",
		],
		"pauper": [
			"Qu'est-ce qu'on mange ? Rien, comme hier.",
			"Un jour, j'aurai une maison à étage.",
			"Il me reste une demi-rave. Festin !",
			"Le puits est loin quand on a faim.",
			"Ramasser du bois, toujours du bois.",
		],
		"militia": [
			"Rien à signaler. Comme d'habitude.",
			"Cette pointe aurait besoin d'un coup de pierre.",
			"J'ai les pieds en compote.",
			"Un jour, je monterai la garde au château.",
		],
		"soldier": [
			"Trois ans de solde qu'on me doit.",
			"Cette cotte me scie les épaules.",
			"On raconte des choses sur le seigneur…",
			"La ville est calme. Trop, peut-être.",
		],
		"pedlar": [
			"Voyons… douze flèches, ou treize ?",
			"Mes jambes ont fait le tour de l'île.",
			"Demain, je tente le village d'en haut.",
		],
		"merchant": [
			"Le bon drap se fait rare, cette année.",
			"Il faut recompter les potions.",
		],
		"rich": [
			"Ce village se donne des airs de ville.",
			"J'ai mal dormi : la plume était trop molle.",
			"Le vin d'ici ? Passable.",
		],
		"villager": [
			"Il me manque encore trois clous.",
			"Le forgeron me doit un seau.",
			"Ce toit ne va pas se réparer seul.",
			"Encore une roue à cercler.",
			"Le pain sort du four bientôt.",
		],
	},
	"music": { # je joue d'un instrument près de lui
		"any": [
			"Oh, de la musique ! Continuez.",
			"Voilà qui fait du bien aux oreilles.",
			"Vous jouez joliment, dites donc.",
		],
		"patron": ["Bravo ! Encore, encore !", "Ça vaut bien une chope."],
		"musician": ["Pas mal ! Le poignet plus souple.", "Un confrère ! Jouez, je vous écoute."],
		"soldier": ["Jouez moins fort, on vous entend d'ici."],
		"rich": ["Charmant. Un peu rustique."],
	},
	"music_armed": { # je joue avec une arme au dos
		"any": [
			"Un air joyeux, mais cette arme au dos…",
			"Ménestrel ou brigand ? Les deux, peut-être.",
		],
		"militia": ["Jouez, mais l'arme reste au dos."],
		"soldier": ["Une chanson armée ? Je vous surveille."],
		"patron": ["Un barde en armes, on aura tout vu."],
		"musician": ["Je ne joue jamais avec ça sur le dos, moi."],
	},
}

## Répliques propres à un caractère (characters.gd) : caractère -> situation -> répliques,
## dites par n'importe quel rôle concerné, en plus des siennes.
const TRAIT_LINES := {
	"jovial": {
		"welcome": ["Ha ! Bienvenue, bienvenue !", "Quelle belle journée pour se rencontrer !"],
		"idle": ["Tra la la… j'ai oublié la suite.", "La vie est belle, quand on y pense."],
		"rain": ["Un peu d'eau, ça lave et c'est gratuit !"],
		"night": ["La nuit ? Parfait pour les chansons."],
	},
	"gruff": {
		"welcome": ["Mouais. Bonjour.", "Encore un étranger… Enfin, salut."],
		"idle": ["Rien ne va comme il faut.", "Hmpf. Qu'on me laisse tranquille."],
		"rain": ["Évidemment qu'il pleut."],
		"night": ["Allez vous coucher. J'y vais aussi."],
	},
	"timid": {
		"welcome": ["Oh ! Vous m'avez fait peur. Bonjour.", "B-bonjour…"],
		"idle": ["J'ai cru entendre des pas…", "Pourvu qu'il n'arrive rien."],
		"night": ["Je n'aime pas le noir."],
		"fight": ["Faites que ça s'arrête…"],
	},
	"chatty": {
		"welcome": ["Bonjour ! Vous savez la nouvelle ? Non ?", "Ah, quelqu'un à qui parler !"],
		"idle": ["…et alors je lui ai dit, à la cousine…", "Il faut que je raconte ça à quelqu'un."],
		"rain": ["Ma tante disait : pluie de midi, ennui."],
		"night": ["Je vous ai parlé de la nuit de la chouette ?"],
	},
	"pious": {
		"welcome": ["Que le Ciel vous garde, voyageur.", "La paix soit sur vous."],
		"idle": ["Une petite prière ne coûte rien.", "Que les saints veillent sur ce village."],
		"mist": ["C'est un châtiment, cette brume !"],
		"night": ["Le Ciel nous garde jusqu'à l'aube."],
	},
	"proud": {
		"welcome": ["Vous avez l'honneur d'être chez nous.", "Saluez, étranger, c'est l'usage."],
		"idle": ["Chez moi, on ne courbe pas l'échine.", "Mon aïeul a bâti ce puits. Ou presque."],
		"gates": ["Ma place serait là-haut, au château."],
		"crown": ["Elle m'irait mieux qu'à vous."],
	},
}

## Conversations entre deux habitants : 2 à 4 répliques qui se répondent, l'un puis
## l'autre. « who » : rôles permis à celui qui commence ; « with » : à l'autre. Sans eux :
## FAMILIAR, les gens qui se tutoient.
const FAMILIAR: Array[String] = ["farmer", "pauper", "villager", "militia", "soldier", "pedlar", "patron"]
const CHATTER := [
	{"who": ["patron"], "with": ["patron"], "lines": ["Tu connais celle-là ?", "Depuis mon enfance.", "Alors ne chante pas."]},
	{"who": ["patron"], "with": ["patron"], "lines": ["C'est ta tournée.", "C'était la mienne hier.", "Hier, tu dormais."]},
	{"lines": ["T'as des nouvelles de la brume ?", "Elle avance, je te le dis.", "On verra bien."]},
	{"lines": ["Comment va la famille ?", "Elle mange, c'est déjà ça."]},
	{"lines": ["Paraît que le château va s'ouvrir.", "Qui t'a dit ça ?", "Le cousin du meunier.", "Alors c'est faux."]},
	{"lines": ["Tu me dois toujours un fromage.", "Un petit, alors.", "Un gros. J'ai bonne mémoire."]},
	{"lines": ["Belle journée, hein ?", "Tant qu'on est en vie, oui."]},
	{"lines": ["J'ai entendu hurler, cette nuit.", "Les loups ?", "Ou ta belle-mère."]},
	{"lines": ["Des étrangers débarquent sur les plages.", "Encore ? Fermons les volets."]},
	{"lines": ["Mon genou annonce la pluie.", "Ton genou annonce tout et rien."]},
	{"lines": ["Tu as goûté la soupe de l'aubergiste ?", "Une fois. Une seule."]},
	{"lines": ["On dit qu'un troll loge dans une caverne.", "Qu'il y reste !"]},
	{"who": ["villager"], "lines": ["Tu as vu mon marteau ?", "Celui que tu tiens ?", "Celui-là même."]},
	{"who": ["villager"], "with": ["farmer"], "lines": ["Ta charrette est prête.", "Elle roule droit ?", "Presque toujours."]},
	{"who": ["rich"], "lines": ["Avez-vous vu ces nouveaux venus ?", "Une foule. Les rues sont pleines.", "Fermons nos volets."]},
	{"who": ["farmer"], "lines": ["La récolte sera maigre.", "Tu dis ça chaque année.", "Et chaque année j'ai raison."]},
	{"who": ["farmer"], "lines": ["Un renard a visité mes poules.", "Il t'en reste ?", "Deux. Très inquiètes."]},
	{"who": ["farmer"], "with": ["pauper"], "lines": ["Un coup de main au champ ?", "Pour une soupe, volontiers.", "Marché conclu."]},
	{"who": ["pauper"], "lines": ["T'aurais pas du pain ?", "J'allais te poser la question."]},
	{"who": ["pauper"], "lines": ["Un jour on sera riches.", "Et on mangera quoi ?", "Deux fois par jour !"]},
	{"who": ["militia"], "with": ["militia"], "lines": ["C'est ton tour de ronde.", "Je l'ai faite hier.", "Alors tu connais le chemin."]},
	{"who": ["militia"], "lines": ["Tiens-toi tranquille, aujourd'hui.", "Moi ? Toujours.", "C'est ce qui m'inquiète."]},
	{"who": ["militia"], "with": ["farmer", "pauper"], "lines": ["Rien d'étrange par chez toi ?", "Juste des traces de chevaux.", "J'irai voir."]},
	{"who": ["soldier"], "with": ["soldier"], "lines": ["La solde est en retard.", "Elle est toujours en retard.", "Un jour je le dirai au seigneur.", "Préviens-moi, je viendrai voir."]},
	{"who": ["soldier"], "with": ["soldier"], "lines": ["Rien à signaler au rempart ?", "Des mouettes. Hostiles."]},
	{"who": ["soldier"], "with": ["merchant"], "lines": ["Vos affaires vont bien ?", "Tant que vous montez la garde."]},
	{"who": ["merchant"], "with": ["merchant"], "lines": ["Le prix des potions a doublé.", "Vous en vendez, pourtant.", "C'est bien pour cela que je souris."]},
	{"who": ["merchant"], "with": ["merchant"], "lines": ["Votre chapeau est neuf ?", "Du velours de la haute ville.", "Cela se voit. Hélas."]},
	{"who": ["pedlar"], "lines": ["Il te faut rien pour l'hiver ?", "Il me faudrait un hiver plus court."]},
	{"who": ["pedlar"], "lines": ["En haut, ils paient en potions.", "Et toi, tu y montes ?", "Avec les ours ? Sans façon."]},
	{"who": ["merchant"], "with": ["merchant"], "lines": ["Avez-vous vu ces étrangers ?", "Des clients, voyons. Des clients."]},
	{"who": ["merchant"], "with": ["merchant"], "lines": ["On parle de loups près des murs.", "Tant qu'ils ne marchandent pas…"]},
	{"who": ["merchant"], "with": ["soldier"], "lines": ["Gardez un œil sur mon étal.", "Je garde la rue, pas vos fioles.", "Même contre une remise ?", "Alors j'y mets les deux yeux."]},
	{"who": ["soldier"], "with": ["merchant"], "lines": ["Vos prix ont encore monté.", "Votre solde aussi, j'espère.", "Ne parlons pas de ça."]},
]

## Répliques (ou conversations, par une de leurs lignes) qui ne se disent que si la
## situation ne les contredit pas : réplique -> conditions (TalkRules.NEEDS), toutes réunies.
const WHEN := {
	"Belle journée, hein ?": ["day", "dry", "clear"],
	"Quelle belle journée pour se rencontrer !": ["day", "dry", "clear"],
	"Paraît que le château va s'ouvrir.": ["gates_closed"],
	"Mon genou annonce la pluie.": ["dry"],
}
