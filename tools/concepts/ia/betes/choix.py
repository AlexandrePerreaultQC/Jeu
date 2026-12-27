"""Les 39 propositions : titre et phrase de présentation de chacune, lues par planches.py et finir.sh."""

BETES = {  # numéro : (nom, type du jeu, animal|cave, script)
    26: ('le lapin', 'rabbit', 'animal', 'lapin.py'),
    27: ('le renard', 'fox', 'animal', 'renard.py'),
    28: ('le cerf', 'deer', 'animal', 'cerf.py'),
    29: ('le sanglier', 'boar', 'animal', 'sanglier.py'),
    30: ('le loup', 'wolf', 'animal', 'loup.py'),
    31: ("l'ours", 'bear', 'animal', 'ours.py'),
    32: ('la chauve-souris géante', 'bat', 'cave', 'chauve_souris.py'),
    33: ("l'araignée des cavernes", 'spider', 'cave', 'araignee.py'),
    34: ("l'araignée mère", 'brood_spider', 'cave', 'araignee.py'),
    35: ('le poney', 'pony', 'animal', 'cheval.py'),
    36: ('le cheval', 'horse', 'animal', 'cheval.py'),
    37: ('le coursier', 'courser', 'animal', 'cheval.py'),
    38: ('le destrier en armure', 'warhorse', 'animal', 'cheval.py'),
}

CHOIX = {
    '26.1': ('Le garenne du verger', "Un vrai lapin, oreille fendue, trèfle au coin de la bouche et fleurs de pommier dans le poil."),
    '26.2': ('Le lièvre de lune', "Il porte la nuit sur son dos : les phases de la lune et le dedans des oreilles luisent. Pour le nord."),
    '26.3': ('Le skvader', "La bête des vieux contes de chasse : un lièvre avec les ailes et la queue d'un coq de bruyère."),
    '27.1': ('Le roux des bruyères', "Un vrai renard, une mèche de bruyère et une plume volée dans la gueule."),
    '27.2': ("Le renard d'aurore", "Renard polaire dont la queue brûle comme une aurore boréale. Pour le nord gelé."),
    '27.3': ('Le chapardeur', "Voleur de fermes : écharpe tricotée, sacoche pleine et trousseau de clés entre les dents."),
    '28.1': ('Le roi des hautes futaies', "Grand cerf à quatorze cors, crinière sombre, lichen et fougères rousses pris dans les bois."),
    '28.2': ('Le renne aux bois de glace', "La glace a gelé entre les pointes de sa ramure, comme un vitrail qui luit. Pour le nord."),
    '28.3': ('Le porte-lanternes', "Ses bois sont des branches de pommier où pendent des lanternes de physalis, allumées la nuit."),
    '29.1': ('Le vieux solitaire', "Boue séchée, feuilles mortes dans les soies, défense cassée et flèches jamais retirées."),
    '29.2': ("Le sanglier aux soies d'or", "Sa crinière luit comme une braise d'or ; torque torsadé, défenses cerclées, runes au front."),
    '29.3': ("L'échappé des gobelins", "Monture de guerre qui a perdu son cavalier : tôles rouillées, peinture de guerre, lanterne verte."),
    '30.1': ('Le gris des hautes futaies', "Un vrai loup, museau balafré et oreille entaillée, pour les bois."),
    '30.2': ("Le fils de l'Enchaîné", "Loup noir, crocs dehors, qui a rompu sa chaîne ; les runes de son collier brûlent encore."),
    '30.3': ('Le loup de givre', "La glace a poussé dans sa fourrure et luit dans le noir. Pour le nord gelé."),
    '31.1': ('Le vieux balafré', "Géant brun, un œil mort, des flèches plein le dos. Personne n'a encore réussi à le tuer."),
    '31.2': ('Le pilleur de ruches', "La ruche volée est restée coincée sur sa bosse : le miel coule, luit, et les abeilles suivent."),
    '31.3': ("L'ours des pierres levées", "Il a dormi si longtemps qu'on a dressé un cercle de pierres sur son dos. Les runes luisent."),
}
