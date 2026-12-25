extends Node
## Envoie un rapport de bogue au relais (tools/relais-bogues/), qui le range dans une liste
## privée. Rien ne part sans un appui du joueur, qui a le texte exact sous les yeux.

const BugReport := preload("res://src/report/bug_report.gd")

## Adresse du relais. Vide : le bouton « Envoyer » n'existe pas, le joueur garde le fichier.
const RELAY_URL := "https://blue-feather-deb0.jeu-ile-bogues.workers.dev/"
const TIMEOUT := 15.0    ## secondes
const MAX_BYTES := 65536 ## le relais refuse plus gros
const ANSWER_MAX := 1024

const TOO_MANY := "Trop de rapports en peu de temps : réessayez dans une minute"
const FAILED := "Envoi impossible. Le rapport reste dans son dossier."

signal finished(problem: String) ## "" : reçu ; sinon la raison

var url := RELAY_URL
var _request: HTTPRequest ## en cours


func usable() -> bool:
	return url != ""


func busy() -> bool:
	return _request != null


func send(text: String) -> void:
	if not usable() or busy():
		return
	var body := text.to_utf8_buffer()
	if body.size() > MAX_BYTES:
		finished.emit(FAILED)
		return
	_request = HTTPRequest.new()
	_request.timeout = TIMEOUT
	_request.max_redirects = 0 # le rapport ne va qu'à cette adresse
	_request.body_size_limit = ANSWER_MAX
	add_child(_request)
	var problem := FAILED
	if _request.request_raw(url, ["Content-Type: text/plain; charset=utf-8"], HTTPClient.METHOD_POST, body) == OK:
		var answer: Array = await _request.request_completed
		if answer[0] == HTTPRequest.RESULT_SUCCESS:
			problem = {201: "", 429: TOO_MANY}.get(answer[1], FAILED)
	_request.queue_free()
	_request = null
	finished.emit(problem)
