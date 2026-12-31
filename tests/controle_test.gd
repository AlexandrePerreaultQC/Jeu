extends SceneTree
## Le contrôle avant livraison dit non quand il le faut (tools/controle, docs/controle.md).
## godot --headless --path . -s tests/controle_test.gd

const Comparer := preload("res://tools/controle/comparer.gd")
const Reglages := preload("res://tools/controle/reglages.gd")

var _checks := 0
var _failures := 0


func _initialize() -> void:
	var grass := Image.create(960, 540, false, Image.FORMAT_RGB8)
	grass.fill(Color(0.2, 0.4, 0.2))
	var holed: Image = grass.duplicate()
	holed.fill_rect(Rect2i(0, 270, 480, 270), Color(1, 1, 1))
	_expect(Comparer.photos(grass, grass).share == 0.0, "deux photos pareilles")
	_expect(Comparer.photos(grass, holed).share > Reglages.PHOTO_CHANGED, "un quart d'image changé se voit")
	_expect(Comparer.white(holed) - Comparer.white(grass) > Reglages.WHITE_MORE, "les points blancs se comptent")
	_expect(Comparer.speed(8.0, 8.5) == Comparer.OK, "un petit écart de temps passe")
	_expect(Comparer.speed(8.0, 14.0) == Comparer.FAIL, "une version bien plus lente est refusée")
	_expect(Comparer.times("vue nuit : appels 9, image médiane 6.8 ms\nvue pluie : appels 9, image mÃ©diane 7.1 ms")
			== {"nuit": 6.8, "pluie": 7.1}, "les temps d'image sont lus, même avec des accents abîmés")
	var clean := JSON.stringify({"found": {}})
	_expect(Comparer.hunt([clean, clean], 2).status == Comparer.OK, "des parties sans anomalie")
	_expect(Comparer.hunt([clean], 2).status == Comparer.FAIL, "une partie manquante refuse")
	var broken := JSON.stringify({"found": {"partie sans fin": {"count": 1}}})
	_expect(Comparer.hunt([clean, broken], 2).status == Comparer.FAIL, "une partie sans fin refuse")
	var stuck := JSON.stringify({"found": {"bot coincé": {"count": 20}}})
	_expect(Comparer.hunt([stuck], 1, [stuck]).status == Comparer.OK, "pas plus d'anomalies qu'avant : passe")
	_expect(Comparer.hunt([stuck], 1, [clean]).status == Comparer.FAIL, "bien plus d'anomalies qu'avant : refus")
	var batch := "Mesures solo : tic 2.00 ms (1 ms)\nx 12.0 ms au pire\nplus lente 25.0 s"
	var status := func(rows: Array) -> String: return Comparer.verdict(rows.map(func(r: Dictionary) -> String: return r.status))
	_expect(status.call(Comparer.batch(batch, batch.replace("12.0 ms", "14.0 ms"))) == Comparer.OK,
			"un pic de calcul dans le hasard passe")
	_expect(status.call(Comparer.batch(batch, batch.replace("2.00 ms", "3.00 ms"))) == Comparer.FAIL,
			"un serveur bien plus lent est refusé")
	_expect(status.call(Comparer.batch(batch, "")) == Comparer.FAIL, "sans mesure, refus")
	var suite := Comparer.suite("sol        OK      12s  RÉSUMÉ\nintro      ÉCHEC   3s  \nTotal : 15 s.")
	_expect(suite == {"sol": true, "intro": false}, "les résultats des essais sont lus")
	_expect(Comparer.verdict([Comparer.OK, Comparer.LOOK]) == Comparer.LOOK, "une image changée est à regarder")
	_expect(Comparer.verdict([Comparer.LOOK, Comparer.FAIL]) == Comparer.FAIL, "un échec l'emporte")
	# Chaque bogue signalé renvoie à un essai qui existe.
	var runner := FileAccess.get_file_as_string("res://tools/test.sh")
	for test: String in Reglages.REPORTED.values():
		_expect("[%s]=" % test in runner, "l'essai « %s » est dans tools/test.sh" % test)
	print("RÉSUMÉ contrôle : %d vérification(s), %d échec(s)" % [_checks, _failures])
	quit(1 if _failures > 0 else 0)


func _expect(ok: bool, what: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC : " + what)
