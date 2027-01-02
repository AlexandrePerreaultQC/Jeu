extends RefCounted
## Où en est la préparation d'une partie. Chaque étape dit la part d'elle-même qui est faite, de 0 à 1, depuis
## le fil qui la mène ; l'écran de chargement (loading_page.gd) en montre le total. Aucun nœud.

## La place de chaque étape dans le total, selon sa durée (tools/bench_load.gd). Somme : 1.
const SHARES := {
	"island": 0.36, ## l'île se génère
	"match": 0.06,  ## la carte se peint, la partie se prépare
	"view": 0.43,   ## le décor se bâtit
	"warm": 0.15,   ## la carte graphique voit tout une première fois (warmup.gd)
}

var _done := {}
var _lock := Mutex.new()


## Une étape n'avance que vers l'avant. D'un fil : tell.bind("island").
func tell(share: float, step: String) -> void:
	_lock.lock()
	_done[step] = maxf(_done.get(step, 0.0), clampf(share, 0.0, 1.0))
	_lock.unlock()


func of(step: String) -> float:
	_lock.lock()
	var share: float = _done.get(step, 0.0)
	_lock.unlock()
	return share


func total() -> float:
	var sum := 0.0
	for step: String in SHARES:
		sum += SHARES[step] * of(step)
	return sum
