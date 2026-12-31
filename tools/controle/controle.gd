extends SceneTree
## Contrôle avant livraison, sans IA : essais du jeu, parties de bots, photos comparées à la version d'avant et
## fluidité, puis un rapport vert ou rouge (docs/controle.md). Sur le PC : double-clic sur Controle.bat.
##   godot --headless --path DÉPÔT -s tools/controle/controle.gd -- --dossier=D [--version=REF] [--reference=REF]
##         [--court] [--sans=essais,parties,photos] [--approuver]
## --court : bogues signalés, photos et fluidité seulement, pendant le travail. N'autorise pas à publier.
## Tout est écrit dans --dossier. La référence est la dernière version passée au vert.

const Reglages := preload("res://tools/controle/reglages.gd")
const Comparer := preload("res://tools/controle/comparer.gd")
const Rapport := preload("res://tools/controle/rapport.gd")

const TOOLS := ["tools/capture_beauty.gd", "tools/controle/photos.gd", "tools/controle/reglages.gd"]

var _repo: String
var _home := ""
var _out := ""
var _code := 0 ## code de sortie du dernier Godot lancé


func _initialize() -> void:
	_repo = ProjectSettings.globalize_path("res://").trim_suffix("/")
	var args := {"dossier": "", "version": "", "reference": "", "sans": ""}
	for arg in OS.get_cmdline_user_args():
		var parts := arg.trim_prefix("--").split("=")
		args[parts[0]] = parts[1] if parts.size() > 1 else "1"
	_home = str(args.dossier).replace("\\", "/")
	if _home == "":
		_stop("--dossier manque")
	elif args.has("approuver"):
		_approve()
	else:
		_control(args)


func _control(args: Dictionary) -> void:
	DirAccess.make_dir_recursive_absolute(_home)
	print("Contrôle du jeu. Ne pas jouer pendant ce temps : la fluidité est mesurée.")
	_git(_repo, ["fetch", "--quiet", "origin"])
	var version: String = args.version if args.version != "" else Reglages.RELEASE_BRANCH
	var reference: String = args.reference
	if reference == "":
		reference = _read(_home + "/reference.txt").strip_edges()
	if reference == "":
		reference = Reglages.FIRST_REFERENCE
	var commit := _commit(version)
	var before := _commit(reference)
	if commit == "" or before == "":
		_stop("version inconnue : %s ou %s" % [version, reference])
		return
	_out = "%s/rapports/%s_%s" % [_home, Time.get_datetime_string_from_system().replace(":", "h").left(16), commit]
	DirAccess.make_dir_recursive_absolute(_out + "/images")
	print("Version %s, comparée à %s. Rapport : %s" % [commit, before, _out])
	var candidate := _prepare("candidat", commit)
	if candidate == "":
		_stop("impossible de préparer la version %s" % commit)
		return
	var skipped: PackedStringArray = str(args.sans).split(",", false)
	var short: bool = args.has("court")
	var sections: Array = []
	var older := ""
	if not "photos" in skipped or not short and not ("essais" in skipped and "parties" in skipped):
		older = _prepare("reference", before)
		if older == "":
			_stop("impossible de préparer la version de référence %s" % before)
			return
	if not "essais" in skipped:
		sections.append_array(_tests(candidate, short))
		if not short:
			sections.append(_speed(candidate, older))
	if not short and not "parties" in skipped:
		sections.append(_hunt(candidate, older))
	if not "photos" in skipped:
		sections.append_array(_photos(candidate, older))
	var statuses: Array = sections.map(func(s: Dictionary) -> String: return s.status)
	if not skipped.is_empty(): # un contrôle partiel n'autorise jamais à publier
		statuses.append(Comparer.FAIL)
		sections.append({"title": "Contrôle partiel", "status": Comparer.FAIL, "rows": [
				{"label": "Parties sautées : %s" % ", ".join(skipped), "status": Comparer.FAIL}]})
	var report := {"verdict": Comparer.verdict(statuses), "commit": commit, "reference": before,
			"date": Time.get_datetime_string_from_system(false, true), "approved": false, "court": short, "sections": sections}
	_publishable(report)
	print("\n=== %s === %s" % [Rapport.NAMES[report.verdict], Rapport.advice(report)])
	OS.shell_open(_out + "/rapport.html")
	quit(0 if report.verdict == Comparer.OK else 1)


## Écrit le rapport et, au vert, fait de cette version la référence.
func _publishable(report: Dictionary) -> void:
	Rapport.write(_out, report)
	# Un contrôle court a son propre fichier : la publication ne lit que celui du contrôle complet.
	var last := "/dernier-court.txt" if report.court else "/dernier.txt"
	_write(_home + last, "%s %s %s\n%s\n" % [Rapport.NAMES[report.verdict], report.commit,
			report.date, _out])
	if report.verdict == Comparer.OK and not report.court:
		_write(_home + "/reference.txt", report.commit)


func _approve() -> void:
	var lines := _read(_home + "/dernier.txt").split("\n")
	if lines.size() < 2:
		_stop("aucun rapport à approuver")
		return
	_out = lines[1]
	var report: Variant = JSON.parse_string(_read(_out + "/rapport.json"))
	if report == null or report.verdict != Comparer.LOOK:
		_stop("rien à approuver : seul un rapport « À REGARDER » peut l'être, jamais un rouge")
		return
	report.verdict = Comparer.OK
	report.approved = true
	_publishable(report)
	print("Approuvé : la version %s est verte." % report.commit)
	quit(0)


# --- Les vérifications ------------------------------------------------------

func _tests(candidate: String, short: bool) -> Array:
	print("Essais des bogues signalés…" if short else "Essais du jeu (long, souvent 20 à 40 minutes)…")
	var what := "liste " + " ".join(PackedStringArray(Reglages.REPORTED.values())) if short else "complet"
	_isolate("essais")
	var log_path := _out + "/essais.txt"
	OS.set_environment("GODOT", OS.get_executable_path().replace("\\", "/"))
	OS.set_environment("SANS_PARTIES", "1")
	var output: Array = []
	var code := OS.execute(_bash(), ["-c", "cd '%s' && tools/test.sh %s > '%s' 2>&1" % [candidate, what, log_path]], output)
	var results := Comparer.suite(_read(log_path))
	var rows: Array = []
	for name: String in results:
		if not results[name]:
			rows.append({"label": "Essai « %s »" % name, "status": Comparer.FAIL, "detail": "détails dans essais.txt"})
	if results.is_empty() or code != 0 and rows.is_empty():
		rows.append({"label": "Les essais n'ont pas tourné (code %d)" % code, "status": Comparer.FAIL,
				"detail": "détails dans essais.txt"})
	var status := Comparer.OK if rows.is_empty() else Comparer.FAIL
	if rows.is_empty():
		rows.append({"label": "%d essais réussis" % results.size(), "status": Comparer.OK})
	var reported: Array = []
	for label: String in Reglages.REPORTED:
		var test: String = Reglages.REPORTED[label]
		var passed: bool = results.get(test, false)
		reported.append({"label": label, "status": Comparer.OK if passed else Comparer.FAIL,
				"detail": "essai « %s »%s" % [test, "" if results.has(test) else " : absent de cette version"]})
	var games := {"title": "Essais du jeu", "status": status, "rows": rows}
	return ([] if short and status == Comparer.OK else [games]) + [{"title": "Vos bogues signalés", "rows": reported,
			"status": Comparer.verdict(reported.map(func(r: Dictionary) -> String: return r.status))}]


## Les 20 parties, l'une version après l'autre : leurs règles sur la nouvelle, leur vitesse comparée.
func _speed(candidate: String, older: String) -> Dictionary:
	print("Vingt parties chronométrées, dans les deux versions…")
	var texts := {}
	for who: Array in [["lot_avant", older], ["lot", candidate]]:
		_isolate(who[0])
		texts[who[0]] = _godot(who[1], ["--headless", "-s", "tests/match_batch.gd", "--", "--first=1",
				"--matches=%d" % Reglages.BATCH_MATCHES, "--chrono-libre"], who[0] + ".txt")
	var rows := Comparer.batch(texts.lot_avant, texts.lot)
	# Le code de sortie est celui de la nouvelle version, lancée en dernier.
	rows.append({"label": "règles des parties chronométrées", "status": Comparer.OK if _code == 0 else Comparer.FAIL,
			"detail": "détails dans lot.txt"})
	return {"title": "Vitesse des parties de bots", "rows": rows,
			"status": Comparer.verdict(rows.map(func(r: Dictionary) -> String: return r.status))}


func _hunt(candidate: String, older: String) -> Dictionary:
	print("Parties de bots (dans les deux versions)…")
	var lines := {}
	for who: Array in [["parties_avant", older], ["parties", candidate]]:
		_isolate(who[0])
		var path: String = "%s/%s.jsonl" % [_out, who[0]]
		_godot(who[1], ["--headless", "-s", "tools/hunt.gd", "--", "--first=1", "--mode=all",
				"--matches=%d" % Reglages.HUNT_MATCHES, "--out=" + path], who[0] + ".txt")
		lines[who[0]] = _read(path).split("\n", false)
	var found := Comparer.hunt(lines.parties, Reglages.HUNT_MATCHES, lines.parties_avant)
	var rows: Array = []
	for reason: String in found.reasons:
		rows.append({"label": reason, "status": Comparer.FAIL, "detail": "détails dans parties.jsonl"})
	var seen := PackedStringArray()
	for kind: String in found.counts:
		seen.append("%s : %d" % [kind, found.counts[kind]])
	rows.append({"label": "%d parties de bots jouées" % found.matches, "status": Comparer.OK,
			"detail": ", ".join(seen)})
	return {"title": "Parties de bots", "status": found.status, "rows": rows}


func _photos(candidate: String, older: String) -> Array:
	print("Photos et fluidité : une fenêtre du jeu va s'ouvrir, la laisser visible.")
	var runs := {}
	var shown: Array = []
	var speed: Array = []
	for who: Array in [["avant", older], ["apres", candidate]]:
		_isolate(who[0])
		var folder := "%s/%s" % [_out, who[0]]
		var text := _godot(who[1], ["--rendering-driver", "opengl3", "--resolution", Reglages.PHOTO_SIZE,
				"--fixed-fps", "30", "-s", "tools/controle/photos.gd", "--", "--out=" + folder,
				"--seed=%d" % Reglages.SEED, "--mesure=%d" % Reglages.TIMED_FRAMES], who[0] + ".txt") if who[1] != "" else ""
		runs[who[0]] = Comparer.times(text)
	for shot: String in Reglages.SHOTS:
		var paths: Array = ["%s/avant/ile%d_%s.png" % [_out, Reglages.SEED, shot],
				"%s/apres/ile%d_%s.png" % [_out, Reglages.SEED, shot]]
		if not FileAccess.file_exists(paths[1]) or not FileAccess.file_exists(paths[0]):
			shown.append({"label": shot, "status": Comparer.FAIL, "detail": "photo manquante (voir apres.txt et avant.txt)"})
			continue
		var before := Image.load_from_file(paths[0])
		var after := Image.load_from_file(paths[1])
		var change := Comparer.photos(before, after)
		var whites := Comparer.white(after) - Comparer.white(before)
		var status := Comparer.OK
		var detail := "%.1f %% de l'image a changé" % change.share
		if change.share > Reglages.PHOTO_CHANGED:
			status = Comparer.LOOK
		if whites > Reglages.WHITE_MORE:
			status = Comparer.FAIL
			detail += " ; %.1f %% de points blancs en plus" % whites
		var row := {"label": shot, "status": status, "detail": detail}
		if status != Comparer.OK:
			change.marked.save_png("%s/images/%s_ecarts.png" % [_out, shot])
			row["images"] = ["avant/ile%d_%s.png" % [Reglages.SEED, shot], "apres/ile%d_%s.png" % [Reglages.SEED, shot],
					"images/%s_ecarts.png" % shot]
		shown.append(row)
		if runs.avant.has(shot) and runs.apres.has(shot):
			speed.append({"label": shot, "status": Comparer.speed(runs.avant[shot], runs.apres[shot]),
					"detail": "image en %.1f ms (avant %.1f ms)" % [runs.apres[shot], runs.avant[shot]]})
		else:
			speed.append({"label": shot, "status": Comparer.FAIL, "detail": "temps non mesuré"})
	var sections: Array = []
	for pair: Array in [["Photos", shown], ["Fluidité", speed]]:
		sections.append({"title": pair[0], "rows": pair[1],
				"status": Comparer.verdict(pair[1].map(func(r: Dictionary) -> String: return r.status))})
	return sections


# --- Outils -----------------------------------------------------------------

## Une copie du dépôt à ce commit, avec les outils de photo d'aujourd'hui, importée.
func _prepare(name: String, commit: String) -> String:
	print("Préparation de la version %s…" % commit)
	var folder := "%s/%s" % [_home, name]
	var done := false
	if FileAccess.file_exists(folder + "/project.godot"):
		done = _git(folder, ["checkout", "--quiet", "--force", "--detach", commit]).code == 0
	else:
		_git(_repo, ["worktree", "prune"])
		done = _git(_repo, ["worktree", "add", "--quiet", "--force", "--detach", folder, commit]).code == 0
	if not done:
		return ""
	DirAccess.make_dir_recursive_absolute(folder + "/tools/controle")
	for tool: String in TOOLS:
		DirAccess.copy_absolute(_repo + "/" + tool, folder + "/" + tool)
	_isolate(name)
	_godot(folder, ["--headless", "--import"], name + "-import.txt")
	return folder


## Le jeu lancé par le contrôle écrit ses fichiers ici, jamais dans ceux du joueur.
func _isolate(name: String) -> void:
	var folder := "%s/donnees/%s" % [_home, name]
	DirAccess.make_dir_recursive_absolute(folder)
	OS.set_environment("APPDATA", folder)
	OS.set_environment("XDG_DATA_HOME", folder)


func _godot(folder: String, args: Array, log_name: String) -> String:
	var output: Array = []
	_code = OS.execute(OS.get_executable_path(), ["--path", folder] + args, output, true)
	var text: String = "" if output.is_empty() else output[0]
	_write(_out + "/" + log_name if _out != "" else _home + "/" + log_name, text)
	return text


func _git(folder: String, args: Array) -> Dictionary:
	var output: Array = []
	var code := OS.execute("git", ["-C", folder] + args, output, true)
	return {"code": code, "text": "" if output.is_empty() else str(output[0]).strip_edges()}


func _commit(ref: String) -> String:
	var found := _git(_repo, ["rev-parse", "--verify", "--quiet", "--short=8", ref + "^{commit}"])
	return found.text if found.code == 0 else ""


## Sous Windows, le bash de Git (et non celui de WSL).
func _bash() -> String:
	for path: String in ["C:/Program Files/Git/bin/bash.exe", "C:/Program Files (x86)/Git/bin/bash.exe",
			OS.get_environment("LOCALAPPDATA").replace("\\", "/") + "/Programs/Git/bin/bash.exe"]:
		if FileAccess.file_exists(path):
			return path
	return "bash"


func _read(path: String) -> String:
	return FileAccess.get_file_as_string(path) if FileAccess.file_exists(path) else ""


func _write(path: String, text: String) -> void:
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string(text)


func _stop(why: String) -> void:
	printerr("ARRÊT : " + why)
	quit(2)
